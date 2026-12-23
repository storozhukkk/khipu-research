"""E14. Minimize the paired match margin with a bound on each addition."""
from contextlib import closing
import csv
from functools import lru_cache
import hashlib
from itertools import combinations, product
import json
import sqlite3

from build import DB
from inputs import ROOT, require
from puruchuco_alignment import CODES, SHIFTS, score, solve
from puruchuco_bounds import read, reading

PLAN = ROOT / "experiments/E14-forecast.csv"
DIGEST = "2889fbd85a9fef9cdc851efaecfd68f45bbbaf77ab4ef5d863d950d0bc8c5268"
OUTPUT = ROOT / "reports/puruchuco_additions.json"
P13 = "UR067 p13"
BLOCKS = [tuple(f"UR068 p{p+i}" for p in (14, 34, 54)) for i in range(20)]
PAIRS = [(f"UR066 p{13+i}", f"UR067 p{13+i}") for i in range(20)]


def inventory(db):
    rows = read(db)
    floors, uncertain, extra = {}, {}, []
    for (kh, p), entry in sorted(rows.items()):
        end, value, zeros = entry
        key = f"{CODES[kh]} p{p}"
        floors[key] = value or 0
        if reading("knotted_end", *entry) is None:
            uncertain[key] = dict(end=end, recorded=value, zero_knots=zeros)
            if reading("unknown", *entry) is not None:
                extra.append(key)
    if len(uncertain) != 30 or len(extra) != 8 or floors[P13] != 0 or P13 not in uncertain:
        raise ValueError("Check E12 eligibility")
    change = db.execute("""
        SELECT old, new FROM changes WHERE book='KH0304' AND what='Cords / p13 / value'
    """).fetchall()
    current = db.execute("""
        SELECT value FROM kfg WHERE edition='2026' AND book='KH0304' AND name='p13'
    """).fetchall()
    if change != [("0", "6")] or current != [(6,)]:
        raise ValueError("Check the S03 correction")
    return floors, uncertain, extra, current[0][0]


def representatives(bounds, targets):
    """Inside each segment only coincidences with the two neighboring sums matter."""
    a, b = bounds
    cuts = {a, b+1}
    for low, high in targets:
        cuts.update(x for x in (low, high+1) if a < x <= b)
    cuts = sorted(cuts)
    return [v for start, end in zip(cuts, cuts[1:]) for v in range(start, min(start+3, end))]


def respond(prev, current, target):
    lo, hi = target
    if lo <= prev <= hi:
        return prev
    return lo + int(lo == current and lo < hi)


@lru_cache(maxsize=2048)
def minimum(sources, targets):
    n = len(sources)
    choices = [representatives(interval, targets[i] + targets[(i+1) % n])
               for i, interval in enumerate(sources)]

    def cost(sums):
        return sum((v == sums[i]) - (v == sums[i-1])
                   for i, pair in enumerate(targets) for bounds in pair
                   for v in (respond(sums[i-1], sums[i], bounds),))

    return min((cost(sums), sums) for sums in product(*choices))


def paired(domains, shift):
    """The rotation has four orbits. Return the minimum and a common assignment."""
    values = {}
    margin = 0
    for start in range(4):
        order = [(start + shift*j) % 20 for j in range(5)]
        sources = tuple(tuple(map(sum, zip(*(domains[k] for k in BLOCKS[i])))) for i in order)
        targets = tuple(tuple(domains[k] for k in PAIRS[i]) for i in order)
        part, sums = minimum(sources, targets)
        margin += part
        for j, i in enumerate(order):
            remaining = sums[j] - sources[j][0]
            for key in BLOCKS[i]:
                lo, hi = domains[key]
                added = min(remaining, hi-lo)
                values[key] = lo + added
                remaining -= added
            for key in PAIRS[i]:
                values[key] = respond(sums[j-1], sums[j], domains[key])
    if score(values, 0) - score(values, shift) != margin:
        raise ValueError("Inconsistent common assignment")
    return margin, values


def analyze(db, prediction):
    floors, uncertain, extra, correction = inventory(db)
    controls = {}
    for pool in (uncertain.keys() - set(extra), uncertain.keys()):
        free = floors | dict.fromkeys(pool)
        controls[str(len(pool))] = min(solve(free, s)[0] for s in SHIFTS)
    if controls != {"22": 7, "30": -11} or int(prediction["fixed_p13"]) != correction:
        raise ValueError("Check E12 controls or forecast")
    cap = max(max(floors.values()), correction, max(sum(floors[k] for k in b) for b in BLOCKS)) + 60
    rows, models = [], {}

    def trial(model, d, confirmed=()):
        bounds = {k: (v, v + (d if k in uncertain and k not in confirmed else 0))
                  for k, v in floors.items()}
        if model == "corrected":
            bounds[P13] = (correction, correction)
        row = dict(model=model, bound=d, confirmed=" | ".join(confirmed))
        outcomes = []
        for s in SHIFTS:
            margin, values = paired(bounds, s)
            row[f"shift_{s}"] = margin
            outcomes.append((margin, s, values))
        rows.append(row)
        return min(outcomes)

    for model in ("corrected", "free"):
        probes = {}

        def check(d):
            if d not in probes:
                probes[d] = trial(model, d)
            return probes[d][0]

        def crossing(limit):
            if check(cap) > limit:
                return None
            lo, hi = -1, cap
            while hi - lo > 1:
                mid = (lo + hi) // 2
                if check(mid) <= limit:
                    hi = mid
                else:
                    lo = mid
            margin, shift, values = probes[hi]
            return dict(bound=hi, previous=check(lo) if lo >= 0 else None, margin=margin,
                        shift=shift, published=score(values, 0), shifted=score(values, shift),
                        assignment={k: values[k] for k in uncertain})

        levels = {str(d): check(d) for d in (0, 1, int(prediction["maximum_addition"]), cap)}
        models[model] = dict(margins=levels, tie_or_worse=crossing(0), loss=crossing(-1))

    primary = models["corrected"]
    inspection = None
    if primary["loss"]:
        d = primary["loss"]["bound"]
        tested = {group: trial("corrected", d, group)[0] for n in range(1, 9)
                  for group in combinations(extra, n)}
        safe = [list(group) for group, margin in tested.items() if margin > 0]
        shortest = [g for g in safe if len(g) == len(safe[0])]
        inspection = dict(bound=d, protected=len(safe), shortest=shortest,
                          singles={key: tested[key,] for key in extra})
    passed = primary["margins"][prediction["maximum_addition"]] >= int(prediction["minimum_lead"])
    return dict(unrestricted=controls, cap=cap, uncertain=uncertain, candidates=extra,
                inspection=inspection, forecast_met=passed, **models), rows


def main():
    require("S01", "S03")
    if hashlib.sha256(PLAN.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Forecast changed")
    with PLAN.open(encoding="ascii", newline="") as stream:
        prediction, = csv.DictReader(stream)
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as db:
        report, rows = analyze(db, prediction)
    OUTPUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n")
    with OUTPUT.with_suffix(".csv").open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print("E14 forecast met", report["forecast_met"], "inspection", report["inspection"])
    for key in ("corrected", "free"):
        print(key, report[key]["margins"], [event and event["bound"] for event in
                                          (report[key]["tie_or_worse"], report[key]["loss"])])


if __name__ == "__main__":
    main()
