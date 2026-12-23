"""E15. Price each exact hit in control alerts using raw S01 rankings."""
from collections import Counter
from contextlib import closing
import csv
from fractions import Fraction
import json
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from check_abstention import METHODS, eligible, source, training, variants
from check_reading_repair import check, solve
from inputs import require


def reconstruct(frames):
    controls = {name: solve(*frame) for name, frame in frames.items()}
    trials = Counter()
    rows = {m: [] for m in METHODS}
    for name, (targets, partners) in frames.items():
        pools = {m: training(controls, name, m, False) for m in METHODS}
        for display, answer in variants(targets):
            trials[name] += answer is not None
            rankings = solve(display, partners)
            for m in METHODS:
                for proposal in rankings[m]:
                    score = proposal[4:]
                    rows[m].append((name, score, answer is None, proposal[:4] == answer,
                                    eligible(score, *pools[m])))
    return trials, rows


def cheapest_floor(rows, budget):
    # Every hit forces all controls with equal or larger scores. The weakest
    # affordable hit includes every other affordable hit, even across ties.
    controls = [s for _, s, control, _, _ in rows if control]
    return min((s for _, s, _, hit, _ in rows
                if hit and sum(c >= s for c in controls) <= budget), default=None)


def above(rows, floor):
    return [r for r in rows if floor is not None and r[1] >= floor]


def rates(rows, trials):
    exact = Counter(name for name, _, _, hit, _ in rows if hit)
    return sum(Fraction(exact[k], n) for k, n in trials.items()) / len(trials)


def verify(method, rows, trials, table):
    original = rates(rows, trials)

    def summary(selected):
        mean = rates(selected, trials)
        alerts = sum(r[2] for r in selected)
        return dict(alerts=alerts, hits=sum(r[3] for r in selected),
                    unused=3*sum(trials.values())-len(selected)+alerts,
                    mean=float(mean), retention=float(mean/original))

    def point(floor):
        return dict(floor=list(floor) if floor is not None else None,
                    **summary(above(rows, floor)))

    budgets = [cheapest_floor(rows, b) for b in range(25)]
    for b, floor in enumerate(budgets):
        r = point(floor)
        expected = [method, b, r["alerts"], r["hits"], r["unused"], r["mean"],
                    r["retention"], *(floor or ("",)*3)]
        check(next(table), list(map(str, expected)), (method, b))

    blocks, omissions = {}, {}
    kept = above(rows, budgets[12])
    for name, n in trials.items():
        hits = sum(r[3] for r in rows if r[0] == name)
        remaining = sum(r[3] for r in kept if r[0] == name)
        blocks[name] = dict(trials=n, original=hits, kept=remaining, lost=hits-remaining)
        subset = [r for r in rows if r[0] != name]
        others = {k: v for k, v in trials.items() if k != name}
        limit = cheapest_floor(subset, 10)
        omissions[name] = float(rates(above(subset, limit), others) / rates(subset, others))

    scores = {r[1] for r in rows}
    controls = sorted((r[1] for r in rows if r[2]), reverse=True)
    check((len(controls), sum(r[3] for r in rows)),
          (24, {"frequency": 354, "paired": 300}[method]), method)
    minimum = next(i for i, f in enumerate(budgets)
                   if rates(above(rows, f), trials) >= original * Fraction(9, 10))
    return dict(score_levels=len(scores), original=point(min(scores)), at_12=point(budgets[12]),
                crossing=point(controls[12]), min_alerts_for_90=minimum, feasible=minimum <= 12,
                e13=summary([r for r in rows if r[4]]), blocks=blocks, omit_retention=omissions)


if __name__ == "__main__":
    require("S01")
    url = (ROOT / "data/raw/khipu.db").as_uri() + "?mode=ro"
    with closing(sqlite3.connect(url, uri=True)) as db:
        trials, slots = reconstruct(source(db))
    check((len(trials), sum(trials.values())), (8, 2206), "frame")
    with (ROOT / "reports/score_cutoffs.csv").open(newline="") as stream:
        table = csv.reader(stream)
        check(next(table), "method budget alerts hits unused mean retention first second ratio".split(),
              "budget columns")
        methods = {m: verify(m, slots[m], trials, table) for m in METHODS}
        check(next(table, None), None, "trailing budget")
    expected = dict(trials=2206, control_slots=24, **methods,
                    either_feasible=any(item["feasible"] for item in methods.values()))
    reported = json.loads((ROOT / "reports/score_cutoffs.json").read_text(encoding="utf8"))
    check(reported, expected, "cutoff results")
    print("Verified all 50 budget rows, omissions and E13 comparisons from raw S01.")
