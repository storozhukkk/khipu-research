"""E16. Minimize the published lead at each limit on changed pendants."""
from contextlib import closing
import csv
from functools import lru_cache
import hashlib
from itertools import product
import json
import sqlite3

from build import DB
from inputs import ROOT, require
from puruchuco_additions import BLOCKS, P13, PAIRS, inventory, paired
from puruchuco_alignment import SHIFTS, score

FORECAST = ROOT / "experiments/E16-forecast.csv"
DIGEST = "dc66463299041eb40036d5c88841a3a2f9263c648dade090b56f2f5743de481e"
OUTPUT = ROOT / "reports/puruchuco_budgets.json"


def keep(table, key, choice):
    if key not in table or choice < table[key]:
        table[key] = choice


def assignments(bounds):
    for values in product(*(range(a, b + 1) for a, b in bounds)):
        yield sum(x > a for x, (a, _) in zip(values, bounds)), values


def sums(parts):
    # The two scores only see a column total. Keep its cheapest realization.
    result = {}
    for cost, values in assignments(parts):
        keep(result, sum(values), (cost, values))
    return result


@lru_cache(maxsize=8192)
def responses(pair, previous, current):
    best = {}
    for cost, values in assignments(pair):
        keep(best, cost, (values.count(current) - values.count(previous), values))
    return best


def cycle(columns):
    """One cycle in shift order. Keep a witness for each useful cost."""
    totals = [sums(parts) for parts, _ in columns]
    best = {}
    # Guess the last sum, then require that same sum on closing the cycle.
    for last in totals[-1]:
        paths = {(last, 0): (0, ())}
        for i, (_, pair) in enumerate(columns):
            updated = {}
            for current, (used, terms) in totals[i].items():
                if i == len(columns) - 1 and current != last:
                    continue
                for (previous, cost), (lead, path) in paths.items():
                    for n, (delta, targets) in responses(pair, previous, current).items():
                        keep(updated, (current, cost + used + n),
                             (lead + delta, path + (terms + targets,)))
            paths = updated
        for (_, cost), choice in paths.items():
            keep(best, cost, choice)
    return best


def optimize(bounds, shift):
    combined = {0: (0, ())}
    for start in range(4):
        order = [(start + shift * j) % 20 for j in range(5)]
        # End at a column with as few possible totals as possible.
        stop = min(range(5), key=lambda j: sum(bounds[k][1] - bounds[k][0] for k in BLOCKS[order[j]]))
        order = order[stop+1:] + order[:stop+1]
        parts = [tuple(bounds[k] for k in BLOCKS[i]) for i in order]
        pairs = [tuple(bounds[k] for k in PAIRS[i]) for i in order]
        names = [BLOCKS[i] + PAIRS[i] for i in order]
        updated = {}
        for cost, (lead, path) in cycle(list(zip(parts, pairs))).items():
            choices = tuple((k, v) for keys, values in zip(names, path)
                            for k, v in zip(keys, values) if v > bounds[k][0])
            for spent, (margin, changes) in combined.items():
                keep(updated, spent + cost, (margin + lead, changes + choices))
        combined = updated
    return combined


def study(bounds, uncertain, model, controls):
    options = {}
    for shift in SHIFTS:
        table = optimize(bounds, shift)
        if min(lead for lead, _ in table.values()) != controls["13"][str(shift)]:
            raise ValueError("E14 margin mismatch")
        options[shift] = table

    def witness(budget, shift, lead, changes, previous):
        values = {k: a for k, (a, _) in bounds.items()} | dict(changes)
        a, b = score(values, 0), score(values, shift)
        if a - b != lead or len(changes) != budget:
            raise ValueError("Invalid threshold assignment")
        fills = sum(uncertain[k]["recorded"] is None for k, _ in changes)
        return dict(budget=budget, previous=previous, margin=lead, shift=shift,
                    published=a, shifted=b, fills=fills, increases=budget-fills,
                    changed_to=dict(changes))

    total = sum(a < b for a, b in bounds.values())
    result = dict(adjustable=total, controls=controls, worst=[])
    rows = []
    for budget in range(total + 1):
        row = dict(model=model, budget=budget)
        candidates = []
        for shift, table in options.items():
            lead, changes = min(choice for cost, choice in table.items() if cost <= budget)
            row[f"shift_{shift}"] = lead
            candidates.append((lead, shift, changes))
        lead, shift, changes = min(candidates)
        row["worst"] = lead
        rows.append(row)
        for label, threshold in (("tie_or_worse", 0), ("loss", -1)):
            if label not in result and lead <= threshold:
                previous = result["worst"][-1] if budget else None
                result[label] = witness(budget, shift, lead, changes, previous)
        result["worst"].append(lead)
    return result, rows


def analyze(db, prediction):
    floors, uncertain, _, correction = inventory(db)
    if correction != prediction["fixed_p13"] or prediction["cap"] != 13:
        raise ValueError("Check E14 inputs")
    report = dict(uncertain=uncertain, cap=prediction["cap"])
    rows = []
    for model in ("corrected", "free"):
        controls = {}
        for cap, expected in ((12, 2), (13, -1)):
            bounds = {k: (v, v + cap if k in uncertain else v) for k, v in floors.items()}
            if model == "corrected":
                bounds[P13] = (correction, correction)
            scores = {str(s): paired(bounds, s)[0] for s in SHIFTS}
            if min(scores.values()) != expected:
                raise ValueError("E14 control failed")
            controls[str(cap)] = scores
        report[model], entries = study(bounds, uncertain, model, controls)
        rows.extend(entries)
    lead = report["corrected"]["worst"][prediction["maximum_changed"]]
    report["forecast_met"] = lead >= prediction["minimum_lead"]
    return report, rows


def read_prediction():
    if hashlib.sha256(FORECAST.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Forecast changed")
    with FORECAST.open(encoding="ascii", newline="") as stream:
        record, = csv.DictReader(stream)
    return {k: int(v) for k, v in record.items()}


def main():
    require("S01", "S03")
    prediction = read_prediction()
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as db:
        report, rows = analyze(db, prediction)
    OUTPUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n")
    with OUTPUT.with_suffix(".csv").open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for mode in ("corrected", "free"):
        result = report[mode]
        print(mode, "first tie or loss", result["tie_or_worse"]["budget"],
              "first strict loss", result["loss"]["budget"])


if __name__ == "__main__":
    main()
