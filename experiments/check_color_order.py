"""E05. Recount observed and possible ordered matches directly from S01 in SQL."""
from collections import defaultdict
from contextlib import closing
import json
from math import isclose
from pathlib import Path
import re
import sqlite3

ROOT = Path(__file__).resolve().parents[1]


def prepare(db):
    db.create_function("unknown", 1, lambda value: bool(
        not value or "?" in value or re.search(r"(?<![A-Za-z0-9])PK(?![A-Za-z0-9])", value)))
    db.executescript("""
        CREATE TEMP TABLE sample AS
        SELECT khipu_id AS id, provenance site, okr_num kh,
               investigator_num LIKE 'UR%' ur, orig_inv_num LIKE 'AS%' was_as
        FROM khipu_main WHERE provenance IN ('Ica','Incahuasi','Leymebamba','Pachacamac');

        CREATE TEMP TABLE pendants AS
        SELECT s.id, c.cluster_id g, c.cluster_ordinal slot, c.termination ending,
               coalesce(a.n,0) n, a.code, a.first_code
        FROM sample s JOIN cord c ON s.id=c.khipu_id
        LEFT JOIN (
            SELECT khipu_id, cord_id, count(*) n, trim(min(full_color)) code,
                   trim(min(color_cd_1)) first_code
            FROM ascher_cord_color WHERE pcord_flag=0 GROUP BY khipu_id,cord_id
        ) a ON a.khipu_id=s.id AND a.cord_id=c.cord_id
        WHERE c.cord_level=1;

        CREATE TEMP TABLE eligibility AS
        WITH flags AS (
            SELECT id,g,count(*) width, CASE
                WHEN g IS NULL OR count(*)<3 THEN 'short_or_no_cluster'
                WHEN min(slot)!=1 OR max(slot)!=count(*) OR count(distinct slot)!=count(*)
                    THEN 'irregular_slots'
                WHEN sum(ending IN ('B','C'))>0 THEN 'broken_or_cut'
                WHEN min(n)!=1 OR max(n)!=1 THEN 'missing_or_multiple'
                WHEN max(unknown(code)) THEN 'blank_or_unknown'
            END reason
            FROM pendants GROUP BY id,g
        )
        SELECT id,g,width, CASE
            WHEN reason IS NOT NULL THEN reason
            WHEN count(*) OVER (PARTITION BY id,width,reason)=1 THEN 'size_seen_once'
        END excluded
        FROM flags;

        CREATE TEMP TABLE cells AS
        SELECT id, g, slot, code, first_code, width,
               count(*) OVER (PARTITION BY id,width,slot) num_groups
        FROM pendants JOIN eligibility USING(id,g) WHERE excluded IS NULL;
        CREATE INDEX cells_by_record ON cells(id,width,slot);
        CREATE INDEX cells_by_group ON cells(id,g);
    """)


def published(db):
    rows = db.execute("""
        WITH colored AS (
            SELECT s.site,s.id,c.cord_id,c.cord_ordinal,min(a.color_cd_1) label
            FROM sample s JOIN cord c ON c.khipu_id=s.id JOIN ascher_cord_color a USING(cord_id)
            WHERE a.pcord_flag=0 AND length(a.color_cd_1)>0 GROUP BY c.cord_id
        ), edges AS (
            SELECT id,site,label,lag(label) OVER (PARTITION BY id ORDER BY cord_ordinal,cord_id) prev
            FROM colored
        )
        SELECT site,count(prev),sum(label=prev),count(distinct id) FROM edges
        WHERE prev IS NOT NULL GROUP BY site""")
    sites = {s: dict(pairs=n, same=hits, records=k) for s, n, hits, k in rows}
    omitted = db.execute("""
        SELECT kh FROM sample LEFT JOIN cord c ON c.khipu_id=sample.id
        LEFT JOIN ascher_cord_color a ON a.cord_id=c.cord_id AND a.pcord_flag=0 AND a.color_cd_1!=''
        GROUP BY sample.id HAVING count(distinct a.cord_id)<2 ORDER BY kh""")
    return {"sites": sites, "no_transition": [kh for kh, in omitted],
            **{k: sum(r[k] for r in sites.values()) for k in ("pairs", "same", "records")}}


def recount(db, field):
    # A fixed slot can follow any distinct slot of its group with probability 1/width.
    # Independently shuffling columns pairs each left slot with each possible
    # right slot (including its own group's) with probability 1/num_groups.
    return db.execute(f"""
        WITH within_group AS (
            SELECT a.id, count(distinct a.g) groups, sum(b.slot=a.slot+1) pairs,
                   sum(b.slot=a.slot+1 AND a.{field}=b.{field}) same,
                   sum(1.0*(a.{field}=b.{field})/a.width) palette
            FROM cells a JOIN cells b ON b.id=a.id AND b.g=a.g AND b.slot!=a.slot
            GROUP BY a.id
        ), across_groups AS (
            SELECT a.id, sum(1.0*(a.{field}=b.{field})/a.num_groups) positional
            FROM cells a JOIN cells b ON b.id=a.id AND b.width=a.width AND b.slot=a.slot+1
            GROUP BY a.id
        )
        SELECT kh,site,ur,was_as,groups,pairs,same,palette/pairs,positional/pairs
        FROM within_group JOIN across_groups USING(id) JOIN sample USING(id)""")


def metrics(rows):
    result = {k: sum(r[k] for r in rows)/len(rows) for k in ("observed", "group", "position")}
    result["over_group_pp"] = (result["observed"] - result["group"]) * 100
    result["over_position_pp"] = (result["observed"] - result["position"]) * 100
    return result


def summarize(rows):
    sites = {}
    for site in {r["site"] for r in rows}:
        part = [r for r in rows if r["site"] == site]
        values = metrics(part)
        threshold = max(values["position"], values["group"]) + 0.05
        sites[site] = {k: sum(r[k] for r in part) for k in ("groups", "pairs", "same")} | values | {
            "records": len(part), "passes": values["observed"] >= threshold if len(part) >= 3 else None}
    return {"balanced": metrics(list(sites.values())), "sites": sites, "records": len(rows),
            **{k: sum(row[k] for row in rows) for k in ("groups", "pairs", "same")}}


def rebuild(db):
    prepare(db)
    missing = dict(db.execute("""
        SELECT kh,count(*) FROM cells JOIN sample USING(id)
        WHERE coalesce(first_code,'')='' GROUP BY kh"""))
    subsets = defaultdict(list)
    aliases = defaultdict(int)
    for field in ("code", "first_code"):
        for kh, site, ur, was_as, groups, pairs, same, palette, position in recount(db, field):
            row = dict(kh=kh, site=site, groups=groups, pairs=pairs, same=same,
                       observed=same/pairs, group=palette, position=position)
            if field == "code":
                subsets["full"].append(row)
                if ur:
                    subsets["ur"].append(row)
                    if was_as:
                        aliases[site] += 1
            if kh not in missing:
                subsets["matched_full" if field == "code" else "first"].append(row)
    tables = {k: summarize(rows) for k, rows in subsets.items()}
    sites = tables["full"]["sites"]
    weakest = min(subsets["full"], key=lambda r: (
        r["observed"] - max(r["group"], r["position"]), r["kh"]))
    return tables | {
        "coverage": {
            "records": db.execute("SELECT count(*) FROM sample").fetchone()[0],
            "groups": db.execute("SELECT count(*) FROM eligibility").fetchone()[0],
            "excluded_groups": dict(db.execute("""
                SELECT excluded,count(*) FROM eligibility
                WHERE excluded IS NOT NULL GROUP BY excluded""")),
            "ur_with_as_alias": dict(aliases), "missing_first_codes": missing,
        },
        "published": published(db),
        "counterexample": weakest | metrics([weakest]),
        "passes": sum(row["passes"] is True for row in sites.values()),
        "abstentions": sum(row["passes"] is None for row in sites.values()),
        "omit": {s: metrics([r for key, r in sites.items() if key != s]) for s in sites},
    }


def compare(expected, actual, path="E05"):
    if isinstance(expected, dict) and isinstance(actual, dict) and expected.keys() == actual.keys():
        for key, value in expected.items():
            compare(value, actual[key], f"{path}.{key}")
    elif isinstance(expected, float) and isinstance(actual, (int, float)):
        if not isclose(expected, actual, rel_tol=0, abs_tol=5.01e-9):
            raise ValueError(f"{path} disagrees with source recount")
    elif type(expected) is not type(actual) or expected != actual:
        raise ValueError(f"{path} disagrees with source recount")


if __name__ == "__main__":
    source = ROOT / "data/raw/khipu.db"
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as connection:
        compare(rebuild(connection), json.loads((ROOT / "reports/color_order.json").read_bytes()))
    print("E05 verified against ordered pairs in S01")
