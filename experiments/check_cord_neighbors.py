"""E10. Recount in SQL from S01. Optionally check the external Open Quipu Large edition."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from inputs import RAW, ROOT, require

LARGE_SHA = "9db036c342c78f7edd6f63f40a511fa1ee5be9e8a141b5377fc4b6aa71e2df7f"


def recount(db):
    db.executescript("""
        CREATE TEMP TABLE audit AS
        WITH missing(kind,id,label) AS (
            SELECT 'color',cord_id,CASE WHEN min(khipu_id)=max(khipu_id)
                AND count(*)=count(khipu_id) THEN min(khipu_id) END
            FROM ascher_cord_color WHERE pcord_flag=0 AND cord_id NOT IN (SELECT cord_id FROM cord)
            GROUP BY cord_id
            UNION ALL
            SELECT DISTINCT 'knot',cord_id,NULL FROM knot WHERE cord_id NOT IN (SELECT cord_id FROM cord)
        )
        SELECT m.*,l.cord_id lo,h.cord_id hi,coalesce(k.archive_num,0) archive,
            CASE WHEN h.cord_id IS NULL OR m.id-l.cord_id <= h.cord_id-m.id
                 THEN l.khipu_id ELSE h.khipu_id END nearest,
            CASE WHEN l.khipu_id = h.khipu_id THEN l.khipu_id END both,
            k.khipu_id known
        FROM missing m LEFT JOIN khipu_main k ON m.label=k.khipu_id
          LEFT JOIN cord l ON l.cord_id=(SELECT max(cord_id) FROM cord WHERE cord_id<m.id)
          LEFT JOIN cord h ON h.cord_id=(SELECT min(cord_id) FROM cord WHERE cord_id>m.id);
    """)
    csv = "source,cord_id,below,above,nearest,agreement\n"
    for line, in db.execute("""
            SELECT printf('%s,%d,%s,%s,%s,%s',kind,id,lo,hi,nearest,both) FROM audit ORDER BY kind,id
    """):
        csv += line + "\n"
    digest = hashlib.sha256(csv.encode("ascii")).hexdigest()
    if digest != (ROOT / "experiments/E10-forecast.sha256").read_text().strip():
        raise ValueError("Raw SQL does not recover the sealed forecast")

    def count(condition="1", args=()):
        n, a, b, c = db.execute(f"""
            SELECT count(*), count(*) FILTER (WHERE nearest=label),
                   count(both), count(*) FILTER (WHERE both=label)
            FROM audit WHERE kind='color' AND {condition}""", args).fetchone()
        return dict(total=n, nearest=dict(issued=n, correct=a, errors=n-a, abstained=0),
                    agreement=dict(issued=b, correct=c, errors=b-c, abstained=n-b),
                    passed=bool(b and b/n >= .5 and c/b >= .9))

    drops = {}
    for name, keys in (("object", "label"), ("archive", "archive"), ("gap", "lo,hi")):
        largest = db.execute(f"""SELECT {keys} FROM audit WHERE kind='color'
            GROUP BY {keys} ORDER BY count(*) DESC,{keys} LIMIT 1""").fetchone()
        other = " OR ".join(f"{field} IS NOT ?" for field in keys.split(","))
        removed = list(largest) if name == "gap" else int(largest[0])
        drops[name] = dict(removed=removed, **count(f"({other})", largest))
    objects, unknown, missing = db.execute("""SELECT count(DISTINCT both),sum(label IS NULL),
        sum(label IS NOT NULL AND known IS NULL) FROM audit WHERE kind='color'""").fetchone()
    n, issued, common = db.execute("""SELECT count(*),count(both),
        count(DISTINCT both) FILTER (WHERE both IN (SELECT both FROM audit WHERE kind='color'))
        FROM audit WHERE kind='knot'""").fetchone()
    leads = dict(db.execute("""SELECT okr_num,count(*) FROM audit JOIN khipu_main ON both=khipu_id
        WHERE kind='knot' GROUP BY okr_num"""))
    return dict(forecast_sha256=digest, colors=count(), drop=drops, unlabelled=unknown,
                missing_object=missing, color_objects=objects,
                knots=dict(total=n, issued=issued, abstained=n-issued, overlap_objects=common, leads=leads))


def check_large(db, path):
    """Compare source rows, keeping the two upstream SQLite namespaces separate."""
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != LARGE_SHA:
            raise ValueError("Expected the pinned Open Quipu Large release")
    db.execute("ATTACH DATABASE ? AS large", (path.resolve().as_uri() + "?mode=ro",))
    sha, = db.execute("SELECT sha256 FROM large.source_manifest WHERE source='okr'").fetchone()
    with (RAW / "khipu.db").open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != sha:
            raise ValueError("Different OKR main input")
    for table, cols, extra in (
        ("ascher_cord_color", "color_id,cord_id,khipu_id", " AND pcord_flag=0"),
        ("knot", "knot_id,cord_id,cluster_id", ""),
        ("knot_cluster", "cluster_id,cord_id,num_knots", ""),
    ):
        cond = "WHERE cord_id NOT IN (SELECT cord_id FROM {}cord)" + extra
        source = sorted(db.execute(f"SELECT {cols} FROM main.{table} " + cond.format("main.")))
        other = list(db.execute(f"SELECT {cols},quipu_id FROM large.okr_{table} " + cond.format("large.okr_")))
        if source != sorted(r[:-1] for r in other):
            raise ValueError(f"Unmatched source keys differ for {table}")
        print(table, len(other), "rows,", sum(r[-1] is not None for r in other), "with QU")
    checks = {
        "QU inventory": "SELECT count(*) FROM large.quipu",
        "Level one": "SELECT count(*) FROM large.cord WHERE okr_level=1",
        "Supplement cord collisions": "SELECT count(*) FROM audit JOIN large.as1_as9_cord ON id=cord_id",
        "Color QU conflicts with direct object mapping": """
            SELECT count(*) FROM large.okr_ascher_cord_color c
            LEFT JOIN large.source_record s ON s.source='okr' AND c.khipu_id=s.okr_quipu_id
            WHERE c.pcord_flag=0 AND c.cord_id IN (SELECT id FROM audit WHERE kind='color')
            AND s.quipu_id IS NOT c.quipu_id""",
    }
    for name, sql in checks.items():
        print(name, db.execute(sql).fetchone()[0])
    print("Neighbor records only, not inferred knot assignments:")
    for row in db.execute("""SELECT s.okr_id,s.quipu_id,count(*) FROM audit
            JOIN large.source_record s ON s.source='okr' AND both=s.okr_quipu_id
            WHERE kind='knot' GROUP BY s.okr_id,s.quipu_id ORDER BY s.okr_id"""):
        print(*row)
    print("Same-object primary cord collisions:")
    for row in db.execute("""SELECT DISTINCT c.cord_id,s.okr_id,c.quipu_id
           FROM large.okr_ascher_cord_color c JOIN audit a ON a.id=c.cord_id AND a.kind='color'
           JOIN main.primary_cord p ON c.cord_id=p.pcord_id AND c.khipu_id=p.khipu_id
           JOIN large.source_record s ON s.source='okr' AND c.khipu_id=s.okr_quipu_id
           WHERE c.pcord_flag=0 ORDER BY c.cord_id"""):
        print(*row)
    print("Discrepant cluster, source cord ID, lower and upper record, agreement key:")
    for row in db.execute("""SELECT k.cluster_id,a.id,l.okr_num,h.okr_num,a.both
            FROM main.knot_cluster k JOIN audit a ON a.id=k.cord_id AND a.kind='knot'
            JOIN main.cord cl ON a.lo=cl.cord_id JOIN main.cord ch ON a.hi=ch.cord_id
            JOIN main.khipu_main l ON cl.khipu_id=l.khipu_id
            JOIN main.khipu_main h ON ch.khipu_id=h.khipu_id
            WHERE k.cluster_id IN (1054184,1054193) ORDER BY k.cluster_id"""):
        print(*row)
    print("KH0049, accession, registry references, level-one rows:")
    print(*db.execute("""SELECT m.museum_num,r.collection_number,count(*)
        FROM main.khipu_main m JOIN main.cord c USING (khipu_id)
        JOIN large.okr_registry r ON r.okr_id=m.okr_num
        WHERE m.okr_num='KH0049' AND c.cord_level=1 GROUP BY m.museum_num,r.collection_number""").fetchone())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--large", type=Path)
    args = parser.parse_args()
    require("S01")
    with closing(sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as db:
        expected = recount(db)
        if expected != json.loads((ROOT / "reports/cord_neighbors.json").read_text(encoding="utf8")):
            raise ValueError("E10 report differs from raw SQL recount")
        print("E10 verified all predictions, object counts and omissions.")
        if args.large:
            check_large(db, args.large)
