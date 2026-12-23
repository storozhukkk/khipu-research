"""E12. Reconstruct lower bounds by requiring subsets of the shifted hits."""
from contextlib import closing
import csv
from functools import lru_cache
from itertools import product
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from inputs import ROOT, RAW, require
from check_puruchuco_bounds import raw


def requirements(parts, pair):
    """Enumerate which of the two shifted equalities we require for one sum."""
    floor = sum(v or 0 for v in parts)
    for selected in product((False, True), repeat=2):
        fixed = {v for v, keep in zip(pair, selected, strict=True) if keep and v is not None}
        if None not in parts:
            fixed.add(floor)
        if len(fixed) > 1:
            continue
        value = next(iter(fixed), None)
        if value is not None and value < floor:
            continue
        targets = tuple(value if keep else v for v, keep in zip(pair, selected, strict=True))
        yield value, targets, sum(selected)


@lru_cache(maxsize=256)
def lower_bound(columns, offset):
    """Compute the best bound over all feasible demands for this phase."""
    n = len(columns)
    options = [requirements(parts, columns[(i + offset) % n][1])
               for i, (parts, _) in enumerate(columns)]
    answer = 2 * n
    for choice in product(*options):
        margin = 0
        for i, (value, _, required) in enumerate(choice):
            # A free equality component can avoid every other component by
            # choosing a fresh high integer. Only fixed coincidences cost hits.
            if value is not None:
                margin += choice[(i - offset) % n][1].count(value)
            margin -= required
        answer = min(answer, margin)
    return answer


def classify(frames):
    table, candidates = {}, {}
    for code, pendants in frames.items():
        for pos, (end, knots) in enumerate(pendants, 14 if code == "UR068" else 13):
            key = f"{code} p{pos}"
            if end in ("B", "C") or not knots or 0 in knots:
                table[key] = None
            else:
                table[key] = sum(knots)
                if end != "K":
                    candidates[key] = dict(recorded=table[key], end=end)
    if len(candidates) != 8 or list(table.values()).count(None) != 22:
        raise ValueError("Unexpected S01 eligibility")
    return table, dict(sorted(candidates.items()))


def frame(table):
    a, b, c = [[v for key, v in sorted(table.items()) if key.startswith(name)]
               for name in ("UR068", "UR067", "UR066")]
    return tuple(zip(zip(a[:20], a[20:40], a[40:], strict=True), zip(b, c, strict=True), strict=True))


def check_example(table, example, best):
    margin, shift, released = best
    if example["released"] != list(released) or example["shift"] != shift:
        raise ValueError("Wrong witness selection")
    expected = {k for k, v in table.items() if v is None} | set(released)
    assigned = example["assigned"]
    if expected != assigned.keys() or any(type(v) is not int or v < 0 for v in assigned.values()):
        raise ValueError("Invalid witness assignments")
    columns = frame(table | assigned)
    actual = {}
    for label, step in (("published", 0), ("shifted", shift)):
        actual[label] = sum(columns[(i + step) % 20][1].count(sum(parts))
                            for i, (parts, _) in enumerate(columns))
    if actual["published"] - actual["shifted"] != margin or any(example[k] != v for k, v in actual.items()):
        raise ValueError("Witness scores disagree")


def shortest(groups):
    groups = list(groups)
    limit = min(map(len, groups), default=None)
    return sorted(list(g) for g in groups if len(g) == limit)


def verify(table, candidates, report, rows):
    margins, safe, verified = [], [], {}
    for flags in product((False, True), repeat=8):
        keys = tuple(k for k, free in zip(candidates, flags, strict=True) if free)
        columns = frame(table | dict.fromkeys(keys))
        row = dict(count=str(len(keys)), released=" | ".join(keys) or "none")
        scores = []
        for d in range(1, 5):
            cost = sum(lower_bound(columns[i::4], d) for i in range(4))
            row[f"shift_{4*d}"] = str(cost)
            scores.append((cost, 4 * d, keys))
        verified[keys] = row
        best = min(scores)
        margins.append(best)
        if best[0] > 0:
            safe.append(sorted(candidates.keys() - set(keys)))

    if rows != [verified[key] for key in sorted(verified, key=lambda k: (len(k), k))]:
        raise ValueError("Subset CSV disagrees with raw knot rows")
    minima = [min(m for m, s, g in margins if len(g) == n) for n in range(9)]
    expected = dict(candidates=candidates, unknowns=22, worst_by_count=minima,
                    forecast_met=min(minima[:5]) < 0, confirm=shortest(safe))
    for name, cutoff in (("tie_or_loss", 0), ("loss", -1)):
        eligible = [row for row in margins if row[0] <= cutoff]
        sets = shortest(row[2] for row in eligible)
        if sets:
            best = min(row for row in eligible if len(row[2]) == len(sets[0]))
            example = report[name]["witness"]
            check_example(table, example, best)
            expected[name] = dict(sets=sets, minimum=len(sets[0]), witness=example)
        else:
            expected[name] = dict(sets=[], witness=None)
    if expected != report:
        raise ValueError("E12 summary disagrees with independent enumeration")


if __name__ == "__main__":
    require("S01")
    with closing(sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as db:
        table, candidates = classify(raw(db))
    dest = ROOT / "reports/puruchuco_alignment.json"
    with dest.with_suffix(".csv").open(encoding="utf8", newline="") as stream:
        verify(table, candidates, json.loads(dest.read_text(encoding="utf8")), list(csv.DictReader(stream)))
    print("E12 verified 1,024 paired margins, both examples and the confirmation sets from S01.")
