"""E19. Freeze the five E18 rules with entire families or sites withheld."""
import argparse
from contextlib import closing
from hashlib import sha256
import json
import sqlite3

from inputs import DERIVED, RAW, ROOT, require
from previous_color import SITES, fit, load, predict

DIGEST = ROOT / "experiments/E19-forecast.sha256"
FORECAST = DERIVED / "e19-forecast.json"

# All non-singleton blocks of eligible records in the frozen register.
BLOCKS = {
    "L": "0237 0240 0242 0243 0245 0246 0247 0253 0254 0256 0257",
    "I": "0113 0117 0119 0123 0129 0137 0141 0144 0158 0159 0168 0181 0183 0196",
    "P": "0112 0124 0135 0140 0147 0150 0160 0161 0180 0182 0187 0189 0192 0456",
    "VA": "0478 0479 0480",
    "U": "0491 0492 0494 0502 0503 0504 0505 0506 0507 0510 0511 0512 0514 0517",
    "J": "0608 0610",
}
FAMILY = {"KH" + kh: block for block, members in BLOCKS.items() for kh in members.split()}


def assignment(records, sample, case):
    """Remove records before either training or testing, without splitting families."""
    active = {}
    for k in {k for k, _ in sample}:
        site, kh = records[k]
        block = FAMILY.get(kh, kh)
        if case == "joined_L" and kh == "KH0258":
            block = "L"
        if (case == "without_kh0237" and kh == "KH0237") or case == "without_" + block:
            continue
        active[k] = site, block
    return active


def forecast(sample, active, design):
    rows = []
    models = {}
    for (record, width), groups in sample.items():
        if record not in active:
            continue
        site, block = active[record]
        key = site, block if design == "family" else None, width
        if key not in models:
            if design == "family":
                donors = {k for k, (s, b) in active.items() if s == site and b != block}
            else:
                # Exclude every linked family, even when its local member lacks this width.
                held = {b for s, b in active.values() if s == site}
                donors = {k for k, (_, b) in active.items() if b not in held}
            models[key] = fit(group for k in donors for group in sample.get((k, width), {}).values())
        model = models[key]
        for g, codes in groups.items():
            for slot, prev in enumerate(codes[:-1], 2):
                votes = predict(model, slot, prev) if model else (
                    None, None, prev, None, None, False, False)
                rows.append((record, g, slot, *votes))
    return sorted(rows)


def forecasts(records, sample):
    ids = {k for k, _ in sample}
    if (len(ids), sum(map(len, sample.values())), {records[k][0] for k in ids}) != (
            79, 662, set(SITES)) or FAMILY.keys() - {records[k][1] for k in ids}:
        raise ValueError("Unexpected cohort or missing registered family members")
    cases = ["full", "without_kh0237", "without_L", "without_I", "without_P", "without_U"]
    results = {}
    for design in ("family", "site"):
        names = cases + (["joined_L"] if design == "family" else [])
        results[design] = {name: forecast(sample, assignment(records, sample, name), design)
                           for name in names}
        if len(results[design]["full"]) != 3159:
            raise ValueError("Unexpected E18 target count")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["freeze", "score"])
    args = parser.parse_args()
    require("S01")
    with closing(sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as db:
        records, sample, coverage = load(db)
    results = forecasts(records, sample)
    data = json.dumps(results, sort_keys=True, separators=(",", ":")).encode()
    digest = sha256(data).hexdigest()
    if DIGEST.exists() and DIGEST.read_text().strip() != digest:
        raise ValueError("Predictions differ from the registered E19 forecast")
    if args.action == "freeze":
        DERIVED.mkdir(parents=True, exist_ok=True)
        FORECAST.write_bytes(data)
        if not DIGEST.exists():
            DIGEST.write_text(digest + "\n", encoding="ascii", newline="\n")
        print("E19 forecast SHA-256", digest)
    else:
        if not DIGEST.exists() or not FORECAST.exists() or FORECAST.read_bytes() != data:
            raise ValueError("Reproduce the frozen forecast before scoring")
        from score_next_color_transfer import score
        score(records, sample, coverage, results, digest)


if __name__ == "__main__":
    main()
