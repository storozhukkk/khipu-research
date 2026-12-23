"""E18. Rebuild eligible groups and rank all training votes in SQLite."""
from collections import defaultdict
from contextlib import closing
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from check_color_order import prepare, compare

ROOT = Path(__file__).resolve().parents[1]
METHODS = ("frequency", "slot", "copy", "transition", "combined")
RATES = METHODS + ("transition_fallback", "combined_fallback")


def recount(db):
    # E05's SQL verifier selects the cohorts independently of its Python filter.
    prepare(db)
    db.executescript("""
        CREATE TEMP TABLE edges AS
        SELECT x.id,x.g,x.width,x.slot,x.code,p.code prev
        FROM cells x JOIN cells p ON p.id=x.id AND p.g=x.g AND p.slot=x.slot-1;
        CREATE INDEX edges_block ON edges(id,width);
        CREATE TEMP TABLE votes AS
        WITH ballot AS (
            SELECT x.id,x.g,x.slot,rule,t.code,count(*) n
            FROM edges x JOIN edges t ON x.id=t.id AND x.width=t.width AND x.g<>t.g
            CROSS JOIN (SELECT 0 rule UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3)
            WHERE (rule IN (0,2) OR t.slot=x.slot)
              AND (rule IN (0,1) OR t.prev=x.prev)
            GROUP BY x.id,x.g,x.slot,rule,t.code
        ), winner AS (
            SELECT *,row_number() OVER (
                PARTITION BY id,g,slot,rule ORDER BY n DESC,code ASC
            ) rank FROM ballot
        ), modes AS (
            SELECT id,g,slot,
                max(CASE WHEN rule=0 THEN code END) freq,
                max(CASE WHEN rule=1 THEN code END) pos,
                max(CASE WHEN rule=2 THEN code END) tr,
                max(CASE WHEN rule=3 THEN code END) joint
            FROM winner WHERE rank=1 GROUP BY id,g,slot
        )
        SELECT id,g,slot,code,freq,pos,prev,coalesce(tr,freq) transition,
               coalesce(joint,pos) combined,tr IS NULL tf,joint IS NULL cf
        FROM edges JOIN modes USING(id,g,slot);
    """)
    data = [(k, g, slot, f, s, p, t, c, bool(tf), bool(cf))
            for k, g, slot, _, f, s, p, t, c, tf, cf in db.execute(
                "SELECT * FROM votes ORDER BY id,g,slot")]
    digest = sha256(json.dumps(data, separators=(",", ":")).encode()).hexdigest()
    if digest != (ROOT / "experiments/E18-forecast.sha256").read_text().strip():
        raise ValueError("E18 SQL predictions disagree with the forecast")
    rows = db.execute("""
        SELECT site,kh,count(*) positions,count(distinct g) groups,
               sum(freq=code) frequency,sum(pos=code) slot,sum(prev=code) copy,
               sum(transition=code) transition,sum(combined=code) combined,
               sum(tf) transition_fallback,sum(cf) combined_fallback,
               sum(combined=code AND pos<>code) combined_only,
               sum(combined<>code AND pos=code) slot_only,
               sum(freq IS NULL OR pos IS NULL OR prev IS NULL OR
                   transition IS NULL OR combined IS NULL) abstentions
        FROM votes JOIN sample USING(id) GROUP BY id""")
    columns = [column[0] for column in rows.description[2:]]
    counts = {(site, kh): dict(zip(columns, nums, strict=True)) for site, kh, *nums in rows}
    coverage = {
        "records": db.execute("SELECT count(*) FROM sample").fetchone()[0],
        "groups": db.execute("SELECT count(*) FROM eligibility").fetchone()[0],
        "excluded": dict(db.execute("""
            SELECT excluded,count(*) FROM eligibility WHERE excluded IS NOT NULL GROUP BY excluded""")),
    }
    return digest, counts, coverage


def rates(counts):
    # Assign weights directly to each record's hits rather than averaging means.
    sizes = defaultdict(int)
    for site, _ in counts:
        sizes[site] += 1
    totals = {key: sum(Fraction(row[key], row["positions"] * sizes[site] * len(sizes))
                      for (site, _), row in counts.items()) for key in RATES}
    best = max(METHODS[:4], key=totals.get)
    return totals | dict(best=best, gain_pp=100 * (totals["combined"] - totals[best]),
                         over_slot_pp=100 * (totals["combined"] - totals["slot"]))


def totals(counts):
    sums = {k: sum(row[k] for row in counts.values()) for k in next(iter(counts.values()))}
    return dict(counts=sums, records=len(counts))


def rebuild(db):
    digest, counts, coverage = recount(db)
    sites, omit = {}, {}
    for site in {s for s, _ in counts}:
        local = {k: r for k, r in counts.items() if k[0] == site}
        sites[site] = rates(local) | totals(local)
        omit[site] = rates({k: r for k, r in counts.items() if k[0] != site})
    reduced = {k: r for k, r in counts.items() if k[1] != "KH0237"}
    cases = [dict(site=s, kh=kh, counts=row, **rates({(s, kh): row})) for (s, kh), row in counts.items()]
    full = rates(counts)
    return totals(counts) | dict(
        forecast_sha256=digest, coverage=coverage, sites=sites, balanced=full, omit=omit,
        passes=all(full["combined"] >= full[b] + Fraction(1, 20) for b in METHODS[:4]),
        without_kh0237=rates(reduced) | totals(reduced),
        counterexample=min(cases, key=lambda r: (r["gain_pp"], r["kh"])))


if __name__ == "__main__":
    source = ROOT / "data/raw/khipu.db"
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as connection:
        expected = json.loads(json.dumps(rebuild(connection), default=float))
    compare(expected, json.loads((ROOT / "reports/previous_color.json").read_bytes()), "E18")
    print("E18 verified all five forecasts per position and all report fields from S01")
