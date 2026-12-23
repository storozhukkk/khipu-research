"""E19. Reconstruct blocks, votes, answer support and balanced rates in raw S01."""
from collections import Counter
from contextlib import closing
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from check_color_order import compare, prepare

ROOT = Path(__file__).resolve().parents[1]
BASELINES = ("frequency", "slot", "copy", "transition")
RATES = BASELINES + ("combined", "supported", "transition_fallback", "combined_fallback")


def setup(db):
    # Independent E05 SQL selection, then classify using S01 accession and archive metadata.
    prepare(db)
    db.executescript("""
        CREATE TEMP TABLE edges AS
        SELECT id,g,slot,width,code,prev FROM (
            SELECT *,lag(code) OVER (PARTITION BY id,g ORDER BY slot) prev FROM cells
        ) WHERE slot>1;
        CREATE INDEX edges_by_id ON edges(id);
        CREATE TEMP TABLE cohort AS
        SELECT id,site,kh,CASE
            WHEN archive_num=100 THEN 'L'
            WHEN archive_num=200 THEN 'I'
            WHEN archive_num=300 OR kh='KH0456' THEN 'P'
            WHEN museum_num LIKE 'VA42607%' THEN 'VA'
            WHEN site='Incahuasi' AND (museum_num LIKE '9228-13%' OR museum_num='13092'
                                      OR notes LIKE '%20N%') THEN 'U'
            WHEN investigator_num IN ('JC001','JC003') THEN 'J'
            ELSE kh END block
        FROM sample JOIN khipu_main ON khipu_id=id
        WHERE id IN (SELECT id FROM edges);
    """)


def votes(db, design, case):
    db.execute("""
        CREATE TEMP TABLE active AS
        SELECT *, CASE WHEN :design='site' THEN site
                       WHEN :case='joined_L' AND kh='KH0258' THEN site||'L'
                       ELSE site||block END fold
        FROM cohort WHERE :case <> 'without_'||block
            AND NOT (:case='without_kh0237' AND kh='KH0237')
    """, {"design": design, "case": case})
    db.execute("""
        CREATE TEMP TABLE training AS
        SELECT a.fold, e.* FROM edges e JOIN active donor USING(id)
        JOIN (SELECT DISTINCT fold,site FROM active) a ON
            CASE WHEN ?='family' THEN donor.site=a.site AND donor.fold<>a.fold
                 ELSE donor.block NOT IN (SELECT block FROM active WHERE site=a.site) END
    """, (design,))
    db.executescript("""
        CREATE INDEX labels ON training(fold,width,code);
        CREATE TEMP TABLE winners AS
        WITH ballot AS (
            SELECT fold,width,CASE WHEN rule IN (1,3) THEN slot END pos,
                   CASE WHEN rule IN (2,3) THEN prev END before,code
            FROM training CROSS JOIN (
                SELECT 0 rule UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3
            )
        ), ranked AS (
            SELECT fold,width,pos,before,code,row_number() OVER (
                PARTITION BY fold,width,pos,before ORDER BY count(*) DESC,code
            ) ranking
            FROM ballot GROUP BY fold,width,pos,before,code
        )
        SELECT * FROM ranked WHERE ranking=1;
        CREATE INDEX modes ON winners(fold,width,pos,before);
        CREATE TEMP TABLE results AS
        SELECT e.id,e.g,e.slot,e.code,a.site,a.kh,f.code freq,s.code pos,e.prev,
               coalesce(t.code,f.code) tr,coalesce(c.code,s.code) joint,
               f.code IS NOT NULL AND t.code IS NULL tf,
               f.code IS NOT NULL AND c.code IS NULL cf,
               EXISTS(SELECT 1 FROM training d
                      WHERE d.fold=a.fold AND d.width=e.width AND d.code=e.code) possible
        FROM edges e JOIN active a USING(id)
        LEFT JOIN winners f ON f.fold=a.fold AND f.width=e.width AND f.pos IS NULL AND f.before IS NULL
        LEFT JOIN winners s ON s.fold=a.fold AND s.width=e.width AND s.pos=e.slot AND s.before IS NULL
        LEFT JOIN winners t ON t.fold=a.fold AND t.width=e.width AND t.pos IS NULL AND t.before=e.prev
        LEFT JOIN winners c ON c.fold=a.fold AND c.width=e.width AND c.pos=e.slot AND c.before=e.prev;
        DROP TABLE active;
        DROP TABLE training;
        DROP TABLE winners;
    """)
    return [(k, g, slot, f, s, p, t, c, bool(tf), bool(cf))
            for k, g, slot, f, s, p, t, c, tf, cf in db.execute("""
                SELECT id,g,slot,freq,pos,prev,tr,joint,tf,cf FROM results ORDER BY id,g,slot""")]


def records(db, supported_only=False):
    cursor = db.execute("""
        SELECT site,kh,count(*) positions,count(distinct g) groups,
               count(freq) supported,sum(tf) transition_fallback,sum(cf) combined_fallback,
               count(*) FILTER (WHERE code=freq) frequency,count(*) FILTER (WHERE code=pos) slot,
               sum(code=prev) copy,count(*) FILTER (WHERE code=tr) transition,
               count(*) FILTER (WHERE code=joint) combined,sum(possible) possible
        FROM results WHERE freq IS NOT NULL OR NOT ? GROUP BY id
    """, (supported_only,))
    keys = [col[0] for col in cursor.description[2:]]
    return {(s, kh): dict(zip(keys, values, strict=True)) for s, kh, *values in cursor}


def weighted(rows, key):
    sizes = Counter(site for site, _ in rows)
    return sum(Fraction(c[key], c["positions"] * sizes[site] * len(sizes))
               for (site, _), c in rows.items())


def rates(rows):
    result = {key: weighted(rows, key) for key in RATES}
    best = max(BASELINES, key=result.get)
    return result | dict(best=best, gain_pp=100 * (result["combined"] - result[best]))


def totals(rows):
    counts = {key: sum(c[key] for c in rows.values()) for key in next(iter(rows.values()))
              if key != "possible"}
    return dict(records=len(rows), counts=counts)


def full(rows):
    sites, omissions = {}, {}
    for site in {s for s, _ in rows}:
        local = {k: r for k, r in rows.items() if k[0] == site}
        sites[site] = totals(local) | rates(local)
        omissions[site] = rates({k: r for k, r in rows.items() if k[0] != site})["gain_pp"]
    cases = [dict(site=s, kh=kh, counts=totals({k: rows[k]})["counts"], **rates({k: rows[k]}))
             for k in rows for s, kh in [k]]
    scores = rates(rows)
    return totals(rows) | dict(
        balanced=scores, sites=sites, omit_gain_pp=omissions,
        passes=all(scores["combined"] >= scores[b] + Fraction(1, 20) for b in BASELINES),
        counterexample=min(cases, key=lambda r: (r["gain_pp"], r["kh"])),
        post_hoc_label_ceiling=dict(positions=sum(r["possible"] for r in rows.values()),
                                    balanced=weighted(rows, "possible")))


def rebuild(db):
    setup(db)
    report = {"coverage": {
        "records": db.execute("SELECT count(*) FROM sample").fetchone()[0],
        "groups": db.execute("SELECT count(*) FROM eligibility").fetchone()[0],
        "excluded": dict(db.execute("""
            SELECT excluded,count(*) FROM eligibility WHERE excluded IS NOT NULL GROUP BY excluded""")),
    }}
    forecasts = {"family": {}, "site": {}}
    for design in forecasts:
        cases = ["full", "without_L", "without_I", "without_P", "without_U", "without_kh0237"]
        if design == "family":
            cases.append("joined_L")
        for case in cases:
            forecasts[design][case] = votes(db, design, case)
            rows = records(db)
            if case == "full":
                report[design] = full(rows) | {"sensitivity": {}}
                supported = records(db, True)
                report[design]["supported_only"] = totals(supported) | dict(balanced=rates(supported))
            else:
                report[design]["sensitivity"][case] = totals(rows) | dict(balanced=rates(rows))
            db.execute("DROP TABLE results")
    digest = sha256(json.dumps(forecasts, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if digest != (ROOT / "experiments/E19-forecast.sha256").read_text().strip():
        raise ValueError("E19 SQL predictions disagree with the forecast")
    report["forecast_sha256"] = digest
    return json.loads(json.dumps(report, default=float))


if __name__ == "__main__":
    source = ROOT / "data/raw/khipu.db"
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as connection:
        compare(rebuild(connection), json.loads((ROOT / "reports/next_color_transfer.json").read_bytes()),
                "E19")
    print("E19 verified all 13 forecast sets, eligibility, accuracy and coverage against S01")
