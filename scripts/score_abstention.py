"""Score the locked E13 decisions against E11's injected readings."""
from contextlib import closing
import csv
from fractions import Fraction
import io
import json
import sqlite3

from abstention import METHODS
from build import DB
from inputs import ROOT
from reading_repair import load
from score_repair import labels

POLICIES = ("original", "filtered", "grouped", "matched", "silent")


def count(blocks, data):
    rows = csv.DictReader(io.StringIO(data.decode("ascii")))
    result = {}
    for name, (targets, _) in blocks.items():
        stats = {m: {k: dict(exact=0, issued=0, alerts=0, covered=0) for k in POLICIES}
                 for m in METHODS}
        trials = 0
        for trial, label in enumerate(labels(targets)):
            trials += int(label is not None)
            for method in METHODS:
                for slot in range(1, 4):
                    row = next(rows)
                    if (row["block"], int(row["trial"]), row["method"], int(row["slot"])) != (
                            name, trial, method, slot):
                        raise ValueError("Unexpected E13 forecast order")
                    if not row["kh"]:
                        continue
                    edit = tuple(int(row[k]) for k in ("kh", "pos", "displayed", "proposal"))
                    for policy, counter in stats[method].items():
                        if policy == "original" or row.get(policy) == "1":
                            if label is None:
                                counter["alerts"] += 1
                            else:
                                counter["issued"] += 1
                                counter["covered"] += slot == 1
                                counter["exact"] += edit == label
        result[name] = {"trials": trials, **stats}
    if next(rows, None) is not None:
        raise ValueError("Unexpected trailing E13 forecasts")
    return result


def summary(rows, method, policy):
    selected = [b[method][policy] for b in rows.values()]
    exact = sum(s["exact"] for s in selected)
    issued = sum(s["issued"] for s in selected)
    alerts = sum(s["alerts"] for s in selected)
    trials = sum(b["trials"] for b in rows.values())
    original = sum(b[method]["original"]["exact"] for b in rows.values())

    def rates(choice):
        return {name: Fraction(b[method][choice]["exact"], b["trials"]) for name, b in rows.items()}

    base, kept = rates("original"), rates(policy)
    retention = sum(kept.values()) / sum(base.values())
    result = dict(exact=exact, lost=original-exact, issued=issued, abstentions=3*trials-issued,
                  alerts=alerts, blocks_alerted=sum(s["alerts"] > 0 for s in selected),
                  covered=sum(s["covered"] for s in selected), slot_coverage=issued/(3*trials),
                  precision=exact/issued if issued else None,
                  mean=float(sum(kept.values()) / len(rows)), retention=float(retention))
    if policy == "filtered":
        result["passed"] = alerts <= 12 and retention >= Fraction(9, 10)
        result["omit_retention"] = {
            k: float((sum(kept.values()) - kept[k]) / (sum(base.values()) - base[k]))
            for k in rows
        }
    return result


def evaluate(data, limits, digest):
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as db:
        blocks, _ = load(db)
    rows = count(blocks, data)
    results = {m: {p: summary(rows, m, p) for p in POLICIES} for m in METHODS}
    trials = sum(b["trials"] for b in rows.values())
    if (len(rows), trials, *(results[m]["original"]["exact"] for m in METHODS)) != (8, 2206, 354, 300):
        raise ValueError("E11 frame or baseline changed")
    report = dict(forecast_sha256=digest, trials=trials, sham_slots=3*len(rows), blocks=rows,
                  cutoffs={k: {m: limits[k, m] for m in METHODS} for k in rows},
                  methods=results, passed=all(results[m]["filtered"]["passed"] for m in METHODS))
    path = ROOT / "reports/abstention.json"
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8", newline="\n")
    for method in METHODS:
        print(method, "E13", results[method]["filtered"])
