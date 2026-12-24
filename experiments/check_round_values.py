"""E22. Verify the frozen comparison from raw OKR rows, independently of the build."""
from contextlib import closing
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from inputs import RAW, ROOT, require


def check(label, submitted, expected):
    if submitted != expected:
        raise ValueError(f"E22 {label} differs from the source recount")


def query(db):
    db.create_function("norm", 1, lambda s: "".join(
        x for x in (s or "").upper() if x.isascii() and x.isalnum()))
    db.executescript("""
        CREATE TEMP TABLE all_cords AS
        WITH objects AS (
            SELECT okr_num kh, khipu_id, norm(museum_num) code,
                   count(*) OVER (PARTITION BY norm(museum_num)) copies
            FROM khipu_main WHERE okr_num!='KH0473'
        ), groupsizes AS (
            SELECT khipu_id, cluster_id, count(*) n
            FROM cord WHERE cord_level=1 AND cluster_id>0
            GROUP BY khipu_id,cluster_id
            HAVING min(cluster_ordinal)=1 AND max(cluster_ordinal)=count(*)
               AND count(distinct cluster_ordinal)=count(*)
        ), knotsums AS (
            SELECT cord_id, sum(knot_value_type) v, min(knot_value_type) low
            FROM knot GROUP BY cord_id
        )
        SELECT kh, c.cord_id, coalesce(nullif(c.termination,''),'unknown') term, v, low,
               CASE WHEN c.cord_classification IN ('T','TPA') THEN 'top'
                    WHEN n IS NULL THEN 'invalid'
                    WHEN n<3 THEN 'short'
                    WHEN c.cluster_ordinal IN (1,n) THEN 'edge'
                    ELSE 'interior' END role
        FROM objects JOIN cord c USING(khipu_id)
        LEFT JOIN groupsizes USING(khipu_id,cluster_id) LEFT JOIN knotsums USING(cord_id)
        WHERE copies=1 AND code GLOB '*[0-9]*' AND c.cord_level=1;

        CREATE TEMP VIEW sample AS
        SELECT kh, cord_id, v, role, role NOT IN ('top','edge') keep
        FROM all_cords WHERE term='K' AND v BETWEEN 23 AND 992 AND low>0;
    """)


def verify(db, report):
    query(db)
    ledger = {}
    for term, reason, n in db.execute("""
        SELECT term, CASE WHEN v IS NULL THEN 'no_knot' WHEN v=0 THEN 'zero_sum'
            WHEN v BETWEEN 23 AND 992 THEN iif(low=0,'mixed_in_range','in_range')
            ELSE iif(low=0,'mixed_outside','outside') END, count(*)
        FROM all_cords GROUP BY 1,2"""):
        ledger.setdefault(term, {})[reason] = n
    check("inventory", report["terminations"], ledger)
    check("roles", report["eligible_roles"],
          dict(db.execute("SELECT role,count(*) FROM sample GROUP BY role")))
    for label in ("distinct", "repeats"):
        # A value survives whenever any of its occurrences survives.
        rows = db.execute("""
            WITH vals AS (
                SELECT kh,v,max(keep) retain
                FROM sample GROUP BY kh,v,CASE WHEN ? THEN cord_id END
            )
            SELECT kh,v%10,count(*),sum(retain) FROM vals GROUP BY kh,v%10
        """, (label == "repeats",))
        prior, post = {}, {}
        for kh, digit, all_n, kept in rows:
            prior.setdefault(kh, [0] * 10)[digit] = all_n
            if kept:
                post.setdefault(kh, [0] * 10)[digit] = kept
        arms = dict(full=prior, common={k: prior[k] for k in post}, after=post,
                    lost={k: prior[k] for k in prior.keys() - post.keys()})
        observed, means = report[label], {}
        for key, rows in arms.items():
            counts = [sum(col) for col in zip(*rows.values())]
            shares = [sum(Fraction(row[d], sum(row)) for row in rows.values()) / len(rows)
                      for d in range(10)]
            means[key] = 100 * (shares[0] - (shares[2] + shares[8]) / 2)
            check(f"{label}/{key}", observed[key], dict(
                accessions=len(rows), readings=sum(counts), counts=counts,
                shares=[round(float(p), 8) for p in shares], excess_pp=round(float(means[key]), 8)))
        reduction = means["common"] - means["after"]
        check(label + " reduction", observed["reduction_pp"], round(float(reduction), 8))
        check(label + " selection", observed["selection_pp"],
              round(float(means["full"] - means["common"]), 8))
        if label == "distinct":
            check("E07", [len(prior), observed["full"]["readings"], len(post)], [321, 3978, 305])
            check("decision", report["met"], reduction >= 2)


if __name__ == "__main__":
    require("S01")
    data = json.loads((ROOT / "reports/round_values.json").read_text(encoding="utf8"))
    forecast = (ROOT / "experiments/E22-forecast.csv").read_bytes()
    check("seal", data["forecast_sha256"], hashlib.sha256(forecast).hexdigest())
    with closing(sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as db:
        verify(db, data)
    print("E22 raw SQL confirms roles, exclusions and eight profiles, including repeat weights.")
