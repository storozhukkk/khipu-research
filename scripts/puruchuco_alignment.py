"""E12. Minimize the paired Puruchuco match margin over common completions."""
from contextlib import closing
import csv
import hashlib
from itertools import combinations, product
import json
import sqlite3

from build import DB
from inputs import ROOT, require
from puruchuco_bounds import read, reading

FORECAST = ROOT / "experiments/E12-forecast.csv"
SHA = "e008742600efc6930f85507f44ccb53faa8567f74156febea76f7146764ef2fc"
SHIFTS = (4, 8, 12, 16)
CODES = {"KH0303": "UR066", "KH0304": "UR067", "KH0305": "UR068"}


def cycle(sources, targets):
    """One orbit in shift order. Each source is (fixed subtotal, can increase)."""
    # Unknown target i can always copy sum i-1. For distinct sums it
    # contributes -1 to the margin. For equal sums it always contributes 0.
    # A free sum need only try the next fixed targets and a fresh integer.
    # Moving any other value to a fresh one can only reduce the margin.
    reserved = {value for pair in targets for value in pair}
    reserved.update(floor for floor, _ in sources)
    choices = []
    for i, (floor, free) in enumerate(sources):
        if not free:
            choices.append([floor])
            continue
        other = floor
        while other in reserved:
            other += 1
        reserved.add(other)
        following = targets[(i + 1) % len(targets)]
        choices.append(sorted({other} | {v for v in following if v is not None and v >= floor}))

    def margin(sums):
        gap = 0
        for i, pair in enumerate(targets):
            for value in pair:
                if value is None:
                    value = sums[i - 1]
                gap += (sums[i] == value) - (sums[i - 1] == value)
        return gap

    return min((margin(sums), sums) for sums in product(*choices))


def solve(values, shift):
    """Keep a single assignment per physical pendant across both scores."""
    result = {}
    margin = 0
    for start in range(4):
        indices = [(start + j * shift) % 20 for j in range(5)]
        blocks = [[f"UR068 p{i + p}" for p in (14, 34, 54)] for i in indices]
        pairs = [[f"{obj} p{13 + i}" for obj in ("UR066", "UR067")] for i in indices]
        sources = [(sum(values[k] or 0 for k in block), any(values[k] is None for k in block))
                   for block in blocks]
        targets = [[values[k] for k in pair] for pair in pairs]
        cost, sums = cycle(sources, targets)
        margin += cost
        for i, block in enumerate(blocks):
            remaining = sums[i] - sources[i][0]
            for key in block:
                if values[key] is None:
                    result[key] = remaining
                    remaining = 0
            for key in pairs[i]:
                if values[key] is None:
                    result[key] = sums[i - 1]
    return margin, result


def score(values, shift):
    hits = 0
    for i in range(20):
        total = sum(values[f"UR068 p{p + i}"] for p in (14, 34, 54))
        pos = 13 + (i + shift) % 20
        hits += sum(total == values[f"{obj} p{pos}"] for obj in ("UR066", "UR067"))
    return hits


def smallest(groups):
    groups = sorted(groups, key=lambda x: (len(x), x))
    if not groups:
        return []
    return [group for group in groups if len(group) == len(groups[0])]


def analyze(inventory, budget, lead):
    base, candidates = {}, {}
    for (kh, pos), entry in sorted(inventory.items()):
        name = f"{CODES[kh]} p{pos}"
        base[name] = reading("unknown", *entry)
        if base[name] is not None and entry[0] != "K":
            candidates[name] = dict(end=entry[0], recorded=base[name])
    unknowns = list(base.values()).count(None)
    if (len(base), unknowns, len(candidates)) != (100, 22, 8):
        raise ValueError("E09 frame changed, check eligibility before scoring")

    rows, margins = [], {}
    for n in range(len(candidates) + 1):
        for group in combinations(candidates, n):
            values = base | dict.fromkeys(group)
            row = {"count": n, "released": " | ".join(group) or "none"}
            costs = {}
            for shift in SHIFTS:
                costs[shift], _ = solve(values, shift)
                row[f"shift_{shift}"] = costs[shift]
            rows.append(row)
            margins[group] = min((cost, s) for s, cost in costs.items())

    def threshold(limit):
        sets = smallest(g for g, (m, _) in margins.items() if m <= limit)
        if not sets:
            return dict(sets=[], witness=None)
        margin, shift, group = min((*margins[g], g) for g in sets)
        values = base | dict.fromkeys(group)
        _, assigned = solve(values, shift)
        completed = values | assigned
        published = score(completed, 0)
        shifted = score(completed, shift)
        if published - shifted != margin:
            raise ValueError("Inconsistent paired assignment")
        witness = dict(released=group, shift=shift, published=published,
                       shifted=shifted, assigned=assigned)
        return dict(minimum=len(group), sets=sets, witness=witness)

    protect = smallest(sorted(candidates.keys() - set(g)) for g, (m, _) in margins.items() if m > 0)
    by_count = [min(m for g, (m, _) in margins.items() if len(g) == n)
                for n in range(len(candidates) + 1)]
    return dict(unknowns=unknowns, candidates=candidates, worst_by_count=by_count,
                forecast_met=min(by_count[:budget + 1]) <= -lead,
                tie_or_loss=threshold(0), loss=threshold(-1), confirm=protect), rows


def main():
    require("S01")
    if hashlib.sha256(FORECAST.read_bytes()).hexdigest() != SHA:
        raise ValueError("Frozen E12 forecast changed")
    with FORECAST.open(encoding="ascii", newline="") as stream:
        prediction, = csv.DictReader(stream)
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as db:
        report, rows = analyze(read(db), int(prediction["maximum_extra_unknowns"]),
                               int(prediction["minimum_shifted_lead"]))
    dest = ROOT / "reports/puruchuco_alignment.json"
    dest.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n")
    with dest.with_suffix(".csv").open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print("E12 worst margins by number released:", report["worst_by_count"])


if __name__ == "__main__":
    main()
