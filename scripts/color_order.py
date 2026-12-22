"""E05. Exact neighboring-color expectations conditional on group or position."""
from collections import Counter, defaultdict
from contextlib import closing
import csv
from fractions import Fraction
from hashlib import sha256
from itertools import pairwise
import json
import re
import sqlite3
from statistics import mean

from inputs import RAW, ROOT, require

FORECAST = ROOT / "experiments/E05-forecast.csv"
REPORT = ROOT / "reports/color_order.json"
RATES = ("observed", "group", "position")
GAINS = ("over_group_pp", "over_position_pp")


def predictions():
    digest = sha256(FORECAST.read_bytes()).hexdigest()
    if digest not in FORECAST.with_name("E05-plan.md").read_text(encoding="utf8"):
        raise ValueError("Forecast differs from the plan")
    with FORECAST.open(encoding="ascii", newline="") as f:
        return {r["provenance"]: (int(r["min_group_gain_pp"]), int(r["min_position_gain_pp"]))
                for r in csv.DictReader(f)}


def published(db, records):
    # Match Clay S6 for this check only, including its cord-ID-only lookup.
    counts = {site: Counter() for site, *_ in records.values()}
    last = {}
    contributing = set()
    for kh, code in db.execute("""
            SELECT c.khipu_id, a.code FROM cord c JOIN (
                SELECT cord_id, min(color_cd_1) code FROM ascher_cord_color
                WHERE pcord_flag=0 AND color_cd_1 != '' GROUP BY cord_id
            ) a USING(cord_id)
            ORDER BY c.khipu_id, c.cord_ordinal, c.cord_id"""):
        if kh in records:
            site = records[kh][0]
            if kh in last:
                if kh not in contributing:
                    counts[site]["records"] += 1
                    contributing.add(kh)
                counts[site]["pairs"] += 1
                counts[site]["same"] += int(last[kh] == code)
            last[kh] = code
    return {"sites": counts, **sum(counts.values(), Counter()),
            "no_transition": sorted(records[k][2] for k in records.keys() - contributing)}


def exclusion(cluster, rows):
    if cluster is None or len(rows) < 3:
        return "short_or_no_cluster"
    if [r[0] for r in rows] != list(range(1, len(rows) + 1)):
        return "irregular_slots"
    if any(r[1] in ("B", "C") for r in rows):
        return "broken_or_cut"
    if any(r[2] != 1 for r in rows):
        return "missing_or_multiple"
    if any(not r[3] or "?" in r[3] or "PK" in re.findall("[A-Za-z0-9]+", r[3]) for r in rows):
        return "blank_or_unknown"
    return None


def eligible(db, records):
    groups = defaultdict(list)
    for kh, cluster, slot, end, n, full, first in db.execute("""
            SELECT c.khipu_id, c.cluster_id, c.cluster_ordinal, c.termination,
                   a.n, a.full_code, a.first_code FROM cord c LEFT JOIN (
                SELECT khipu_id, cord_id, count(*) n, max(full_color) full_code,
                       max(color_cd_1) first_code FROM ascher_cord_color
                WHERE pcord_flag=0 GROUP BY khipu_id, cord_id
            ) a USING(khipu_id, cord_id)
            WHERE c.cord_level=1 ORDER BY c.cluster_ordinal"""):
        if kh in records:
            groups[kh, cluster].append((slot, end, n, (full or "").strip(), (first or "").strip()))
    strata = defaultdict(list)
    excluded = Counter()
    for (kh, cluster), rows in groups.items():
        reason = exclusion(cluster, rows)
        if reason:
            excluded[reason] += 1
        else:
            strata[kh, len(rows)].append([(r[3], r[4]) for r in rows])
    sample = defaultdict(list)
    for (kh, _), matrix in strata.items():
        if len(matrix) == 1:
            excluded["size_seen_once"] += 1
        else:
            sample[kh].append(matrix)
    return sample, {"records": len(records), "groups": len(groups), "excluded_groups": excluded}


def counts(matrix):
    """Return pair counts, hits and two exact expected hit counts for one size."""
    m, n = len(matrix), len(matrix[0])
    hits = sum(x == y for row in matrix for x, y in pairwise(row))
    # Each ordered pair of distinct slots has probability 1/n of occurring
    # consecutively in a random ordering of a group of length n.
    group = sum(k * (k - 1) for row in matrix for k in Counter(row).values())
    columns = [Counter(col) for col in zip(*matrix)]
    position = sum(a[k] * b[k] for a, b in pairwise(columns) for k in a)
    return m * (n - 1), hits, Fraction(group, n), Fraction(position, m)


def score(blocks, component):
    totals = [counts([[cell[component] for cell in row] for row in block]) for block in blocks]
    n, hits, group, position = map(sum, zip(*totals))
    return {"pairs": n, "same": hits, "groups": sum(map(len, blocks)),
            "observed": Fraction(hits, n), "group": group / n, "position": position / n}


def rates(rows):
    result = {k: mean(row[k] for row in rows) for k in RATES}
    return result | {k: (result["observed"] - result[b]) * 100
                     for k, b in zip(GAINS, RATES[1:])}


def summarize(by_site, targets):
    sites = {}
    for site, margins in targets.items():
        rows = by_site[site]
        if not rows:
            raise ValueError(f"No eligible records for {site}")
        result = rates(rows)
        passed = all(result[k] >= limit for k, limit in zip(GAINS, margins))
        sites[site] = result | {k: sum(r[k] for r in rows) for k in ("groups", "pairs", "same")} | {
            "records": len(rows), "passes": passed if len(rows) >= 3 else None}
    return {"sites": sites, "balanced": rates(list(sites.values())),
            **{k: sum(s[k] for s in sites.values()) for k in ("records", "groups", "pairs", "same")}}


def calculate(db):
    targets = predictions()
    records = {k: (site, recorder[:2], kh) for k, site, recorder, kh in db.execute("""
        SELECT khipu_id, provenance, investigator_num, okr_num FROM khipu_main""") if site in targets}
    sample, coverage = eligible(db, records)
    full, first, ur = defaultdict(list), defaultdict(list), defaultdict(list)
    examples = []
    matched = defaultdict(list)
    as_aliases = {k for k, in db.execute("SELECT khipu_id FROM khipu_main WHERE orig_inv_num LIKE 'AS%'")}
    missing, overlaps = Counter(), Counter()
    for k, blocks in sample.items():
        site, prefix, kh = records[k]
        row = score(blocks, 0)
        full[site].append(row)
        absent = sum(not f for b in blocks for group in b for _, f in group)
        if absent:
            missing[kh] = absent
        else:
            matched[site].append(row)
            first[site].append(score(blocks, 1))
        if prefix == "UR":
            ur[site].append(row)
            if k in as_aliases:
                overlaps[site] += 1
        examples.append(row | rates([row]) | {"kh": kh, "site": site})
    coverage.update(missing_first_codes=missing, ur_with_as_alias=overlaps)
    main = summarize(full, targets)
    sites = main["sites"]
    return {
        "published": published(db, records), "coverage": coverage, "full": main,
        "passes": sum(s["passes"] is True for s in sites.values()),
        "abstentions": sum(s["passes"] is None for s in sites.values()),
        "ur": summarize(ur, targets), "first": summarize(first, targets),
        "matched_full": summarize(matched, targets),
        "omit": {s: rates([v for t, v in sites.items() if t != s]) for s in sites},
        "counterexample": min(examples, key=lambda x: (min(x[k] for k in GAINS), x["kh"])),
    }


def main():
    require("S01")
    with closing(sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as db:
        report = calculate(db)
    REPORT.write_text(json.dumps(report, default=lambda x: round(float(x), 8),
                                 sort_keys=True, indent=2) + "\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    main()
