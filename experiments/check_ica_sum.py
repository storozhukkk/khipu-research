"""Recount E06 from S01 knot rows and S02 XML cells without the analysis database."""
from collections import Counter
from contextlib import closing
import io
from itertools import permutations
import json
import sqlite3
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from inputs import ROOT, RAW, require

KEY = ["KH0159", 4, "KH0165", 1, 2]


def build_groups(db):
    # Number all buckets first. Check membership in the original cluster table.
    db.executescript("""
        CREATE TEMP TABLE pendant AS
        SELECT m.okr_num kh, c.cluster_id cid, c.cord_ordinal p,
               g.cluster_id linked, c.termination IN ('B','C') bc,
               sum(k.knot_value_type) v, max(k.knot_value_type=0) has_zero
        FROM cord c JOIN khipu_main m USING(khipu_id)
        LEFT JOIN knot k USING(cord_id)
        LEFT JOIN cord_cluster g ON (c.khipu_id,c.cluster_id)=(g.khipu_id,g.cluster_id)
        WHERE c.cord_level=1 GROUP BY c.cord_id;
        CREATE TEMP TABLE bucket AS
        SELECT kh, cid, row_number() OVER (PARTITION BY kh ORDER BY min(p),cid) n,
               min(p) first, max(p)-min(p) span, count(DISTINCT p) positions, count(*) width,
               count(linked) known, count(v) present, sum(has_zero) zeros, min(v) low,
               max(bc) damaged, sum(v) total
        FROM pendant GROUP BY kh,cid;
        CREATE TEMP TABLE eligible AS
        SELECT * FROM bucket WHERE width=5 AND positions=5 AND known=5
            AND span=4 AND present=5 AND low>0;
    """)
    inventory = db.execute("""
        SELECT count(*), sum(known=0), sum(known>0 AND width<>5),
               sum(known>0 AND width=5 AND (positions<>5 OR span<>4))
        FROM bucket
    """).fetchone()
    missing = db.execute("""
        SELECT sum(5-present), sum(zeros), sum(present<5), sum(present=5 AND low<=0)
        FROM bucket WHERE width=5 AND known=5 AND positions=5 AND span=4
    """).fetchone()
    return dict(zip(("buckets", "unknown_cluster", "other_width", "nonconsecutive",
                     "pendants_without_knots", "pendants_with_zero_knot", "missing_sum", "nonpositive"),
                    inventory + missing, strict=True))


def recount(db, condition):
    db.execute("DROP TABLE IF EXISTS temp.pool")
    db.execute("CREATE TEMP TABLE pool AS SELECT * FROM eligible WHERE " + condition)
    groups = {}
    for kh, n, p, v in db.execute("""
        SELECT kh,n,p,v FROM pool JOIN pendant USING(kh,cid) ORDER BY kh,n,p
    """):
        groups.setdefault((kh, n), []).append(v)
    triples = db.execute("""
        SELECT t.kh,t.n,l.kh,l.n,r.n,t.total-l.total-r.total AS gap
        FROM pool t JOIN pool l ON t.kh<>l.kh JOIN pool r ON r.kh=l.kh AND r.n>l.n
        WHERE t.low>=10
        ORDER BY abs(t.total-l.total-r.total), t.kh,t.n,l.kh,l.n,r.n
    """)
    pairs = Counter()
    ordered, ranked = [], []
    alignment = Counter()
    totals = 0
    best = None
    for target, i, source, j, k, gap in triples:
        pairs[target, source] += 1
        if gap:  # All three filters require equal totals.
            continue
        totals += 1
        t, a, b = groups[target, i], groups[source, j], groups[source, k]
        key = [target, i, source, j, k]
        residuals = [z - x for z, x in zip(t, a)]
        matched = sum(d == y for d, y in zip(residuals, b))
        if key != KEY and (best is None or matched > best["exact_positions"]):
            best = dict(total_gap=0, exact_positions=matched, key=key)
        if matched == 5:
            ordered.append(key)
        if [z - x for z, x in zip(sorted(t), sorted(a))] == sorted(b):
            ranked.append(key)
        # Permute the target instead. The inverse map covers the same 120 alignments.
        for permutation in permutations(range(5)):
            if all(t[p] - a[q] == b[q] for q, p in enumerate(permutation)):
                alignment[permutation] += 1
    histogram = Counter(str(n) for n in alignment.values())
    if len(alignment) < 120:
        histogram["0"] = 120 - len(alignment)
    targets = [kh for (kh, _), values in groups.items() if all(v >= 10 for v in values)]
    return dict(groups=len(groups), records=len({kh for kh, _ in groups}),
                targets=len(targets), target_records=len(set(targets)), directed_pairs=len(pairs),
                comparisons=sum(pairs.values()), forward=pairs["KH0159", "KH0165"],
                reverse=pairs["KH0165", "KH0159"], total_hits=totals, ordered=len(ordered),
                sorted=len(ranked), ordered_keys=sorted(ordered), sorted_keys=sorted(ranked),
                alignments=120, alignment_histogram=histogram,
                at_least_observed=sum(n for h, n in histogram.items() if int(h) >= len(ordered)),
                closest_other=best)


def workbook_values(archive, alias):
    entry, = [name for name in archive.namelist() if name.endswith(f"/data/KFG_DB_Excel/{alias}.xlsx")]
    with zipfile.ZipFile(io.BytesIO(archive.read(entry))) as book:
        strings = []
        if "xl/sharedStrings.xml" in book.namelist():
            strings = ["".join(s.itertext()) for s in ET.fromstring(book.read("xl/sharedStrings.xml"))]

        def value(cell):
            text = cell.findtext("{*}v") or cell.findtext("{*}is/{*}t")
            return strings[int(text)] if cell.get("t") == "s" else text

        values = {}
        for row in ET.fromstring(book.read("xl/worksheets/sheet5.xml")).findall(".//{*}row"):
            cells = {c.get("r").rstrip("0123456789"): c for c in row.findall("{*}c")}
            name = value(cells["A"])
            if name.startswith("p") and name[1:].isdigit():
                pos = int(name[1:])
                if pos in values:
                    raise ValueError(f"Ambiguous position {alias} p{pos}")
                values[pos] = int(value(cells["I"]))
        return values


def verify(report):
    require("S01", "S02")
    with closing(sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as db:
        if build_groups(db) != report["inventory"]:
            raise ValueError("S01 exclusions differ")
        for label, where in (("primary", "1"), ("excluding_bc", "damaged=0"),
                             ("excluding_pair", "kh NOT IN ('KH0159','KH0165')")):
            expected = recount(db, where)
            if expected != report[label]:
                raise ValueError(f"Raw equation search disagrees with {label}")
        rows = []
        with zipfile.ZipFile(RAW / "kfg-2024.zip") as archive:
            for kh, alias, number, start in (("KH0159", "UR1143", 4, 14), ("KH0165", "UR1149", 1, 1),
                                             ("KH0165", "UR1149", 2, 6)):
                values = workbook_values(archive, alias)
                kfg = [values[p] for p in range(start, start + 5)]
                okr = [v for v, in db.execute("""
                    SELECT v FROM pendant JOIN eligible USING(kh,cid) WHERE kh=? AND n=? ORDER BY p
                """, (kh, number))]
                if report["named"]["groups"][f"{kh}.{number}"] != dict(start=start, s01=okr, s02=kfg):
                    raise ValueError(f"Transcription mismatch for {kh} group {number}")
                rows.append((okr, kfg))
        for edition, (t, a, b) in zip(("s01", "s02"), zip(*rows)):
            observed = dict(total=sum(t), combined_total=sum(a+b),
                            exact_positions=sum(z - x == y for z, x, y in zip(t, a, b)))
            if report["named"][edition] != observed:
                raise ValueError(f"Recheck Bonilla's five published sums in {edition}")
        if report["named"]["same_values"] != sum(x == y for u, v in rows for x, y in zip(u, v)):
            raise ValueError("Cross-edition agreement differs")
        scores = report["named"]["s01"]
        expected = dict(width=len(rows[0][0]) == 5, combined_total=scores["combined_total"] == 78417,
                        exact_positions=scores["exact_positions"] == 5,
                        unique_ordered_hit=report["primary"]["ordered_keys"] == [KEY],
                        sorted_also_recovers=KEY in report["primary"]["sorted_keys"])
        if report["forecast_matches"] != expected:
            raise ValueError("Recheck comparison against the frozen forecast")


if __name__ == "__main__":
    verify(json.loads((ROOT / "reports/ica_sum.json").read_text(encoding="utf8")))
    print("E06 group searches and 15 paired workbook readings verified.")
