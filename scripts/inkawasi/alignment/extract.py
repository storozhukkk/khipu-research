"""Read only four public structures and produce a value-free input for the matcher."""

from collections import defaultdict
import csv
from io import BytesIO, StringIO
import json
import re
import sqlite3
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from scripts.inputs import RAW

ROSTER = {
    "L1": ("UR267A", "KH0503", 44, 58),
    "R1": ("UR255", "KH0491", 50, 65),
    "L2": ("UR267B", "KH0504", 86, 100),
    "R2": ("UR256", "KH0492", 104, 118),
}


def require(test, message):
    if not test:
        raise ValueError(message)


def encode(obj):
    return (json.dumps(obj, indent=2) + "\n").encode()


def tocsv(rows):
    buf = StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode()


def db_record(db, label):
    ur, kh, _, _ = ROSTER[label]
    ((kid,),) = db.execute(
        """SELECT khipu_id FROM khipu_main WHERE provenance='Incahuasi'
                             AND investigator_num=? AND okr_num=?""",
        (ur, kh),
    )
    ((head, tail),) = db.execute(
        "SELECT beginning,termination FROM primary_cord WHERE khipu_id=?", (kid,)
    )
    groups, by_id = [], {}
    for ordinal, group, a, b, n, start, end, space, kind in db.execute(
        """
        SELECT ordinal,cluster_id,beg_cord,end_cord,num_cords,start_position,end_position,
               spacing,grouping_class FROM cord_cluster
        WHERE khipu_id=? AND cluster_level=1 ORDER BY ordinal""",
        (kid,),
    ):
        require(ordinal == len(groups) + 1 and group not in by_id, "Cluster ordinal")
        require((kind == "K" and n == 0) or (n > 0 and b - a + 1 == n), "Cluster size")
        require(abs(start + space - end) < 1e-6, "Unexpected interval convention")
        by_id[group] = ordinal
        groups.append(
            dict(
                ordinal=ordinal,
                first=a,
                last=b,
                n=n,
                start=start,
                end=end,
                spacing=space,
                kind=kind or "ordinary",
            )
        )
    colors = {}
    for cid, code in db.execute(
        """SELECT cord_id,full_color FROM ascher_cord_color
                                 WHERE khipu_id=? AND pcord_flag=0""",
        (kid,),
    ):
        require(cid not in colors, "Multiple colour readings")
        colors[cid] = code
    paths, roots, seen = {}, {}, set()
    for cid, level, j, parent, group, slot, face, twist, tip in db.execute(
        """
        SELECT cord_id,cord_level,cord_ordinal,pendant_from,cluster_id,cluster_ordinal,
               attachment_type,twist,termination FROM cord
        WHERE khipu_id=? ORDER BY cord_level,cord_id""",
        (kid,),
    ):
        if level == 1:
            g = groups[by_id[group] - 1]
            require(g["n"] and g["first"] <= j <= g["last"] and j - g["first"] + 1 == slot, "Slot")
            p = (j,)
            roots[j] = (face, colors.get(cid), twist, tip)
        else:
            p = paths[parent] + (j,)
        require(len(p) == level and p not in seen and cid not in paths, "Path conflict")
        paths[cid] = p
        seen.add(p)
    validate(seen, [(g["first"], g["last"]) for g in groups if g["n"]])
    return groups, seen, roots, head, tail


def validate(paths, spans):
    children = defaultdict(list)
    for p in paths:
        require(len(p) == 1 or p[:-1] in paths, "Orphan subsidiary")
        children[p[:-1]].append(p[-1])
    for js in children.values():
        require(sorted(js) == list(range(1, len(js) + 1)), "Child order")
    require([k for a, b in spans for k in range(a, b + 1)] == sorted(children[()]), "Root coverage")


def workbook(z, label):
    ur = ROSTER[label][0]
    (member,) = [x for x in z.namelist() if x.endswith("/data/KFG_DB_Excel/" + ur + ".xlsx")]
    groups, paths, roots = {}, {}, {}
    with ZipFile(BytesIO(z.read(member))) as book:
        tabs = ET.fromstring(book.read("xl/workbook.xml")).findall(".//{*}sheet")
        require([t.get("name") for t in tabs[3:5]] == ["Clusters", "Cords"], "Workbook tabs")
        shared = ET.fromstring(book.read("xl/sharedStrings.xml")).findall("./{*}si")

        def selected(sheet, columns):
            # Resolve shared strings only for the structural allowlist.
            with book.open(f"xl/worksheets/sheet{sheet}.xml") as handle:
                for _, row in ET.iterparse(handle):
                    if not row.tag.endswith("}row"):
                        continue
                    fields = {}
                    for cell in row.findall("./{*}c"):
                        col = cell.get("r").rstrip("0123456789")
                        if col not in columns:
                            continue
                        require(cell.get("t") == "s", "Structural string expected")
                        node = shared[int(cell.findtext("./{*}v"))]
                        fields[col] = "".join(t.text or "" for t in node.findall(".//{*}t")).strip()
                    yield int(row.get("r")), fields
                    row.clear()

        for rid, fields in selected(4, {"A"}):
            v = fields["A"]
            if rid == 1:
                require(v == "!-- Pendant Data", "Cluster header")
                continue
            pos = float(re.match(r"([\d.]+)cm", v)[1])
            ((a, b),) = re.findall(r"\((\d+)(?:-(\d+))?\)", v)
            require(pos not in groups, "Ambiguous coordinate")
            groups[pos] = (int(a), int(b or a), rid)
        for rid, fields in selected(5, {"A", "C", "H"}):
            if rid == 1:
                require(
                    fields == {"A": "Cord_Name", "C": "Attachment", "H": "Color"},
                    "Incorrect columns",
                )
                continue
            name = fields["A"]
            require(re.fullmatch(r"p\d+(s\d+)*", name), "Path encoding")
            p = tuple(map(int, name[1:].split("s")))
            require(p not in paths, "Duplicate workbook path")
            paths[p] = rid
            if len(p) == 1:
                roots[p[0]] = (fields.get("C"), fields.get("H"))
    validate(paths, [(a, b) for a, b, _ in groups.values()])
    return groups, paths, roots


def forest(paths, a, b):
    children = defaultdict(list)
    for p in sorted(paths):
        children[p[:-1]].append(p)

    def visit(p):
        return "(" + "".join(visit(x) for x in children[p]) + ")"

    return [visit((j,)) for j in range(a, b + 1)]


def span_paths(paths, a, b):
    return {p for p in paths if a <= p[0] <= b}


def pstr(p):
    return "p" + "s".join(map(str, p))


def overlap(a, b, i, j):
    return a <= j and b >= i


def gather():
    """Extract structural projections after replay has verified both input files."""
    masked, cross, summary, path_map = {}, [], {}, []
    db = sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro&immutable=1", uri=True)
    db.execute("PRAGMA query_only=ON")
    try:
        with ZipFile(RAW / "kfg-2024.zip") as z:
            for label, (ur, kh, i, j) in ROSTER.items():
                groups, paths, roots, head, tail = db_record(db, label)
                wg, wp, wr = workbook(z, label)
                # The zero-root landmark has no workbook counterpart.
                # Start coordinates identify clusters only within the same object.
                starts = [g["start"] for g in groups if g["n"]]
                require(
                    len(starts) == len(wg) and set(starts) == set(wg),
                    "Check longitudinal crosswalk",
                )
                summary[label] = dict(
                    record=ur,
                    kh=kh,
                    beginning=head,
                    termination=tail,
                    okr_roots=len(roots),
                    kfg_roots=len(wr),
                    okr_children=len(paths) - len(roots),
                    kfg_children=len(wp) - len(wr),
                    okr_clusters=len(groups),
                    kfg_clusters=len(wg),
                    root_faces=sorted({v[0] for v in roots.values()}),
                    root_twist=sorted({v[2] for v in roots.values()}),
                )
                masked[label] = []
                for k, g in enumerate(groups):
                    a, b, n = g["first"], g["last"], g["n"]
                    x, y, rid = wg[g["start"]] if n else (None, None, None)
                    pp = span_paths(paths, a, b) if n else set()
                    qq = span_paths(wp, x, y) if n else set()
                    ok = bool(n) and (x, y) == (a, b)
                    agree = ok and pp == qq
                    area = range(a, b + 1) if n else []
                    left = g["start"] - groups[k - 1]["end"] if k else None
                    right = groups[k + 1]["start"] - g["end"] if k + 1 < len(groups) else None
                    # Test measured intervals and the alternative spacing interpretation separately.
                    geom = all(d is None or d > 0 for d in (left, right))
                    space_ok = (not k or groups[k - 1]["spacing"] > 0) and (
                        right is None or g["spacing"] > 0
                    )
                    codes = [roots[v][1] for v in area]
                    color_ok = ok and all(roots[v][1] and roots[v][1] == wr[v][1] for v in area)
                    face_ok = ok and all(roots[v][0] == wr[v][0] for v in area)
                    shape = forest(pp, a, b) if n else []
                    window = overlap(a, b, i, j)
                    enlarged = overlap(a, b, 47, 73) if label == "R1" else window
                    entry = dict(
                        id=k + 1,
                        ordinary=g["kind"] == "ordinary",
                        same_span=ok,
                        same_tree=agree,
                        shape=shape,
                        colors=codes if color_ok else None,
                        edges=geom,
                        spacing=space_ok,
                        window=window,
                        expanded=enlarged,
                    )
                    masked[label].append(entry)
                    cross.append(
                        dict(
                            side=label,
                            ur=ur,
                            kh=kh,
                            **g,
                            worksheet_cluster_row=rid,
                            workbook_first=x,
                            workbook_last=y,
                            same_span=ok,
                            same_tree=agree,
                            root_faces_agree=face_ok,
                            root_colors_agree=color_ok,
                            left_interval=left,
                            right_interval=right,
                            separated=geom,
                            spacing_pass=space_ok,
                            window=window,
                            expanded=enlarged,
                            okr_tree=" ".join(shape),
                            kfg_tree=" ".join(forest(qq, x, y)) if n else "",
                            broken_roots=sum(roots[v][3] == "B" for v in area),
                        )
                    )
                    for p in sorted(pp | qq):
                        root = len(p) == 1
                        path_map.append(
                            dict(
                                side=label,
                                cluster=k + 1,
                                same_span=ok,
                                same_tree=agree,
                                path=pstr(p),
                                okr=p in pp,
                                kfg_cords_row=wp[p] if p in qq else None,
                                okr_face=roots[p[0]][0] if root and p in pp else None,
                                kfg_face=wr[p[0]][0] if root and p in qq else None,
                                okr_pigment=roots[p[0]][1] if root and p in pp else None,
                                kfg_pigment=wr[p[0]][1] if root and p in qq else None,
                            )
                        )
    finally:
        db.close()
    return {
        "structure.json": encode(masked),
        "records.json": encode(summary),
        "groups.csv": tocsv(cross),
        "paths.csv": tocsv(path_map),
    }
