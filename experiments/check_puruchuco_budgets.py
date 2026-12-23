"""Recount E16 from raw records by enumerating sums and sorting target gains."""
import csv
from itertools import product
import json

from check_puruchuco_additions import example, expect, originals
from check_puruchuco_alignment import frame
from inputs import ROOT, require


def source_options(parts):
    """For each attainable total, how many addends must rise?"""
    total = sum(a for a, b in parts)
    yield total, 0
    # The largest capacities cover the greatest possible rise with k changes.
    for k, width in enumerate(sorted((b-a for a, b in parts), reverse=True), 1):
        for _ in range(width):
            total += 1
            yield total, k


def recount(columns, step):
    """Enumerate every vector of source sums in a residue class."""
    count = sum(a < b for parts, pair in columns for a, b in parts + pair)
    leads = [2*len(columns)] * (count + 1)
    options = [source_options(parts) for parts, _ in columns]
    for configuration in product(*options):
        sums, costs = zip(*configuration)
        budget, lead, gains = sum(costs), 0, []
        for i, (_, pair) in enumerate(columns):
            current, rival = sums[i], sums[(i-step) % len(columns)]
            for a, b in pair:
                base = (current == a) - (rival == a)
                lead += base
                if a < b:
                    best = min((current == x) - (rival == x) for x in range(a, b+1))
                    if best < base:
                        gains.append(base-best)
        leads[budget] = min(leads[budget], lead)
        # With sums fixed, each useful target change costs one independently.
        for gain in sorted(gains, reverse=True):
            budget += 1
            lead -= gain
            leads[budget] = min(leads[budget], lead)
    for k in range(1, len(leads)):
        leads[k] = min(leads[k], leads[k-1])
    return leads


def curve(intervals, step):
    columns = frame(intervals)
    partial = [recount(columns[i::4], step) for i in range(4)]
    leads = [40] * (sum(len(row)-1 for row in partial) + 1)
    for choices in product(*(enumerate(row) for row in partial)):
        budgets, scores = zip(*choices)
        n = sum(budgets)
        leads[n] = min(leads[n], sum(scores))
    return leads


def witness(bounds, uncertain, scores, event, budget):
    changes = event["changed_to"]
    expect(len(changes), budget, "Change count")
    if any(k not in uncertain or x <= bounds[k][0] for k, x in changes.items()):
        raise ValueError("Each listed change must increase an uncertain cord")
    fills = sum(uncertain[k]["recorded"] is None for k in changes)
    expect((event["fills"], event["increases"]), (fills, budget-fills), "Types of change")
    full = {k: changes.get(k, bounds[k][0]) for k in uncertain}
    example(bounds, uncertain, dict(event, assignment=full), scores)


def verify(report, rows):
    floors, uncertain, _ = originals()
    expect(report["uncertain"], uncertain, "Source flags")
    expect(report["cap"], 13, "Addition cap")
    expected = []
    for model in ("corrected", "free"):
        result = report[model]
        for cap in (12, 13):
            intervals = {k: (v, v+cap if k in uncertain else v) for k, v in floors.items()}
            if model == "corrected":
                intervals["UR067 p13"] = (6, 6)
            scores = {str(4*s): curve(intervals, s) for s in range(1, 5)}
            controls = {s: values[-1] for s, values in scores.items()}
            expect(result["controls"][str(cap)], controls, "Unrestricted margins")
            expect(min(controls.values()), 2 if cap == 12 else -1, "E14 reproduction")
        worst = []
        for budget, values in enumerate(zip(*scores.values(), strict=True)):
            worst.append(min(values))
            row = {"model": model, "budget": str(budget), "worst": str(min(values))}
            row.update({f"shift_{s}": str(values[i]) for i, s in enumerate(scores)})
            expected.append(row)
        expect(result["adjustable"], len(worst)-1, "Adjustable count")
        expect(result["worst"], worst, "Budget curve")
        for event, limit in (("tie_or_worse", 0), ("loss", -1)):
            first = next(k for k, v in enumerate(worst) if v <= limit)
            entry = result[event]
            expect(entry["budget"], first, "Smallest budget")
            expect(entry["previous"], worst[first-1] if first else None, "Previous lead")
            witness(intervals, uncertain, [v[first] for v in scores.values()], entry, first)
        if model == "corrected":
            expect(report["forecast_met"], worst[14] >= 0, "Forecast")
    expect(rows, expected, "CSV margins and coverage")


if __name__ == "__main__":
    require("S01", "S03")
    path = ROOT / "reports/puruchuco_budgets.json"
    with path.with_suffix(".csv").open(encoding="utf8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    verify(json.loads(path.read_text(encoding="utf8")), rows)
    print(f"E16 verified {4*len(rows)} budget margins, E14 controls and four threshold assignments.")
