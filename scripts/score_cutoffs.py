"""E15. Sweep the sealed E11 scores, admitting each tied group together."""
from collections import Counter
from contextlib import closing
import csv
from fractions import Fraction
import hashlib
from itertools import groupby
import json
import sqlite3
from typing import NamedTuple

import abstention as e13
from build import DB
from inputs import ROOT, require
import reading_repair as e11
from score_repair import labels


class Slot(NamedTuple):
    score: tuple
    block: str
    control: bool
    hit: bool
    held_out: bool


def observations(data):
    if hashlib.sha256(data).hexdigest() != e11.DIGEST.read_text().strip():
        raise ValueError("Reproduce the sealed E11 forecast first")
    displays = e13.proposals(data)
    limits = e13.calibrate(displays)
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as db:
        blocks, _ = e11.load(db)
    trials = Counter()
    methods = {method: [] for method in e13.METHODS}
    for block, (targets, _) in blocks.items():
        for trial, answer in enumerate(labels(targets)):
            trials[block] += answer is not None
            choices = displays.pop((block, trial))
            for method, slots in methods.items():
                cutoff = limits[block, method][0]
                for edit, score in choices[method]:
                    slots.append(Slot(score, block, answer is None, edit == answer,
                                      cutoff is None or score > cutoff))
    if displays or len(trials) != 8 or sum(trials.values()) != 2206:
        raise ValueError("E11 frame changed")
    return trials, methods


def sweep(slots, trials):
    """From silence to the original ranking, using an inclusive lower bound."""
    hits = Counter()
    alerts = issued = 0

    def point(floor):
        mean = sum(Fraction(hits[b], n) for b, n in trials.items()) / len(trials)
        return dict(floor=floor, alerts=alerts, hits=sum(hits.values()),
                    unused=3 * sum(trials.values()) - issued, mean=mean)

    yield point(None)
    ranked = sorted(slots, key=lambda s: s.score, reverse=True)
    for score, tied in groupby(ranked, key=lambda s: s.score):
        for slot in tied:
            alerts += slot.control
            issued += not slot.control
            hits[slot.block] += slot.hit
        yield point(score)


def best(points, budget):
    # max keeps the first (strictest) policy when equally good floors exist.
    return max((p for p in points if p["alerts"] <= budget), key=lambda p: p["mean"])


def analyze(slots, trials, baseline):
    points = list(sweep(slots, trials))
    original = points[-1]
    if (original["hits"], original["alerts"]) != (baseline, 24):
        raise ValueError("E11 baseline changed")

    def metrics(row):
        return {**row, "mean": float(row["mean"]),
                "retention": float(row["mean"] / original["mean"])}

    optima = [best(points, cap) for cap in range(25)]
    at_limit = optima[12]
    minimum = next(i for i, p in enumerate(optima) if 10*p["mean"] >= 9*original["mean"])
    blocks = {}
    omissions = {}
    for block, n in trials.items():
        exact = [s.score for s in slots if s.block == block and s.hit]
        kept = sum(at_limit["floor"] is not None and x >= at_limit["floor"] for x in exact)
        blocks[block] = dict(trials=n, original=len(exact), kept=kept, lost=len(exact)-kept)
        rest = {k: v for k, v in trials.items() if k != block}
        subset = list(sweep([s for s in slots if s.block != block], rest))
        omissions[block] = float(best(subset, 10)["mean"] / subset[-1]["mean"])

    held = list(sweep([s for s in slots if s.held_out], trials))[-1]
    held.pop("floor")  # The actual E13 rule has a different cutoff for each fold.
    result = dict(score_levels=len(points)-1, original=metrics(original),
                  at_12=metrics(at_limit), crossing=metrics(next(p for p in points if p["alerts"] > 12)),
                  min_alerts_for_90=minimum, feasible=minimum <= 12, e13=metrics(held),
                  blocks=blocks, omit_retention=omissions)
    return result, [metrics(p) for p in optima]


def main():
    require("S01")
    forecast = (ROOT / "experiments/E15-forecast.csv").read_bytes()
    if hashlib.sha256(forecast).hexdigest() != "c78b44b3044cb5960ff557eb8a817d9aff48b102676aea3c1f719fbe2a14a64f":
        raise ValueError("E15 forecast differs from the plan")
    trials, methods = observations(e11.FORECAST.read_bytes())
    report = dict(trials=sum(trials.values()), control_slots=3*len(trials))
    with (ROOT / "reports/score_cutoffs.csv").open("w", encoding="ascii", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["method", "budget", "alerts", "hits", "unused", "mean", "retention",
                         "first", "second", "ratio"])
        for method, slots in methods.items():
            result, optima = analyze(slots, trials, {"frequency": 354, "paired": 300}[method])
            report[method] = result
            for i, row in enumerate(optima):
                writer.writerow([method, i, row["alerts"], row["hits"], row["unused"],
                                 row["mean"], row["retention"], *(row["floor"] or ("",)*3)])
            print(method, result["at_12"], "minimum alerts for 90%", result["min_alerts_for_90"])
    report["either_feasible"] = any(report[m]["feasible"] for m in methods)
    (ROOT / "reports/score_cutoffs.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    main()
