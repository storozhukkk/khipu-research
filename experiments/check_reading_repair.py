"""E11. Recompute all three slots per method from the raw S01 tables."""
from collections import Counter
from contextlib import closing
import csv
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
PAIRS = {
    "HP055": [(97, 586)], "Huacho": [(192, 469), (192, 470)],
    "Nazca": [(362, 49), (143, 591)], "Inkawasi": [(491, 503), (492, 504), (502, 514)],
    "Leymebamba": [(245, 242)], "UR053": [(284, 285)],
    "Ica": [(128, 137)], "Pachacamac": [(132, 456)],
}
METHODS = ["frequency", "arithmetic", "local", "paired", "reversed"]


def check(actual, expected, where):
    if actual != expected:
        raise ValueError(f"{where}: got {actual!r}, expected {expected!r}")


def raw(db, number):
    values = {}
    for ordinal, end, count, zeros, total in db.execute("""
        SELECT c.cord_ordinal,c.termination,count(k.knot_id),
               sum(k.knot_value_type = 0),sum(k.knot_value_type)
        FROM khipu_main m JOIN cord c USING(khipu_id)
        LEFT JOIN knot k USING(cord_id)
        WHERE m.okr_num=? AND c.cord_level=1
        GROUP BY c.cord_id
    """, (f"KH{number:04}",)):
        if ordinal in values:
            raise ValueError("Duplicate ordinal")
        usable = end not in ("B", "C") and count and not zeros and total > 0
        values[ordinal] = total if usable else 0
    # Zero is a sentinel here. A window containing it can never supply evidence.
    return [values.get(p, 0) for p in range(1, max(values) + 1)]


def arithmetic(seq):
    """Enumerate full windows and both possible locations of their total."""
    effect = Counter()
    for start in range(len(seq)):
        for stop in range(start + 3, min(len(seq), start + 13) + 1):
            window = seq[start:stop]
            if not all(window):
                break
            for head in (start, stop - 1):
                diff = sum(window) - 2 * seq[head]
                if abs(diff) <= 1:
                    for i in range(start, stop):
                        for edit in (-1, 1):
                            new = diff + (-edit if i == head else edit)
                            effect[i, edit] += (new == 0) - (diff == 0)
    return effect


def neighbors(seq):
    counts = Counter()
    for left, center, right in zip([0] + seq, seq, seq[1:] + [0]):
        if center:
            if left:
                counts[left, center, 0] += 1
            if right:
                counts[0, center, right] += 1
            if left and right:
                counts[left, center, right] += 1
    return counts


def solve(objects, references):
    """Choose each address's best edit first, then compete across the block."""
    winners = {m: {} for m in METHODS}
    for kh, seq in objects.items():
        sums, freq = arithmetic(seq), Counter(seq)
        home, source = neighbors(seq), references[kh]
        for i, value in enumerate(seq):
            if not value:
                continue
            left = seq[i-1] if i else 0
            right = seq[i+1] if i+1 < len(seq) else 0
            for y in (value-1, value+1):
                if not y:
                    continue
                ratio = (freq[y] + 1) / freq[value]
                change = sums[i, y-value]
                first = [0, change, change, change, change]
                second = [0] * 5
                patterns = [(left, 0), (0, right)]
                if left and right:
                    patterns.append((left, right))
                for a, b in patterns:
                    if not (a or b):
                        continue
                    scores = first if a and b else second
                    own = 1 + home[a, y, b] - home[a, value, b]
                    scores[2] += own
                    scores[3] += own + source[a, y, b] - source[a, value, b]
                    scores[4] += own + source[b, y, a] - source[b, value, a]
                for m, x, z in zip(METHODS, first, second):
                    if (x, z, ratio) > (0, 0, 1):
                        row = (x, z, ratio, -kh, -i-1, -y, value)
                        winners[m][kh, i] = max(winners[m].get((kh, i), ()), row)
    return {m: [(-k, -p, v, -y, x, z, f) for x, z, f, k, p, y, v in
                sorted(w.values(), reverse=True)[:3]] for m, w in winners.items()}


def verify_block(db, name, expected, csv_rows, joint):
    objects, references = {}, {}
    for a, b in PAIRS[name]:
        partner = raw(db, a)
        if a == 192:
            partner = partner[:104] if b == 470 else partner[127:223]
        references[b] = neighbors(partner[::-1] if b == 242 else partner)
        objects[b] = raw(db, b)
    cases = [(None, None, None)] + [
        (kh, i, new) for kh, seq in objects.items() for i, v in enumerate(seq)
        if v for new in (v-1, v+1) if new > 0
    ]
    count = len(cases) - 1
    check(count, expected["trials"], name)
    stats = {m: Counter(exact=0, located=0, issued=0, abstentions=0, sham_alerts=0) for m in METHODS}
    for trial, (kh, i, new) in enumerate(cases):
        trial_input = {k: v.copy() for k, v in objects.items()}
        if trial:
            trial_input[kh][i] = new
        correct = set()
        for method, top in solve(trial_input, references).items():
            for slot in range(3):
                proposal = list(map(str, top[slot])) if slot < len(top) else [""] * 7
                check(next(csv_rows), [name, str(trial), method, str(slot+1)] + proposal,
                      (name, trial, method, slot))
            totals = stats[method]
            if trial:
                totals["issued"] += len(top)
                totals["abstentions"] += 3 - len(top)
                for obj, pos, _, y, *_ in top:
                    if (obj, pos) == (kh, i+1):
                        totals["located"] += 1
                        if y == objects[kh][i]:
                            totals["exact"] += 1
                            correct.add(method)
            else:
                totals["sham_alerts"] += len(top)
        if trial:
            for method, table in joint.items():
                if "paired" in correct:
                    table["both" if method in correct else "paired_only"] += 1
                else:
                    table["other_only" if method in correct else "neither"] += 1
    check(stats, expected["methods"], name)
    return {m: Fraction(v["exact"], count) for m, v in stats.items()}


def main():
    report = json.loads((ROOT / "reports/reading_repair.json").read_text())
    frozen = ROOT / "data/derived/reading_repair.csv"
    digest = hashlib.sha256(frozen.read_bytes()).hexdigest()
    check(digest, (ROOT / "experiments/E11-forecast.sha256").read_text().strip(), "seal")
    check(digest, report["forecast_sha256"], "report")
    source = (ROOT / "data/raw/khipu.db").as_uri() + "?mode=ro"
    with closing(sqlite3.connect(source, uri=True)) as db, frozen.open(newline="") as stream:
        rows = csv.reader(stream)
        next(rows)
        joint = {m: Counter(both=0, paired_only=0, other_only=0, neither=0)
                 for m in METHODS if m != "paired"}
        rates = {k: verify_block(db, k, report["blocks"][k], rows, joint) for k in PAIRS}
        check(next(rows, None), None, "trailing row")
    check(joint, report["joint"], "paired outcomes")
    check(len(PAIRS), report["shams"], "unchanged trials")
    blocks = list(report["blocks"].values())
    check(sum(b["trials"] for b in blocks), report["pooled"]["trials"], "trial count")
    means = {m: sum(r[m] for r in rates.values()) / len(rates) for m in METHODS}
    for m in METHODS:
        sums = {k: sum(b["methods"][m][k] for b in blocks) for k in blocks[0]["methods"][m]}
        check(sums, report["pooled"]["methods"][m], m)
        check(float(means[m]), report["mean"][m], m)

    def margin(omit):
        return min(sum(row["paired"] - row[m] for k, row in rates.items() if k not in omit)
                   for m in METHODS[:3]) / (len(rates) - len(omit))

    gain = margin(set())
    check(float(gain), report["gain"], "gain")
    omitted = {k: float(margin({k})) for k in rates}
    check(omitted, report["omit_gain"], "omissions")
    check(float(margin({"Huacho", "Pachacamac"})), report["omit_huacho_pachacamac_gain"], "region")
    check(gain * 20 >= 1 and min(omitted.values()) > 0 and means["paired"] > means["reversed"],
          report["passed"], "decision")
    print("Verified all slots and block counts. Exact gain", gain)


if __name__ == "__main__":
    main()
