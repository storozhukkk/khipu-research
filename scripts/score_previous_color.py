"""E18. Match frozen predictions and balance exact rates across records and sites."""
from collections import Counter, defaultdict
from fractions import Fraction
import json
from statistics import mean

from inputs import ROOT
from previous_color import METHODS

FALLBACKS = ("transition_fallback", "combined_fallback")
RATES = METHODS + FALLBACKS


def comparison(units):
    rates = {key: mean(unit[key] for unit in units) for key in RATES}
    best = max(METHODS[:-1], key=rates.get)
    gain = 100 * (rates["combined"] - rates[best])
    return rates | dict(best=best, gain_pp=gain, over_slot_pp=100 * (rates["combined"] - rates["slot"]))


def record_counts(records, sample, rows):
    answers = {(k, g): codes for (k, _), groups in sample.items() for g, codes in groups.items()}
    totals = defaultdict(Counter)
    for k, g, slot, *votes in rows:
        target = answers[k, g][slot - 1]
        count = totals[k]
        count["positions"] += 1
        count["groups"] += slot == 2
        for method, value in zip(METHODS, votes[:-2], strict=True):
            count[method] += value == target
            count["abstentions"] += value is None
        count["transition_fallback"] += votes[-2]
        count["combined_fallback"] += votes[-1]
        count["combined_only"] += votes[4] == target and votes[1] != target
        count["slot_only"] += votes[1] == target and votes[4] != target
    return [dict(site=records[k][0], kh=records[k][1], counts=count,
                 rates={key: Fraction(count[key], count["positions"]) for key in RATES})
            for k, count in totals.items()]


def summarize(records):
    sites = {}
    for site in sorted({r["site"] for r in records}):
        part = [r for r in records if r["site"] == site]
        sites[site] = comparison([r["rates"] for r in part]) | dict(
            records=len(part), counts=pooled(part))
    return sites, comparison(list(sites.values()))


def pooled(records):
    return {key: sum(r["counts"][key] for r in records) for key in records[0]["counts"]}


def score(records, sample, coverage, rows, digest):
    all_records = record_counts(records, sample, rows)
    sites, balanced = summarize(all_records)
    reduced = [r for r in all_records if r["kh"] != "KH0237"]
    _, sensitivity = summarize(reduced)
    worst = min(all_records, key=lambda r: (comparison([r["rates"]])["gain_pp"], r["kh"]))
    report = {
        "forecast_sha256": digest, "coverage": coverage, "records": len(all_records),
        "counts": pooled(all_records), "sites": sites, "balanced": balanced,
        "passes": balanced["gain_pp"] >= 5,
        "omit": {s: comparison([v for t, v in sites.items() if t != s]) for s in sites},
        "without_kh0237": sensitivity | dict(records=len(reduced), counts=pooled(reduced)),
        "counterexample": dict(kh=worst["kh"], site=worst["site"], counts=worst["counts"],
                               **comparison([worst["rates"]])),
    }
    (ROOT / "reports/previous_color.json").write_text(
        json.dumps(report, indent=2, sort_keys=True, default=lambda x: round(float(x), 8)) + "\n",
        encoding="utf8", newline="\n")
