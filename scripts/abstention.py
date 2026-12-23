"""E13. Withhold low-ranked E11 proposals using other blocks' sham scores."""
import argparse
import csv
import hashlib
import io

from inputs import DERIVED, ROOT, require
import reading_repair as e11

LOCAL = DERIVED / "abstention.csv"
SEAL = ROOT / "experiments/E13-forecast.sha256"
METHODS = ("frequency", "paired")
LINKED = {"Huacho", "Pachacamac"}


def cutoff(controls, held, together=False):
    excluded = LINKED if together and held in LINKED else {held}
    training = [values for name, values in controls.items() if name not in excluded]
    if not training:
        raise ValueError("No training blocks")
    budget = 3 * len(training) // 2
    ranked = sorted((value for scores in training for value in scores), reverse=True)
    return ranked[budget] if len(ranked) > budget else None


def accepted(scores, threshold):
    return sum(threshold is None or value > threshold for value in scores)


def proposals(data):
    displays = {}
    for row in csv.DictReader(io.StringIO(data.decode("ascii"))):
        method = row["method"]
        if method in METHODS:
            key = row["block"], int(row["trial"])
            choices = displays.setdefault(key, {m: [] for m in METHODS})
            if row["kh"]:
                address = tuple(int(row[k]) for k in ("kh", "pos", "displayed", "proposal"))
                score = int(row["first"]), int(row["second"]), float(row["ratio"])
                choices[method].append((address, score))
    return displays


def calibrate(displays):
    limits = {}
    for method in METHODS:
        controls = {name: [s for _, s in choices[method]]
                    for (name, trial), choices in displays.items() if trial == 0}
        for name in controls:
            limits[name, method] = (cutoff(controls, name), cutoff(controls, name, together=True))
    return limits


def forecast(data):
    displays = proposals(data)
    limits = calibrate(displays)
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(("block", "trial", "method", "slot", "kh", "pos", "displayed", "proposal",
                     "filtered", "grouped", "matched"))
    for (name, trial), choices in displays.items():
        counts = {}
        for method, proposals_here in choices.items():
            scores = [s for _, s in proposals_here]
            counts[method] = [accepted(scores, limit) for limit in limits[name, method]]
        common = min(v[0] for v in counts.values())
        for method, proposals_here in choices.items():
            primary, grouped = counts[method]
            for i in range(3):
                address = proposals_here[i][0] if i < len(proposals_here) else ("",) * 4
                writer.writerow((name, trial, method, i+1, *address,
                                 int(i < primary), int(i < grouped), int(i < common)))
    return stream.getvalue().encode("ascii"), limits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["freeze", "score"])
    action = parser.parse_args().action
    require("S01")
    source = e11.FORECAST.read_bytes()
    if hashlib.sha256(source).hexdigest() != e11.DIGEST.read_text().strip():
        raise ValueError("Rebuild the sealed E11 forecasts first")
    data, limits = forecast(source)
    digest = hashlib.sha256(data).hexdigest()
    if SEAL.exists() and digest != SEAL.read_text().strip():
        raise ValueError("E13 prediction digest changed")
    if action == "freeze":
        LOCAL.write_bytes(data)
        if not SEAL.exists():
            SEAL.write_text(digest + "\n", encoding="ascii", newline="\n")
        print("E13 forecast SHA-256", digest)
    else:
        if not SEAL.exists() or LOCAL.read_bytes() != data:
            raise ValueError("Reproduce the E13 forecast before scoring")
        from score_abstention import evaluate
        evaluate(data, limits, digest)


if __name__ == "__main__":
    main()
