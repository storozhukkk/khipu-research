"""Score the frozen E11 proposals against the synthetic changes."""
import csv
from fractions import Fraction
import io
import json

from inputs import ROOT
from reading_repair import METHODS


def labels(targets):
    yield None  # untouched
    for kh, seq in sorted(targets.items()):
        for pos, value in enumerate(seq, 1):
            if value:
                if value > 1:
                    yield kh, pos, value - 1, value
                yield kh, pos, value + 1, value


def counts():
    return {
        "trials": 0,
        "methods": {
            m: dict(exact=0, located=0, issued=0, abstentions=0, sham_alerts=0)
            for m in METHODS
        },
    }


def tally(row, label, proposals):
    if label:
        row["trials"] += 1
    for m, proposed in proposals.items():
        scores = row["methods"][m]
        if label:
            scores["exact"] += label in proposed
            scores["located"] += any(p[:2] == label[:2] for p in proposed)
            scores["issued"] += len(proposed)
            scores["abstentions"] += 3 - len(proposed)
        else:
            scores["sham_alerts"] += len(proposed)


def contrast(blocks, omitted=()):
    rows = [v for name, v in blocks.items() if name not in omitted]
    rates = {m: sum(Fraction(b["methods"][m]["exact"], b["trials"])
                    for b in rows) / len(rows) for m in METHODS}
    best = max(("frequency", "arithmetic", "local"), key=rates.get)
    gain = rates["paired"] - rates[best]
    return best, gain, rates


def summarize(blocks, data):
    rows = csv.DictReader(io.StringIO(data.decode()))
    totals = counts()
    families = {name: counts() for name in blocks}
    joint = {m: dict(both=0, paired_only=0, other_only=0, neither=0) for m in METHODS if m != "paired"}
    for name, (targets, _) in blocks.items():
        for trial, label in enumerate(labels(targets)):
            proposals = {m: [] for m in METHODS}
            for m in METHODS:
                for slot in range(1, 4):
                    row = next(rows)
                    if (row["block"], int(row["trial"]), row["method"], int(row["slot"])) != (
                            name, trial, m, slot):
                        raise ValueError("Unexpected order in forecast")
                    if row["kh"]:
                        proposals[m].append(tuple(int(row[k]) for k in ("kh", "pos", "displayed", "proposal")))
            tally(families[name], label, proposals)
            tally(totals, label, proposals)
            if label:
                for m in joint:
                    index = 2 * (label in proposals["paired"]) + (label in proposals[m])
                    joint[m][("neither", "other_only", "paired_only", "both")[index]] += 1
    if next(rows, None) is not None:
        raise ValueError("Extra trials in forecast")

    best, gain, rates = contrast(families)
    omissions = {name: contrast(families, (name,))[1] for name in families}
    region = contrast(families, ("Huacho", "Pachacamac"))[1]
    passed = (gain >= Fraction(1, 20) and min(omissions.values()) > 0
              and rates["paired"] > rates["reversed"])
    return {
        "blocks": families,
        "shams": len(families),
        "pooled": totals,
        "joint": joint,
        "best_target_only": best,
        "mean": {m: float(v) for m, v in rates.items()},
        "gain": float(gain),
        "omit_gain": {k: float(v) for k, v in omissions.items()},
        "omit_huacho_pachacamac_gain": float(region),
        "passed": passed,
    }


def evaluate(blocks, inventory, data, digest):
    report = summarize(blocks, data)
    report.update(inventory=inventory, forecast_sha256=digest)
    path = ROOT / "reports/reading_repair.json"
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8", newline="\n")
    print(report["pooled"]["trials"], "trials, gain", report["gain"], "passed", report["passed"])
