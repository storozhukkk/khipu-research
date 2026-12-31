"""Read amounts only for the ordinary root paths in the verified audit."""

from contextlib import closing
from io import BytesIO
import re
import sqlite3
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from .structure import DB, ZIP, require

ROSTER = {"UR259": ("KH0495", 13), "UR260": ("KH0496", 24),
          "UR264": ("KH0500", 211), "UR265": ("KH0501", 14)}


def parse(raw):
    if re.fullmatch(r"[0-9]+(?:\.0+)?", raw.strip()):
        return int(raw.strip().split(".")[0])
    return None


def workbook(archive, ur, n):
    member, = [p for p in archive.namelist() if p.endswith(f"/data/KFG_DB_Excel/{ur}.xlsx")]
    roots = {}
    with ZipFile(BytesIO(archive.read(member))) as book:
        tabs = ET.fromstring(book.read("xl/workbook.xml")).findall(".//{*}sheet")
        require(tabs[4].get("name") == "Cords", "Wrong sheet")
        shared = ET.fromstring(book.read("xl/sharedStrings.xml")).findall("./{*}si")
        sheet = ET.fromstring(book.read("xl/worksheets/sheet5.xml"))
        for row in sheet.findall(".//{*}row"):
            num = int(row.get("r"))
            cells = {c.get("r").rstrip("0123456789"): c for c in row.findall("./{*}c")}

            def raw(col):
                c = cells.get(col)
                if c is None:
                    return ""
                if c.find("./{*}f") is not None:
                    return "[formula]"
                val = c.findtext("./{*}v") or ""
                kind = c.get("t", "n")
                if kind == "s":
                    return "".join(t.text or "" for t in shared[int(val)].findall(".//{*}t"))
                if kind == "inlineStr":
                    return "".join(t.text or "" for t in c.findall(".//{*}t"))
                return val if kind in ("n", "str") else f"[{kind}]"

            if num == 1:
                require([raw(col) for col in "AFIJL"] ==
                        ["Cord_Name", "Termination", "Value", "Alt_Value", "Notes"], "Header")
                continue
            path = raw("A").strip()
            require(re.fullmatch(r"p[1-9]\d*(?:s[1-9]\d*)*", path), "Cord path")
            if "s" in path:
                continue
            p = int(path[1:])
            require(1 <= p <= n and p not in roots, "Invalid root path")
            if (ur, p) == ("UR264", 199):
                roots[p] = dict(sheet_row=num, kfg_end="", raw_I="", raw_J="", noted=None)
                continue
            note = cells.get("L")
            noted = note is not None and any(note.find("./{*}" + k) is not None
                                             for k in ("v", "is", "f"))
            roots[p] = dict(sheet_row=num, kfg_end=raw("F"), raw_I=raw("I"),
                            raw_J=raw("J"), noted=noted)
    require(len(roots) == n, "Workbook coverage")
    return roots


def reading(row, end, knot):
    value, alt = parse(row["raw_I"]), parse(row["raw_J"])
    alt_present = bool(row["raw_J"].strip())
    settled = value is not None and (not alt_present or alt == value)
    core = bool(settled and value > 0 and end == row["kfg_end"].strip() == "K" and knot)
    return dict(value=value, alt=alt, alt_present=alt_present, core=core)


def extract(prior, groups):
    uri = DB.resolve().as_uri() + "?immutable=1&mode=ro"
    out = []
    with closing(sqlite3.connect(uri, uri=True)) as db, ZipFile(ZIP) as archive:
        db.execute("PRAGMA query_only=ON")
        for ur, (kh, n) in ROSTER.items():
            require(prior[ur]["roots"] == n and prior[ur]["kh"] == kh, "Roster")
            (kid,), = db.execute("""SELECT khipu_id FROM khipu_main WHERE provenance='Incahuasi'
                                     AND investigator_num=? AND okr_num=?""", (ur, kh))
            rows = db.execute("""
              SELECT c.cord_ordinal, c.termination, c.cord_classification,
                     cc.ordinal, cc.beg_cord, cc.end_cord, cc.grouping_class,
                     CASE WHEN c.cord_classification='' THEN
                       EXISTS(SELECT 1 FROM knot k WHERE k.cord_id=c.cord_id) END
              FROM cord c JOIN cord_cluster cc
                ON cc.khipu_id=c.khipu_id AND cc.cluster_id=c.cluster_id
              WHERE c.khipu_id=? AND c.cord_level=1 AND cc.cluster_level=1
              ORDER BY c.cord_ordinal""", (kid,)).fetchall()
            require(len(rows) == n, "Database coverage")
            bounds = groups[ur]
            book = workbook(archive, ur, n)
            for i, (p, end, kind, order, a, b, cls, knot) in enumerate(rows, 1):
                g = bounds[order - 1]
                expected = "M" if (ur, i) == ("UR264", 199) else ""
                require(p == i and kind == cls == expected and a <= p <= b and
                        (g["group"], g["first"], g["last"], g["kind"]) ==
                        (order, a, b, kind or "ordinary"), "Different root structure")
                r = book[p]
                out.append(dict(record=ur, kh=kh, p=p, group=order, kind=kind or "ordinary",
                                okr_end=end, knot_present=knot, **r, **reading(r, end, knot)))
    return out
