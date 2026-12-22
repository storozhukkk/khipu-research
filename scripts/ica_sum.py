"""E06. Enumerate equal-width equations on the recorded S01 pendants."""
from collections import Counter, defaultdict
from contextlib import closing
import csv
from dataclasses import dataclass
import hashlib
from itertools import combinations, groupby, permutations
import json
from operator import itemgetter
import sqlite3

from build import DB
from inputs import ROOT, require

FORECAST = ROOT / "experiments/E06-forecast.csv"
SHA = "db4733adf358a92996f5fd1598bacaffa1f0cc9df54440617e9a1d1928f40851"
WIDTH = 5


@dataclass(frozen=True)
class Group:
    kh: str
    number: int
    first: int
    values: tuple
    damaged: bool


def read_groups(db):
    # Zero is a placeholder without a matching S01 cluster. Keep the
    # pre-filter cluster number even when an earlier group is ineligible.
    rows = db.execute("""
        SELECT kh, cluster_id, pos, raw_sum, termination, n_knots, zero_knots
        FROM cords WHERE level=1 ORDER BY kh, cluster_id, pos
    """)
    counts = Counter(nonconsecutive=0)
    groups = []
    for kh, cords in groupby(rows, itemgetter(0)):
        clusters = [list(c) for _, c in groupby(cords, itemgetter(1))]
        clusters.sort(key=lambda c: c[0][2])
        for number, cluster in enumerate(clusters, 1):
            counts["buckets"] += 1
            if not cluster[0][1]:
                counts["unknown_cluster"] += 1
                continue
            if len(cluster) != WIDTH:
                counts["other_width"] += 1
                continue
            positions = [r[2] for r in cluster]
            if positions != list(range(positions[0], positions[0] + WIDTH)):
                counts["nonconsecutive"] += 1
                continue
            counts["pendants_without_knots"] += sum(not r[5] for r in cluster)
            counts["pendants_with_zero_knot"] += sum(r[6] > 0 for r in cluster)
            values = tuple(r[3] for r in cluster)
            if None in values:
                counts["missing_sum"] += 1
            elif min(values) <= 0:
                counts["nonpositive"] += 1
            else:
                bc = any(r[4] in ("B", "C") for r in cluster)
                groups.append(Group(kh, number, positions[0], values, bc))
    return groups, counts


def scan(groups, named):
    """Count each target against all unordered pairs belonging to another KH record."""
    targets = [g for g in groups if min(g.values) >= 10]
    donors = defaultdict(list)
    for group in groups:
        donors[group.kh].append(group)

    comparisons = Counter()
    alignments = list(permutations(range(WIDTH)))
    hits = [0] * len(alignments)
    exact, ranked = [], []
    closest = None
    same_total = 0
    for source, pool in donors.items():
        for a, b in combinations(pool, 2):
            sums = tuple(x + y for x, y in zip(a.values, b.values))
            total = sum(sums)
            for t in targets:
                if t.kh == source:
                    continue
                comparisons[t.kh, source] += 1
                key = (t.kh, t.number, source, a.number, b.number)
                delta = abs(sum(t.values) - total)
                if key != named:
                    positions = sum(x == y for x, y in zip(sums, t.values))
                    candidate = (delta, -positions, key)
                    if closest is None or candidate < closest:
                        closest = candidate
                # Total is invariant under all 120 alignments and under sorting.
                if delta:
                    continue
                same_total += 1
                if sums == t.values:
                    exact.append(key)
                if sorted(t.values) == [x + y for x, y in zip(sorted(a.values), sorted(b.values))]:
                    ranked.append(key)
                for i, order in enumerate(alignments):
                    hits[i] += tuple(sums[j] for j in order) == t.values

    if hits[0] != len(exact):
        raise ValueError("Identity alignment failed")
    output = dict(groups=len(groups), records=len(donors), targets=len(targets),
                  target_records=len({t.kh for t in targets}), directed_pairs=len(comparisons),
                  comparisons=sum(comparisons.values()), forward=comparisons[named[0], named[2]],
                  reverse=comparisons[named[2], named[0]], total_hits=same_total,
                  ordered=len(exact), sorted=len(ranked), ordered_keys=exact, sorted_keys=ranked,
                  alignments=len(hits), at_least_observed=sum(n >= hits[0] for n in hits),
                  alignment_histogram=Counter(hits))
    if closest:
        gap, negative, key = closest
        output["closest_other"] = dict(total_gap=gap, exact_positions=-negative, key=key)
    return output


def named_check(db, groups, named):
    target, number, source, left, right = named
    by_id = {(g.kh, g.number): g for g in groups}
    requested = [(target, number, 14), (source, left, 1), (source, right, 6)]
    readings = {}
    for kh, group, start in requested:
        record = by_id.get((kh, group))
        if record is None or record.first != start:
            raise ValueError("Abstain: published group missing or shifted")
        rows = db.execute("""
            SELECT k.name, k.value FROM kfg k JOIN summary s ON k.book=s.book
            WHERE s.kh=? AND k.edition='2024'
        """, (kh,)).fetchall()
        positions = [f"p{i}" for i in range(start, start + WIDTH)]
        observed = [v for p, v in rows if p in positions]
        by_name = dict(rows)
        if len(observed) != WIDTH or any(p not in by_name or by_name[p] is None for p in positions):
            raise ValueError("Abstain: incomplete or ambiguous workbook")
        readings[f"{kh}.{group}"] = dict(start=start, s01=record.values, s02=[by_name[p] for p in positions])
    result = {"groups": readings}
    for edition in ("s01", "s02"):
        target_values, a, b = [r[edition] for r in readings.values()]
        result[edition] = dict(total=sum(target_values), combined_total=sum(a) + sum(b),
                               exact_positions=sum(t == x + y for t, x, y in zip(target_values, a, b)))
    result["same_values"] = sum(x == y for r in readings.values() for x, y in zip(r["s01"], r["s02"]))
    return result


def main():
    require("S01", "S02")
    if hashlib.sha256(FORECAST.read_bytes()).hexdigest() != SHA:
        raise ValueError("Frozen E06 forecast changed")
    with FORECAST.open(newline="", encoding="utf8") as stream:
        row, = csv.DictReader(stream)
    named = row["target"], int(row["group"]), row["source"], int(row["left"]), int(row["right"])
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as db:
        groups, counts = read_groups(db)
        record = named_check(db, groups, named)
    primary = scan(groups, named)
    checks = dict(width=WIDTH, exact_positions=record["s01"]["exact_positions"],
                  combined_total=record["s01"]["combined_total"],
                  unique_ordered_hit=int(primary["ordered_keys"] == [named]),
                  sorted_also_recovers=int(named in primary["sorted_keys"]))
    report = dict(named=record, forecast_matches={k: n == int(row[k]) for k, n in checks.items()},
                  inventory=counts, primary=primary,
                  excluding_bc=scan([g for g in groups if not g.damaged], named),
                  excluding_pair=scan([g for g in groups if g.kh not in {named[0], named[2]}], named))
    path = ROOT / "reports/ica_sum.json"
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n")
    print(f"E06: {primary['ordered']} of {primary['comparisons']} comparisons matched exactly")


if __name__ == "__main__":
    main()
