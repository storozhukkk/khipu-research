"""E04. Recount UR006 from OKR cord links and KFG workbook paths."""
import csv
import hashlib
import io
import json
import re
import sqlite3
import zipfile
from collections import Counter
from contextlib import closing
from itertools import groupby
from operator import itemgetter

from build import DB, xlsx_rows
from inputs import RAW, ROOT, require

FORECAST = ROOT / "experiments/E04-forecast.csv"
SHA = "5258adf8f06ae7be259dec6eb98319146113a0317b89eef10366330122d9be56"


def forecasts():
    if hashlib.sha256(FORECAST.read_bytes()).hexdigest() != SHA:
        raise ValueError("Forecast differs from plan")
    with FORECAST.open(encoding="utf8", newline="") as stream:
        items = list(csv.DictReader(stream))
    direct = [int(r["direct"]) for r in items]
    return {
        "forecast": list(zip(direct, (int(r["predicted_loop"]) for r in items))),
        "figure": list(zip(direct, (int(r["figure_loop"]) for r in items))),
        "nine": [(d, 9) for d in direct],
    }


def okr(db):
    """Use individual cords, including top cords. Negative levels retain their depth."""
    rows = db.execute("""
        SELECT cord_id, abs(level), pos, pendant_from, cluster_id, termination
        FROM cords WHERE kh='KH0242' ORDER BY abs(level), pos
    """)
    paths, ends, roots = {}, {}, []
    for key, depth, pos, parent, cluster, end in rows:
        path = (pos,) if depth == 1 else paths[parent] + (pos,)
        if len(path) != depth or path in ends:
            raise ValueError(f"Ambiguous OKR path {path}")
        paths[key] = path
        ends[path] = end
        if depth == 1:
            roots.append((cluster, pos))
    groups = [[pos for _, pos in group] for _, group in groupby(roots, itemgetter(0))]
    return groups, ends


def kfg():
    """Read S02 cluster intervals and pNsNs... paths independently of OKR."""
    with zipfile.ZipFile(RAW / "kfg-2024.zip") as archive:
        name, = [n for n in archive.namelist() if n.endswith("/data/KFG_DB_Excel/UR006.xlsx")]
        data = archive.read(name)
    groups, ends = [], {}
    with zipfile.ZipFile(io.BytesIO(data)) as book:
        clusters = xlsx_rows(book, 4)
        next(clusters)
        for row in clusters:
            match = re.search(r"\((\d+)(?:-(\d+))?\)", row["A"])
            if not match:
                raise ValueError("Missing KFG cluster range")
            start, stop = match.groups()
            groups.append(list(range(int(start), int(stop or start) + 1)))
        cords = xlsx_rows(book, 5)
        next(cords)
        for row in cords:
            name = row["A"]
            if not re.fullmatch(r"p\d+(s\d+)*", name):
                raise ValueError(f"Unexpected KFG cord name {name}")
            path = tuple(map(int, name[1:].split("s")))
            if path in ends:
                raise ValueError(f"Duplicate KFG cord {name}")
            ends[path] = row.get("F") or ""
    return groups, ends


def pair_map(groups, ends):
    if [p for group in groups for p in group] != sorted(k[0] for k in ends if len(k) == 1):
        raise ValueError("Clusters do not partition root positions in order")
    if any(path[:-1] not in ends for path in ends if len(path) > 1):
        raise ValueError("Missing parent")
    children = Counter(path[0] for path in ends if len(path) == 2)
    below = Counter(path[0] for path in ends if len(path) > 2)
    damaged = {path for path, end in ends.items() if end in ("B", "C")}
    damaged_children = Counter(k[0] for k in damaged if len(k) == 2)
    rows, used = [], set()
    for i, direct in enumerate(groups):
        if not 20 <= len(direct) <= 22:
            continue
        used.add(i)
        # The next singleton may be a marker. Preserve its literal child
        # count and score a missing carrier as an abstention.
        if i + 1 >= len(groups) or len(groups[i + 1]) != 1:
            raise ValueError("Expected an adjacent singleton in this snapshot")
        pos, = groups[i + 1]
        if children[pos]:
            used.add(i + 1)
        # Post-score diagnostic only. Step over one childless singleton.
        alt = pos
        if not children[pos] and i + 2 < len(groups) and len(groups[i + 2]) == 1:
            alt, = groups[i + 2]
        rows.append(dict(pair=len(rows) + 1, group=i + 1, first=direct[0], last=direct[-1],
                         direct=len(direct), carrier=pos, loop=children[pos],
                         abstained=int(not children[pos]), deeper=below[pos],
                         direct_bc=sum((p,) in damaged for p in direct),
                         loop_bc=damaged_children[pos], post_carrier=alt,
                         post_loop=children[alt], post_deeper=below[alt],
                         post_loop_bc=damaged_children[alt]))
    extras = {i + 1: [g[0], g[-1], sum(children[p] for p in g)]
              for i, g in enumerate(groups) if i not in used}
    return rows, extras


def scores(rows, targets, post=False):
    """Shift the observed loop bundles, including the missing slot, as a unit."""
    if len(rows) != 24:
        raise ValueError("Expected 24 direct groups")
    prefix = "post_" if post else ""
    loops = [r[prefix + "loop"] for r in rows]
    direct = [r["direct"] for r in rows]
    pairs = list(zip(direct, loops))
    covered = [(d, n) for d, n in pairs if n]

    def hits(actual, reference):
        return sum(a == b for a, b in zip(actual, reference, strict=True))

    rotations = {name: [hits(zip(direct, loops[k:] + loops[:k]), target) for k in range(24)]
                 for name, target in targets.items()}
    blocks = [pairs[k:k + 6] for k in range(0, 24, 6)]
    block_hits = {name: [hits(block, target[k*6:k*6 + 6]) for k, block in enumerate(blocks)]
                  for name, target in targets.items()}
    variants = {
        "direct": [(d, 0) for d in direct],
        "level_one": [(d, 1) for d in direct],
        "immediate": pairs,
        "all_descendants": [(d, n + r[prefix + "deeper"]) for (d, n), r in zip(pairs, rows)],
        "without_bc": [(d - r["direct_bc"], n - r[prefix + "loop_bc"])
                       for (d, n), r in zip(pairs, rows)],
    }
    return {
        "covered": len(covered),
        "covered_subtotal": sum(map(sum, covered)),
        "direct": sum(direct),
        "children": sum(loops),
        "observed_block_subtotals": [sum(map(sum, block)) for block in blocks],
        "block_hits": block_hits,
        "hits_omitting_each_block": {k: [sum(v) - h for h in v] for k, v in block_hits.items()},
        "rotation_hits": rotations,
        "offsets_at_least_identity": {k: sum(n >= v[0] for n in v) for k, v in rotations.items()},
        "rules": {k: dict(recorded=sum(map(sum, v)), figure_hits=hits(v, targets["figure"]))
                  for k, v in variants.items()},
    }


def inventory(rows, ends, db):
    """Account for all paths, using the exploratory carrier assignment."""
    by_role = {"direct": [0, 0, 0], "carrier": [0, 0, 0], "other": [0, 0, 0]}
    direct = {p for r in rows for p in range(r["first"], r["last"] + 1)}
    carriers = {r["post_carrier"] for r in rows}
    for path in ends:
        role = "direct" if path[0] in direct else "carrier" if path[0] in carriers else "other"
        by_role[role][len(path) - 1] += 1
    missing, zeros, unknown = db.execute("""
        SELECT sum(n_knots=0), sum(zero_knots>0), sum(n_knots>0 AND raw_sum IS NULL)
        FROM cords WHERE kh='KH0242'
    """).fetchone()
    return dict(post_roots_by_depth=by_role, terminations=dict(sorted(Counter(ends.values()).items())),
                no_knot_rows=missing, cords_with_zero_knot=zeros, missing_sum_with_knots=unknown)


def run():
    require("S01", "S02")
    targets = forecasts()
    records = []
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("SELECT alias FROM objects WHERE kh='KH0242'").fetchone() != ("UR006",):
            raise ValueError("Unexpected OKR alias")
        s01, s02 = okr(db), kfg()
        if s01 != s02:
            raise ValueError("Recheck source boundaries, paths and terminations separately")
        rows, extras = pair_map(*s01)
        records.extend(dict(source="S01", **r) for r in rows)
        workbook_rows, _ = pair_map(*s02)
        records.extend(dict(source="S02", **r) for r in workbook_rows)
        audit = inventory(rows, s01[1], db)
    return records, dict(strict=scores(rows, targets), post_skip=scores(rows, targets, True),
                         outside_strict_pairs=extras, inventory=audit)


if __name__ == "__main__":
    records, results = run()
    with (ROOT / "reports/ur006.csv").open("w", encoding="utf8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    # Keep each vector of offsets on one line.
    report = json.dumps(results, indent=2)
    report = re.sub(r"\[[\d,\s]+\]", lambda m: json.dumps(json.loads(m[0])), report)
    (ROOT / "reports/ur006.json").write_text(report + "\n", encoding="utf8", newline="\n")
    for name in ("strict", "post_skip"):
        s = results[name]
        print(name, "covered", s["covered"], "subtotal", s["covered_subtotal"],
              "hits", {k: v[0] for k, v in s["rotation_hits"].items()})
