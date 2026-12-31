"""Read only the allowed structural fields of four public Inkawasi records."""
from collections import defaultdict
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import re
import sqlite3
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "docs" / "inkawasi" / "structure"
RAW = ROOT / "data" / "raw"
DB = RAW / "khipu.db"
ZIP = RAW / "kfg-2024.zip"
PAPER = RAW / "S1045663518000640sup001.docx"
PAPER_SHA = "add4e9b8d99128897b494d10ff267f9c88fa041d9552b10298a63aa1d62bc33a"
PACKET_SHA = "340c2f7c43ffde6efedddd078742e05c41d8dbdc532bc677a00a4bc191a5845c"
PINS = {
    BASE / "scope.md": "0df1bb8a6451a1e60f6ff1e424086b978feabc4d3bc7b99cf40dca36c511181f",
    BASE / "method.md": "bdadd21f6aec81f8f253dad95c0585cce0cb604803afede67e25a238cf5b4eb7",
    BASE / "plan.md": "01a1f2f4a7d666b978bd0b3818df040f4ad7da8beb0a4bd88ba865228b4fc744",
    DB: "607913034a0f478c5c792025d0c3cab8a9a8f05223ed6bc9c2990122a8c1c4db",
    ZIP: "fa58f03c7be5b8eb1691f4506e9376e7df0b40e1f1a812a16cdd98e32b4d67e9",
}
# Alias, printed series, checked catalogue link and zero-based position column.
SERIES = (("Pine", "UR275", "KH0514", 6), ("Reed", "UR267B", "KH0504", 0),
          ("Elm", "UR268", "KH0505", 9), ("Ash", "UR267A", "KH0503", 3))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    h = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def text(node):
    return "".join(t.text or "" for t in node.findall(".//{*}t")).strip()


def doc_positions():
    require(digest(PAPER) == PAPER_SHA, "Check the 2019 supplement edition")
    with ZipFile(PAPER) as doc:
        table, = ET.fromstring(doc.read("word/document.xml")).findall(".//{*}tbl")
    rows = [r.findall("./{*}tc") for r in table.findall("./{*}tr")]
    require(len(rows) == 215 and all(len(r) == 13 for r in rows[4:]), "DOCX layout")
    names = [text(c).strip("()") for c in rows[2] if text(c).startswith("(UR")]
    require(names == [s[1] for s in sorted(SERIES, key=lambda s: s[3])], "Title order")
    out = {}
    for _, name, _, column in SERIES:
        require(text(rows[4][column]) == "element pos-n", "Wrong column")
        cells = [r[column] for r in rows[5:]]
        labels = [text(cell) for cell in cells]
        n = sum(bool(v) for v in labels)
        require(not any(labels[n:]) and all(x.isdecimal() and int(x) > 0 for x in labels[:n]),
                "Gap or invalid position")
        # Borders of the position column only. Numerical formatting is excluded.
        for cell in cells[:n]:
            for side in ["top", "bottom"]:
                edge = cell.find(".//{*}tcBorders/{*}" + side)
                require(edge is not None and edge.get("{http://schemas.openxmlformats.org/"
                                                       "wordprocessingml/2006/main}val") == "nil",
                        "Reassess horizontal borders")
        out[name] = list(map(int, labels[:n]))
    return out


def path_name(path):
    return "p" + "s".join(map(str, path))


def parse_path(s):
    require(re.fullmatch(r"p[1-9]\d*(?:s[1-9]\d*)*", s), "Bad path")
    return tuple(map(int, s[1:].split("s")))


def check(paths, spans):
    orders = defaultdict(list)
    seen = set(paths)
    require(len(seen) == len(paths), "Duplicate path")
    for p in paths:
        require(len(p) == 1 or p[:-1] in seen, "Missing parent")
        orders[p[:-1]].append(p[-1])
    for siblings in orders.values():
        require(sorted(siblings) == list(range(1, len(siblings)+1)), "Sibling ordinal gap")
    require(all(1 <= a <= b for a, b in spans) and
            [v for a, b in spans for v in range(a, b+1)] == sorted(orders[()]), "Span gap")


def read_okr(db, name, kh):
    require((name, kh) in [(s[1], s[2]) for s in SERIES], "Wrong record")
    (k,), = db.execute("""SELECT khipu_id FROM khipu_main WHERE provenance='Incahuasi'
                          AND investigator_num=? AND okr_num=?""", (name, kh))
    records = db.execute("""SELECT cord_id,cord_level,cord_ordinal,pendant_from,cluster_id,cluster_ordinal
                            FROM cord WHERE khipu_id=? ORDER BY cord_level,cord_id""", (k,))
    clusters = db.execute("""SELECT ordinal,cluster_id,beg_cord,end_cord,num_cords
                             FROM cord_cluster WHERE khipu_id=? AND cluster_level=1 ORDER BY ordinal""", (k,))
    spans, indices = [], {}
    for i, gid, a, b, n in clusters:
        require(i == len(spans)+1 and b-a+1 == n and gid not in indices, "Bad span")
        spans.append((a, b))
        indices[gid] = i
    paths = {}
    for cid, level, num, pid, gid, slot in records:
        require(cid not in paths, "Duplicate cord id")
        if level == 1:
            a, b = spans[indices[gid]-1]
            require(a <= num <= b and num-a+1 == slot, "Cluster membership conflict")
            path = (num,)
        else:
            require(pid in paths and len(paths[pid]) == level-1, "Bad parent")
            path = paths[pid] + (num,)
        paths[cid] = path
    check(list(paths.values()), spans)
    return {p: cid for cid, p in paths.items()}, spans


def read_kfg(z, name):
    require(name in {s[1] for s in SERIES}, "Wrong workbook")
    member, = (p for p in z.namelist() if p.endswith("/data/KFG_DB_Excel/" + name + ".xlsx"))
    with ZipFile(BytesIO(z.read(member))) as book:
        sheets = ET.fromstring(book.read("xl/workbook.xml")).findall(".//{*}sheet")
        require([s.get("name") for s in sheets[3:5]] == ["Clusters", "Cords"], "Unexpected workbook")
        strings = ET.fromstring(book.read("xl/sharedStrings.xml")).findall("./{*}si")

        def first_column(index):
            tree = ET.fromstring(book.read(f"xl/worksheets/sheet{index}.xml"))
            out = []
            for number, row in enumerate(tree.findall(".//{*}row"), 1):
                cell = row.find("./{*}c")
                require(cell.get("r") == f"A{number}" and cell.get("t") == "s", "Bad structural cell")
                out.append(text(strings[int(cell.findtext("./{*}v"))]))
            return out

        header, *names = first_column(5)
        require(header == "Cord_Name", "Wrong column")
        paths = [parse_path(s) for s in names]
        spans = []
        for s in first_column(4)[1:]:
            (a, b), = re.findall(r"\((\d+)(?:-(\d+))?\)", s)
            spans.append((int(a), int(b or a)))
    check(paths, spans)
    require(paths == sorted(paths), "Workbook differs from numeric path order")
    return {p: i for i, p in enumerate(paths, 2)}, spans


def build(from_catalogues=False):
    for path, expected in PINS.items():
        require(digest(path) == expected, "Check source " + path.name)
    labels = None if from_catalogues else doc_positions()
    masked, keys = {}, {}
    db = sqlite3.connect(DB.as_uri() + "?mode=ro&immutable=1", uri=True)
    try:
        with ZipFile(ZIP) as z:
            for alias, name, kh, col in SERIES:
                primary, spans = read_okr(db, name, kh)
                other, alt = read_kfg(z, name)
                # In catalogue-only mode use predicted positions and compare the entire
                # packet to the pre-existing fingerprint of the actual masked input.
                # This is a regression check, not a second extraction of the document.
                positions = (labels[name] if labels is not None else
                             [p[-1] for q in sorted(primary) for p in sorted(primary)
                              if p[:len(q)] == q])
                masked[alias] = dict(positions=positions, spans_X=spans, spans_Y=alt,
                                     tree_X=[path_name(p) for p in sorted(primary)],
                                     tree_Y=[path_name(p) for p in sorted(other)])
                keys[alias] = (name, kh, col, primary, other)
    finally:
        db.close()
    require(sha256(encode(masked)).hexdigest() == PACKET_SHA, "Masked input differs")
    return masked, keys
