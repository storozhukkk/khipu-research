"""E19. Score sealed predictions on all positions, including unsupported lengths."""
from collections import Counter, defaultdict
from fractions import Fraction
import json
from statistics import mean

from inputs import ROOT
from next_color_transfer import assignment
from previous_color import METHODS

RATES = METHODS + ("supported", "transition_fallback", "combined_fallback")


def tally(records, answers, rows):
    totals = defaultdict(Counter)
    for k, g, slot, freq, pos, prev, tr, joint, tf, cf in rows:
        actual = answers[k, g][slot - 1]
        counts = totals[records[k]]
        counts["positions"] += 1
        counts["groups"] += slot == 2
        counts["supported"] += freq is not None
        counts["transition_fallback"] += tf
        counts["combined_fallback"] += cf
        for name, vote in zip(METHODS, (freq, pos, prev, tr, joint), strict=True):
            counts[name] += vote == actual
    return totals


def rates(units):
    result = {k: mean(unit[k] for unit in units) for k in RATES}
    best = max(METHODS[:-1], key=result.get)
    return result | dict(best=best, gain_pp=100 * (result["combined"] - result[best]))


def pooled(totals, site=None):
    counts = Counter()
    for (name, _), row in totals.items():
        if site is None or name == site:
            counts.update(row)
    return counts


def summary(totals, detail=False):
    per_site, per_record = defaultdict(list), {}
    for (site, kh), row in totals.items():
        averages = {key: Fraction(row[key], row["positions"]) for key in RATES}
        per_site[site].append(averages)
        per_record[site, kh] = rates([averages])
    by_site = {s: rates(rows) for s, rows in per_site.items()}
    overall = dict(records=len(totals), counts=pooled(totals), balanced=rates(list(by_site.values())))
    if detail:
        site, kh = min(per_record, key=lambda k: (per_record[k]["gain_pp"], k[1]))
        overall["counterexample"] = dict(site=site, kh=kh, counts=totals[site, kh],
                                         **per_record[site, kh])
        overall["sites"] = {
            s: dict(records=len(per_site[s]), counts=pooled(totals, s), **metrics)
            for s, metrics in by_site.items()}
        overall["omit_gain_pp"] = {
            s: rates([row for other, row in by_site.items() if other != s])["gain_pp"]
            for s in by_site}
    return overall


def evaluate(records, answers, scenarios):
    full = scenarios["full"]
    result = summary(tally(records, answers, full), detail=True)
    result["passes"] = result["balanced"]["gain_pp"] >= 5
    supported = [row for row in full if row[3] is not None]
    result["supported_only"] = summary(tally(records, answers, supported))
    result["sensitivity"] = {case: summary(tally(records, answers, rows))
                             for case, rows in scenarios.items() if case != "full"}
    return result


def label_ceiling(records, sample, design):
    """Post hoc diagnostic only. Could a training target ever supply this answer?"""
    active = assignment(records, sample, "full")
    possible, sizes = Counter(), Counter()
    for (k, width), groups in sample.items():
        site, block = active[k]
        if design == "family":
            donors = [i for i, (s, b) in active.items() if s == site and b != block]
        else:
            excluded = {b for s, b in active.values() if s == site}
            donors = [i for i, (_, b) in active.items() if b not in excluded]
        labels = {code for i in donors for row in sample.get((i, width), {}).values()
                  for code in row[1:]}
        for row in groups.values():
            sizes[k] += width - 1
            possible[k] += sum(code in labels for code in row[1:])
    sites = defaultdict(list)
    for k, size in sizes.items():
        sites[records[k][0]].append(Fraction(possible[k], size))
    return dict(positions=possible.total(), balanced=mean(mean(values) for values in sites.values()))


def score(records, sample, coverage, results, digest):
    answers = {(k, g): codes for (k, _), groups in sample.items() for g, codes in groups.items()}
    report = dict(coverage=coverage, forecast_sha256=digest)
    for design, scenarios in results.items():
        report[design] = evaluate(records, answers, scenarios)
        report[design]["post_hoc_label_ceiling"] = label_ceiling(records, sample, design)
    (ROOT / "reports/next_color_transfer.json").write_text(
        json.dumps(report, indent=2, sort_keys=True, default=lambda x: round(float(x), 8)) + "\n",
        encoding="utf8", newline="\n")
