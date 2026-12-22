"""Build the local analysis database. No SQL, macros or other code from source archives runs."""
import csv
import io
import json
import re
import sqlite3
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from inputs import DERIVED, RAW, ROOT, require

DB = DERIVED / "corpus.sqlite"
MOOR = "https://github.com/VladimirMoor/khipu-links/blob/7a5e8393cf1f630aff8b1b5484c1f7bb425048f2/docs/project_log_ru.md"
HYP = re.compile(r"^\s*(?:[-*]\s+)?\*{2}\u0413(\d+)\b")


def xlsx_rows(book, number):
    strings = []
    if "xl/sharedStrings.xml" in book.namelist():
        strings = ["".join(x.itertext()) for x in ET.fromstring(book.read("xl/sharedStrings.xml"))]
    for row in ET.fromstring(book.read(f"xl/worksheets/sheet{number}.xml")).findall(".//{*}row"):
        cells = {}
        for c in row.findall("{*}c"):
            value = c.findtext("{*}v")
            if c.get("t") == "s":
                value = strings[int(value)]
            elif c.get("t") == "inlineStr":
                value = "".join(c.itertext())
            cells[c.get("r").rstrip("0123456789")] = value
        yield cells


def add_book(db, edition, filename, location):
    with zipfile.ZipFile(location) as book:
        rows = xlsx_rows(book, 5)
        header = next(rows)
        if [header.get(c) for c in "AFI"] != ["Cord_Name", "Termination", "Value"]:
            raise ValueError(f"Unexpected schema in {filename}: {header}")
        for i, row in enumerate(rows, start=2):
            if not row.get("A"):
                raise ValueError(f"Unnamed cord {filename}:{i}")
            db.execute("INSERT INTO kfg VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                       (edition, filename, i, *(row.get(c) for c in "ABCDEFGHI")))
        if edition == "2026":
            changes = xlsx_rows(book, 6)
            if next(changes).get("G") != "Explanation":
                raise ValueError("Unexpected change log")
            for row in changes:
                db.execute("INSERT INTO changes VALUES(?,?,?,?,?,?,?,?)",
                           (filename, *(row.get(c) for c in "ABCDEFG")))


def kfg(db):
    db.executescript("""
        CREATE TABLE kfg(edition TEXT, book TEXT, sheet_row INTEGER, name TEXT,
          twist TEXT, attachment TEXT, knots TEXT, length REAL, termination TEXT,
          thickness REAL, color TEXT, value INTEGER, PRIMARY KEY(edition,book,sheet_row));
        CREATE INDEX cord_name ON kfg(edition,book,name);
        CREATE TABLE changes(book TEXT, date TEXT, who TEXT, what TEXT,
          old TEXT, new TEXT, impact TEXT, explanation TEXT);
        CREATE TABLE summary(book TEXT PRIMARY KEY, kh TEXT, author_code TEXT, fields TEXT);
    """)
    with zipfile.ZipFile(RAW / "kfg-2024.zip") as archive:
        entry, = [p for p in archive.namelist() if p.endswith("/data/khipu_summary.csv")]
        summary = io.TextIOWrapper(archive.open(entry), encoding="utf-8-sig", newline="")
        for row in csv.DictReader(summary):
            db.execute("INSERT INTO summary VALUES(?,?,?,?)", (row["legal_filename"], row["okr_name"],
                       row["kfg_name"], json.dumps(row, ensure_ascii=False)))
        files = {Path(p).stem: p for p in archive.namelist()
                 if "/data/KFG_DB_Excel/" in p and p.endswith(".xlsx")}
        selected = {row[0] for row in db.execute("SELECT book FROM summary")}
        if set(files) - selected != {"UR044"} or selected - set(files):
            raise ValueError("Workbook inventory differs from expected snapshot")
        for name in sorted(selected):
            add_book(db, "2024", name, io.BytesIO(archive.read(files[name])))
    for name in ("KH0303", "KH0304", "KH0305"):
        add_book(db, "2026", name, RAW / (name + ".xlsx"))


def okr(db):
    db.execute("ATTACH DATABASE ? AS src", ((RAW / "khipu.db").as_uri() + "?mode=ro",))
    if db.execute("PRAGMA src.integrity_check").fetchone() != ("ok",):
        raise ValueError("Source database failed SQLite integrity check")
    db.executescript("""
        CREATE TABLE objects AS
        SELECT okr_num AS kh, khipu_id, investigator_num AS alias, orig_inv_num AS original,
               museum_name AS museum, museum_num, provenance, region, archive_num
        FROM src.khipu_main;
        CREATE UNIQUE INDEX object_id ON objects(khipu_id);
        CREATE UNIQUE INDEX kh_id ON objects(kh);
        CREATE TABLE knots AS
        SELECT cord_id, knot_id, type_code, direction, knot_value_type AS value, num_turns,
               knot_ordinal, cluster_id, cluster_ordinal FROM src.knot;
        CREATE INDEX knot_cord ON knots(cord_id);
        CREATE TABLE colors AS
        SELECT color_id,khipu_id,cord_id,full_color,range_beg,range_end FROM src.ascher_cord_color
        WHERE pcord_flag=0;
        CREATE TABLE cords AS
        WITH measures AS (
            SELECT cord_id, count(*) AS n_knots, sum(value) AS raw_sum,
                   sum(value=0) AS zero_knots
            FROM knots GROUP BY cord_id
        )
        SELECT o.kh, c.khipu_id, c.cord_id, c.cord_ordinal AS pos, c.cord_level AS level,
               c.cluster_id, c.cluster_ordinal, c.pendant_from, c.attached_to,
               c.investigator_cord_num, c.cord_classification, c.termination,
               c.fiber, c.twist, c.attachment_type, c.cord_length, c.cord_notes,
               coalesce(m.n_knots,0) AS n_knots, m.raw_sum,
               coalesce(m.zero_knots,0) AS zero_knots
        FROM src.cord c JOIN objects o USING(khipu_id) LEFT JOIN measures m USING(cord_id);
        CREATE UNIQUE INDEX id_cord ON cords(cord_id);
        CREATE INDEX by_position ON cords(kh,level,pos);
        CREATE VIEW unmatched_knots AS
        SELECT k.* FROM knots k LEFT JOIN cords c USING(cord_id) WHERE c.cord_id IS NULL;
    """)


def bibliography(db):
    db.executescript("""
        CREATE TABLE literature(ref TEXT PRIMARY KEY, year TEXT, authors TEXT,
            title TEXT, fields TEXT);
        CREATE TABLE mentions(ref TEXT REFERENCES literature(ref), code TEXT, fields TEXT);
        CREATE INDEX by_ref ON mentions(ref);
        CREATE TABLE prior(line INTEGER PRIMARY KEY, id TEXT, link TEXT, body TEXT);
    """)
    with (RAW / "literature.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            db.execute("INSERT INTO literature VALUES(?,?,?,?,?)",
                       (row["LitREF"], row["Year"], row["Authors (as per literature)"],
                        row["Title"], json.dumps(row, ensure_ascii=False)))
    with (RAW / "connections.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            db.execute("INSERT INTO mentions VALUES(?,?,?)", (row["LitREF"], row["KFG_Khipu_Code"],
                       json.dumps(row, ensure_ascii=False)))
    lines = (RAW / "khipu-links.md").read_text(encoding="utf8").splitlines()
    headings = [(i, "G" + m[1]) for i, line in enumerate(lines) if (m := HYP.match(line))]
    for i, (start, label) in enumerate(headings):
        stop = headings[i+1][0] if i+1 < len(headings) else len(lines)
        db.execute("INSERT INTO prior VALUES(?,?,?,?)",
                   (start+1, label, f"{MOOR}#L{start+1}", "\n".join(lines[start:stop])))


def counts(db):
    checks = {
        "objects_with_cords": "SELECT count(DISTINCT kh) FROM cords",
        "level1": "SELECT count(*) FROM cords WHERE level=1",
        "broken": "SELECT count(*) FROM cords WHERE termination='B'",
        "no_knot_row": "SELECT count(*) FROM cords WHERE n_knots=0",
        "zero_knot_rows": "SELECT count(*) FROM knots WHERE value=0",
        "kfg2024_cords": "SELECT count(*) FROM kfg WHERE edition='2024'",
        "kfg2026_cords": "SELECT count(*) FROM kfg WHERE edition='2026'",
        "distinct_kh_summary": "SELECT count(DISTINCT kh) FROM summary",
        "distinct_literature_with_links": "SELECT count(DISTINCT ref) FROM mentions",
        "mention_labels": "SELECT count(DISTINCT code) FROM mentions",
        "distinct_log_ids": "SELECT count(DISTINCT id) FROM prior"
    }
    for name in ("objects","cords","knots","unmatched_knots","summary","literature","mentions","prior"):
        checks[name] = f"SELECT count(*) FROM {name}"
    return {k: db.execute(v).fetchone()[0] for k, v in checks.items()}


def main():
    require()
    DERIVED.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DERIVED) as folder:
        tmp = Path(folder) / DB.name
        db = sqlite3.connect(tmp.as_uri(), uri=True)
        try:
            db.execute("PRAGMA foreign_keys = ON")
            okr(db)
            kfg(db)
            bibliography(db)
            db.commit()
            result = counts(db)
            if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                raise ValueError("Derived database failed SQLite integrity check")
        finally:
            db.close()
        tmp.replace(DB)
    (ROOT / "reports/inventory.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n")
    print(result)


if __name__ == "__main__":
    main()
