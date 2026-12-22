"""Independent E01 arithmetic check on the same transcriptions, not new observations."""

import argparse
import csv
import re
import sqlite3
from contextlib import closing
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
IDENTIFIERS = {"UR066": "KH0303", "UR067": "KH0304", "UR068": "KH0305"}
FIELDS = ("sum_068", "ur067", "ur066", "broken_067", "broken_066")


def from_sqlite():
    # Read knot contributions as recorded, including zero-valued E entries.
    sql = """
        SELECT m.investigator_num, m.okr_num, c.cord_ordinal, c.termination,
               COUNT(k.knot_id), COUNT(k.knot_value_type), SUM(k.knot_value_type)
        FROM khipu_main m JOIN cord c ON c.khipu_id = m.khipu_id
        LEFT JOIN knot k ON k.cord_id = c.cord_id
        WHERE c.cord_level = 1 AND m.investigator_num IN (?, ?, ?)
        GROUP BY c.cord_id
    """
    result = {name: {} for name in IDENTIFIERS}
    uri = (RAW / "khipu.db").as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        for name, kh, pos, end, knots, known, value in db.execute(sql, tuple(IDENTIFIERS)):
            if kh != IDENTIFIERS[name] or pos in result[name] or knots != known or not end:
                raise ValueError(f"Invalid OKR record for {name} p{pos}")
            result[name][pos] = (value if knots else 0, end)
    return result


def from_book(source):
    # All six pinned workbooks use shared strings and Cords as their fifth sheet.
    with ZipFile(source) as book:
        parts = ET.fromstring(book.read("xl/workbook.xml")).findall(".//{*}sheet")
        if parts[4].get("name") != "Cords":
            raise ValueError("Expected Cords as sheet 5")
        strings = ["".join(s.itertext()) for s in ET.fromstring(book.read("xl/sharedStrings.xml"))]
        rows = ET.fromstring(book.read("xl/worksheets/sheet5.xml")).findall(".//{*}row")
    result = {}
    for i, row in enumerate(rows):
        fields = {}
        for cell in row:
            column = cell.get("r").rstrip("0123456789")
            if column in ("A", "F", "I"):
                v = cell.findtext("{*}v")
                fields[column] = strings[int(v)] if cell.get("t") == "s" else v
        if not i:
            if fields != {"A": "Cord_Name", "F": "Termination", "I": "Value"}:
                raise ValueError(f"Unexpected KFG columns {fields}")
        elif re.fullmatch(r"p[0-9]+", fields["A"]):
            pos = int(fields["A"][1:])
            if pos in result or not fields["F"]:
                raise ValueError(f"Invalid KFG record at p{pos}")
            result[pos] = (int(fields["I"]), fields["F"])
    return result


def editions():
    yield "okr", from_sqlite()
    with ZipFile(RAW / "kfg-2024.zip") as archive:
        earlier = {}
        for name in IDENTIFIERS:
            suffix = f"/data/KFG_DB_Excel/{name}.xlsx"
            member, = (p for p in archive.namelist() if ("/" + p).endswith(suffix))
            earlier[name] = from_book(BytesIO(archive.read(member)))
        yield "2024", earlier
    yield "2026", {name: from_book(RAW / f"{kh}.xlsx") for name, kh in IDENTIFIERS.items()}


def recalculate(cords):
    # Split UR068 into contiguous blocks first, then transpose them.
    blocks = [[cords["UR068"][start + j] for j in range(20)] for start in (14, 34, 54)]
    for pos, triple in enumerate(zip(*blocks, strict=True), start=13):
        targets = (cords["UR067"][pos], cords["UR066"][pos])
        flags = [int(any(end in {"B", "C"} for _, end in (*triple, t))) for t in targets]
        yield (sum(v for v, _ in triple), targets[0][0], targets[1][0], *flags)


def compare(path, expected):
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for line in csv.DictReader(stream):
            key = (line["edition"], int(line["index"]))
            if key in seen or key not in expected:
                raise ValueError(f"Duplicate or unexpected row {key}")
            seen.add(key)
            actual = tuple(int(line[f]) for f in FIELDS)
            if actual != expected[key]:
                raise ValueError(f"{key} {FIELDS}: report {actual}, raw sources {expected[key]}")
    if seen != expected.keys():
        raise ValueError(f"Missing rows: {sorted(expected.keys() - seen)}")
    print(f"Verified {len(seen)} rows x {len(FIELDS)} fields.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", nargs="?", type=Path, const=ROOT / "reports" / "puruchuco.csv")
    args = parser.parse_args()
    expected = {}
    for edition, cords in editions():
        rows = list(recalculate(cords))
        expected.update({(edition, i): row for i, row in enumerate(rows, 1)})
        for col, name in enumerate(("UR067", "UR066"), 1):
            intact = [r for r in rows if not r[col + 2]]
            matches = sum(r[0] == r[col] for r in rows)
            filtered = sum(r[0] == r[col] for r in intact)
            print(f"{edition} vs {name}: exact {matches}/{len(rows)}, excluding B/C {filtered}/{len(intact)}")
    if args.compare is not None:
        compare(args.compare, expected)


if __name__ == "__main__":
    main()
