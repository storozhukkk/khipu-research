"""Check the archived decisions and reconstruct the marked spans before reading amounts."""

from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import csv
import io
import json
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "docs" / "inkawasi" / "arithmetic"
STRUCTURE = ROOT / "dist" / "inkawasi-structure"
TABLES = ("rows.csv", "cords.csv", "clusters.csv", "blocks.csv")
PAPER = ROOT / "data" / "raw" / "S1045663518000640sup001.docx"
SERIES = {"UR267B": (0, 10), "UR267A": (3, 15), "UR275": (6, 47), "UR268": (9, 208)}
HELD = {("UR267B", 11), ("UR268", 18)}
LAYOUT = "8072e73703aadc703d623c128b43fe85ecbccb819b70eb7ee378183d74aa79ac"


def need(ok, why):
    if not ok:
        raise ValueError(why)


def check_digest(data, expected, name):
    need(sha256(data).hexdigest() == expected, "Input drift: " + name)


def lock(name, expected):
    # Git uses LF. The two original JSON records were written with CRLF.
    data = (BASE / name).read_text(encoding="utf-8").replace("\n", "\r\n").encode()
    check_digest(data, expected, name)
    return json.loads(data)["sha256"]


def verify_frozen_inputs():
    """Check the public files even on machines without the publisher's document."""
    layout = lock("layout.lock.json", LAYOUT)
    protocol = lock("protocol.lock.json", layout["protocol.lock.json"])
    for name, digest in (("protocol.md", protocol), ("segments.md", layout)):
        check_digest((BASE / name).read_bytes(), digest[name], name)
    # The historical boundaries.py hash identifies the original local program.
    # Check this port against its two independently pinned layout outputs below.
    return protocol, layout


def verify_structure(protocol, directory=STRUCTURE):
    """Require all four local tables for replay, including the two provenance checks."""
    missing = [name for name in TABLES if not (directory / name).is_file()]
    need(not missing, "Missing structural export in dist/inkawasi-structure: " + ", ".join(missing))
    for name in TABLES:
        check_digest((directory / name).read_bytes(), protocol["../structure/" + name], name)


def readcsv(name, directory=BASE):
    with (directory / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def as_csv(rows):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def text(c):
    return "".join(e.text or "" for e in c.findall(".//{*}t")).strip()


def fill(c):
    (el,) = c.findall("./{*}tcPr/{*}shd")
    return el.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}fill")


def inputs(document=PAPER):
    protocol, layout = verify_frozen_inputs()
    data = document.read_bytes()
    check_digest(data, protocol["../" + PAPER.name], PAPER.name)
    verify_structure(protocol)
    with ZipFile(io.BytesIO(data)) as book:
        (table,) = ET.fromstring(book.read("word/document.xml")).findall(".//{*}tbl")
    rows = [r.findall("./{*}tc") for r in table.findall("./{*}tr")]
    need(len(rows) == 215 and all(len(r) == 13 for r in rows[4:]), "Changed table")
    need([text(r[-1]) for r in rows[2:5]] == ["LARGE #", "FIXED VALUE", "ADDNL #S"], "Key")
    lookup = dict(zip([fill(row[-1]) for row in rows[2:5]], "AF.", strict=True))
    lookup["AEAAAA"] = "g"
    ordered = defaultdict(list)
    for r in readcsv("rows.csv", STRUCTURE):
        s = r["series"]
        j, _ = SERIES[s]
        i = int(r["row"])
        need(i == len(ordered[s]) + 1 and i + 5 == int(r["docx_row"]), "Row drift")
        cells = rows[i + 4]
        need(int(r["docx_position_column"]) == j + 1 and r["ordinal"] == text(cells[j]), "Position")
        ordered[s].append(dict(r, role=lookup[fill(cells[j + 1])], mark=bool(text(cells[j + 2]))))
    need(set(ordered) == set(SERIES) and sum(map(len, ordered.values())) == 606, "Coverage")
    spans, roles = layouts(ordered)
    for name, entries in (("author_spans.csv", spans), ("roles.csv", roles)):
        check_digest(as_csv(entries), layout[name], name)
    return ordered, rows, spans


def partition(codes, marks):
    starts = [i for i, role in enumerate(codes) if role == "A"]
    for a, stop in zip(starts, starts[1:] + [len(codes)], strict=True):
        close = next((i for i in range(a, stop) if marks[i]), None)
        yield a, (stop if close is None else close + 1), close is not None


def layouts(grouped):
    author, layout = [], []
    for name in SERIES:
        seq = grouped[name]
        codes, marks = [r["role"] for r in seq], [r["mark"] for r in seq]
        owned = {}
        for k, (a, b, closed) in enumerate(partition(codes, marks), 1):
            window = seq[a:b]
            ids = sorted({int(r["cluster"]) for r in window})
            author.append(
                dict(
                    series=name,
                    proposal=k,
                    first=a + 1,
                    last=b,
                    closed=int(closed),
                    roles="".join(codes[a:b]),
                    clusters=" ".join(map(str, ids)),
                    held=int(any((name, g) in HELD for g in ids)),
                )
            )
            for i in range(a, b):
                need(i not in owned, "Overlapping proposals")
                owned[i] = k
        for i, r in enumerate(seq):
            layout.append(
                dict(
                    series=name,
                    row=i + 1,
                    cluster=r["cluster"],
                    role=codes[i],
                    sum_mark=int(marks[i]),
                    proposal=owned.get(i, ""),
                )
            )
    return author, layout
