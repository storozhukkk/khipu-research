"""Rebuild the four-object structural audit before consulting any amount."""

from collections import Counter
from contextlib import closing
import csv
from hashlib import file_digest, sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
import sqlite3
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "data/raw"
DB, ZIP = RAW / "khipu.db", RAW / "kfg-2024.zip"
HISTORY = json.loads((ROOT / "docs/inkawasi/summaries/fingerprints.json").read_text("utf8"))

# UR, OKR and published "cords" field from Appendix I, rows 6, 7, 11, 12.
OBJECTS = [("UR259", "KH0495", 13), ("UR260", "KH0496", 24),
           ("UR264", "KH0500", 226), ("UR265", "KH0501", 14)]
PAIRS = (("corridor", "UR260", "UR259", 4), ("hall", "UR264", "UR265", 7))


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def dimensions(groups, width):
    """Ordinary groups only. These flags never authorize an arithmetic test."""
    require(groups and all(g > 0 for g in groups) and width > 0, "Invalid dimensions")
    return dict(ordinary_groups=len(groups), ordinary_roots=sum(groups),
                short_roots=width, one_per_group=len(groups) == width,
                same_rank_across_groups=len(groups) >= 2 and all(g == width for g in groups),
                divisible_by_short_width=sum(groups) % width == 0)


def check_partition(groups, n):
    following = 1
    for i, g in enumerate(groups, 1):
        require(g["group"] == i and g["first"] == following and
                g["last"] == following + g["size"] - 1 and g["size"] > 0, "Boundary")
        following = g["last"] + 1
    require(n > 0 and following == n + 1, "Root coverage")


def read_workbook(archive, ur):
    member, = [p for p in archive.namelist() if p.endswith(f"/data/KFG_DB_Excel/{ur}.xlsx")]
    with ZipFile(BytesIO(archive.read(member))) as book:
        tabs = ET.fromstring(book.read("xl/workbook.xml")).findall(".//{*}sheet")
        require([t.get("name") for t in tabs[3:5]] == ["Clusters", "Cords"], "Sheet order")
        pool = ET.fromstring(book.read("xl/sharedStrings.xml")).findall("./{*}si")

        def column_a(sheet, header):
            xml = ET.fromstring(book.read(f"xl/worksheets/sheet{sheet}.xml"))
            for i, row in enumerate(xml.findall(".//{*}row"), 1):
                cell = row.find(f"./{{*}}c[@r='A{i}']")
                require(cell is not None and cell.get("t") == "s", "Column A")
                node = pool[int(cell.findtext("./{*}v"))]
                value = "".join(t.text or "" for t in node.findall(".//{*}t")).strip()
                if i == 1:
                    require(value == header, "Header")
                else:
                    yield value

        bounds = []
        for label in column_a(4, "!-- Pendant Data"):
            (a, b), = re.findall(r"\((\d+)(?:-(\d+))?\)", label)
            bounds.append((int(a), int(b or a)))
        paths = set()
        for label in column_a(5, "Cord_Name"):
            require(re.fullmatch(r"p[1-9]\d*(?:s[1-9]\d*)*", label), "Path")
            p = tuple(map(int, label[1:].split("s")))
            require(p not in paths, "Duplicate path")
            paths.add(p)
        require(all(len(p) == 1 or p[:-1] in paths for p in paths), "Orphan path")
        return bounds, paths


def extract(db, archive, ur, kh, printed):
    (kid, complete, museum), = db.execute("""
        SELECT khipu_id, complete, museum_num FROM khipu_main
        WHERE provenance='Incahuasi' AND investigator_num=? AND okr_num=?""", (ur, kh))
    (begin, end), = db.execute(
        "SELECT beginning, termination FROM primary_cord WHERE khipu_id=?", (kid,))
    groups = []
    group_ids = {}
    for cid, order, first, last, size, code, start, stop in db.execute("""
        SELECT cluster_id, ordinal, beg_cord, end_cord, num_cords, grouping_class,
               start_position, end_position FROM cord_cluster
        WHERE khipu_id=? AND cluster_level=1 ORDER BY ordinal""", (kid,)):
        require(code in ("", "M") and cid not in group_ids, "Cluster class or id")
        g = dict(record=ur, group=order, first=first, last=last, size=size,
                 kind=code or "ordinary", begin_cm=start, end_cm=stop)
        groups.append(g)
        group_ids[cid] = g

    roots, colors, paths = {}, {}, {}
    levels, broken, branches = Counter(), Counter(), Counter()
    for cid, level, ordinal, parent, group, slot, term, kind, color in db.execute("""
        SELECT c.cord_id, c.cord_level, c.cord_ordinal, c.pendant_from, c.cluster_id,
               c.cluster_ordinal, c.termination, c.cord_classification, a.full_color
        FROM cord c LEFT JOIN ascher_cord_color a
        ON c.cord_level=1 AND a.khipu_id=c.khipu_id AND a.cord_id=c.cord_id AND a.pcord_flag=0
        WHERE c.khipu_id=? ORDER BY c.cord_level, c.cord_ordinal, c.cord_id""", (kid,)):
        require(cid not in paths, "Repeated cord or multiple color rows")
        if level == 1:
            g = group_ids[group]
            require(parent == kid and ordinal == len(roots) + 1 and
                    g["first"] <= ordinal <= g["last"] and slot == ordinal - g["first"] + 1
                    and (kind or "ordinary") == g["kind"], "Root assignment")
            roots[ordinal] = term
            colors[ordinal] = color or "unrecorded"
            paths[cid] = (ordinal,)
        else:
            require(parent in paths and len(paths[parent]) == level - 1 and ordinal > 0,
                    "Invalid subsidiary parent or numbering")
            paths[cid] = paths[parent] + (ordinal,)
            if level == 2:
                branches[paths[parent][0]] += 1
        levels[level] += 1
        if term == "B":
            broken[level] += 1

    check_partition(groups, len(roots))
    local = set(paths.values())
    require(len(local) == len(paths), "Duplicate local path")
    bounds, other = read_workbook(archive, ur)
    require(bounds == [(g["first"], g["last"]) for g in groups], "Group disagreement")
    require({p for p in other if len(p) == 1} == {(p,) for p in roots}, "Root disagreement")
    for g in groups:
        ids = range(g["first"], g["last"] + 1)
        g["broken_roots"] = sum(roots[k] == "B" for k in ids)
        g["immediate_children"] = sum(branches[k] for k in ids)
    rec = dict(kh=kh, museum=museum, appendix_cords=printed, complete=complete,
               primary_ends=[begin, end], okr_by_level=levels, broken_by_level=broken,
               roots=len(roots), root_colors=Counter(colors.values()),
               direct_children_per_parent=dict(branches),
               kfg_by_level=Counter(sorted(len(p) for p in other)), same_ordered_ranges=True,
               paths_only_okr=sorted(local - other), paths_only_kfg=sorted(other - local))
    return rec, groups


def verify(files, expected):
    for name, content in files.items():
        require(sha256(content.encode()).hexdigest() == expected[name], f"Replay mismatch: {name}")


def build():
    pins = HISTORY["original_sha256"]
    for path in (DB, ZIP):
        with path.open("rb") as f:
            require(file_digest(f, "sha256").hexdigest() == pins[path.name], f"Changed {path.name}")
    records, clusters = {}, {}
    uri = DB.resolve().as_uri() + "?mode=ro&immutable=1"
    with closing(sqlite3.connect(uri, uri=True)) as db, ZipFile(ZIP) as archive:
        db.execute("PRAGMA query_only=ON")
        for ur, kh, printed in OBJECTS:
            records[ur], clusters[ur] = extract(db, archive, ur, kh, printed)
    checks = {}
    for _, long, short, _ in PAIRS:
        require(all(g["kind"] == "ordinary" for g in clusters[short]), "Special short position")
        rows = [g["size"] for g in clusters[long] if g["kind"] == "ordinary"]
        checks[f"{long} to {short}"] = dimensions(rows, records[short]["roots"])
    out = StringIO()
    writer = csv.DictWriter(out, fieldnames=list(clusters[OBJECTS[0][0]][0]), lineterminator="\n")
    writer.writeheader()
    for groups in clusters.values():
        writer.writerows(groups)
    records_and_checks = dict(records=records, dimensions=checks)
    files = {"groups.csv": out.getvalue(),
             "audit.json": json.dumps(records_and_checks, indent=2) + "\n"}
    verify(files, pins)
    return files, records, clusters
