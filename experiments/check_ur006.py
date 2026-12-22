"""Recount E04 directly from S01 cluster ranges and parent keys on the same object."""

import argparse
import csv
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FORECAST = ROOT / "experiments/E04-forecast.csv"
SHA = "5258adf8f06ae7be259dec6eb98319146113a0317b89eef10366330122d9be56"
FIELDS = ("pair", "direct", "loop", "first", "last", "carrier", "abstained")


def verify(path, expected):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"SHA-256 mismatch for {path.name}")


def recount():
    manifest = json.loads((ROOT / "data/manifest.json").read_text(encoding="utf-8"))
    source, = [s for s in manifest if s["source"] == "S01"]
    path = ROOT / "data/raw" / source["name"]
    verify(path, source["sha256"])
    # Use the stored cluster widths and endpoints. Count immediate links even
    # when the next singleton has no children or carries a marker code.
    sql = """
        SELECT g.num_cords, g.beg_cord, g.end_cord, p.cord_ordinal,
               p.cord_classification,
               (SELECT count(*) FROM cord child
                WHERE child.khipu_id = p.khipu_id AND child.pendant_from = p.cord_id)
        FROM khipu_main m JOIN cord_cluster g USING (khipu_id)
        LEFT JOIN cord_cluster s ON s.khipu_id = g.khipu_id AND s.cluster_level = 1
            AND s.ordinal = g.ordinal + 1 AND s.num_cords = 1
        LEFT JOIN cord p ON p.khipu_id = s.khipu_id AND p.cluster_id = s.cluster_id
            AND abs(p.cord_level) = 1
        WHERE m.okr_num = 'KH0242' AND m.investigator_num = 'UR006'
            AND g.cluster_level = 1 AND g.num_cords BETWEEN 20 AND 22
        ORDER BY g.beg_cord
    """
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        for i, (n, start, end, pos, role, count) in enumerate(db.execute(sql), 1):
            if n != end - start + 1 or pos != end + 1:
                raise ValueError(f"Check cluster range and adjacent singleton at pair {i}")
            if not count:
                print(f"Pair {i}: p{pos} class {role} has no recorded children. Abstain.")
            yield i, n, count, start, end, pos, int(not count)


def score(rows):
    with FORECAST.open(encoding="utf-8", newline="") as stream:
        reference = list(csv.DictReader(stream))
    if len(rows) != 24:
        raise ValueError(f"Expected 24 anchors, found {len(rows)}")
    hits = [0, 0, 0]
    for (i, direct, loop, *_, abstain), ref in zip(rows, reference, strict=True):
        if i != int(ref["pair"]):
            raise ValueError(f"Forecast out of order at pair {i}")
        d, f, p = (int(ref[k]) for k in ("direct", "figure_loop", "predicted_loop"))
        if abstain:
            continue
        for j, target in enumerate((p, f, 9)):
            hits[j] += (direct, loop) == (d, target)
        if (direct, loop) != (d, f):
            print(f"Pair {i} minus Figure 8: direct {direct-d:+d}, loop {loop-f:+d}")
    covered = [r for r in rows if not r[-1]]
    subtotal = sum(r[1] + r[2] for r in covered)
    print(f"Covered {len(covered)}/24 pairs, subtotal {subtotal} cords.")
    print(f"Exact pairs: forecast {hits[0]}/24, figure {hits[1]}/24, nine {hits[2]}/24.")


def compare(rows):
    with (ROOT / "reports/ur006.csv").open(encoding="utf-8-sig", newline="") as stream:
        published = sorted(tuple(int(r[k]) for k in FIELDS)
                           for r in csv.DictReader(stream) if r["source"] == "S01")
    for actual, expected in zip(published, rows, strict=True):
        if actual != expected:
            raise ValueError(f"{FIELDS}: report {actual}, S01 recount {expected}")
    print(f"Verified {len(rows)} S01 rows x {len(FIELDS)} fields.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--standalone", action="store_true", help="Skip the published CSV check")
    args = parser.parse_args()
    verify(FORECAST, SHA)
    records = list(recount())
    score(records)
    if not args.standalone:
        compare(records)
