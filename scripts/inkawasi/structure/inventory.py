"""Offline metadata audit. Restrict every join to Incahuasi, Cañete. No scoring."""
import csv
import io
import sqlite3
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from .extract import RAW, SERIES, require


def unique(rows, key, n):
    items = list(rows)
    lookup = {row[key]: row for row in items}
    require(len(items) == len(lookup) == n, f"Check record count or duplicate {key}")
    return lookup


def okr():
    db = sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro&immutable=1", uri=True)
    db.row_factory = sqlite3.Row
    try:
        rows = db.execute("""
            SELECT investigator_num AS record, okr_num AS kh, museum_num AS museum,
                CASE WHEN investigator_num LIKE 'JC%' AND notes LIKE '%Sector B,%'
                     THEN 'B' ELSE '' END AS jc_sector
            FROM khipu_main WHERE provenance='Incahuasi'
            ORDER BY okr_num
        """)
        return unique(rows, "record", 52)
    finally:
        db.close()


def field_guide(expected):
    with ZipFile(RAW / "kfg-2024.zip") as archive:
        files = archive.namelist()
        summary, = (n for n in files if n.endswith("/data/khipu_summary.csv"))
        keep = ("kfg_name", "okr_name", "museum_num")
        with archive.open(summary) as stream:
            data = csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8-sig"))
            rows = unique(({k: r[k] for k in keep} for r in data if r["provenance"] == "Incahuasi"),
                          "kfg_name", 52)
        require(set(rows) == set(expected), "Unmatched catalogue IDs")
        for record, row in rows.items():
            source = expected[record]
            require((source["kh"], source["museum"]) == (row["okr_name"], row["museum_num"]),
                    "Identity conflict at " + record)
            name, = (n for n in files if n.endswith(f"/data/KFG_DB_Excel/{record}.xlsx"))
            # Confirm workbook structure without opening a worksheet of observations.
            with ZipFile(io.BytesIO(archive.read(name))) as book:
                structure = ET.fromstring(book.read("xl/workbook.xml"))
                sheets = {el.get("name") for el in structure.findall(".//{*}sheet")}
                require({"Khipu", "Clusters", "Cords", "Notes"} <= sheets, "Missing tab " + record)
    return rows


def check_inventory():
    """Check digital coverage only. Field counts were compared manually."""
    source = okr()
    field_guide(source)
    first = {key for key in source if key.startswith("UR")}
    second = set(source) - first
    require(len(first) == 29, "Wrong first-season set")
    require(second == {f"JC{n:03}" for n in range(1, 24)}, "Wrong second-season set")
    require(all(source[key]["jc_sector"] == "B" for key in second), "Sector not explicit")
    require(len({r["kh"] for r in source.values()}) == 52, "Repeated KH")
    for _, name, kh, _ in SERIES:
        require(name in first and source[name]["kh"] == kh, "Series identity drift")
