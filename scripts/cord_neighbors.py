"""E10. Freeze neighboring-object forecasts without looking up color object keys."""
import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
import json
import sqlite3

from inputs import DERIVED, RAW, ROOT, require

FORECAST = DERIVED / "cord_neighbors.csv"
DIGEST = ROOT / "experiments/E10-forecast.sha256"


def predict(db):
    cords = dict(db.execute("SELECT cord_id, khipu_id FROM cord ORDER BY cord_id"))
    keys = list(cords)
    colors = db.execute("SELECT DISTINCT cord_id FROM ascher_cord_color WHERE pcord_flag=0")
    knots = db.execute("SELECT DISTINCT cord_id FROM knot")
    for kind, rows in (("color", colors), ("knot", knots)):
        for key in sorted({v for v, in rows} - cords.keys()):
            i = bisect_left(keys, key)
            lo = keys[i - 1] if i else None
            hi = keys[i] if i < len(keys) else None
            nearest = lo if hi is None or (lo is not None and key - lo <= hi - key) else hi
            agree = cords.get(lo) if cords.get(lo) == cords.get(hi) else None
            yield kind, key, lo, hi, cords.get(nearest), agree


def encode(rows):
    header = "source,cord_id,below,above,nearest,agreement\n"
    return (header + "".join(",".join("" if v is None else str(v) for v in row) + "\n"
                             for row in rows)).encode("ascii")


def freeze(db):
    data = encode(predict(db))
    digest = sha256(data).hexdigest()
    if DIGEST.exists() and DIGEST.read_text(encoding="ascii").strip() != digest:
        raise ValueError("E10 forecast changed")
    DERIVED.mkdir(parents=True, exist_ok=True)
    FORECAST.write_bytes(data)
    print(digest)


def performance(rows):
    """Each row holds the recorded key, nearest prediction and agreement prediction."""
    result = {"total": len(rows)}
    for i, name in ((1, "nearest"), (2, "agreement")):
        issued = sum(r[i] is not None for r in rows)
        hits = sum(r[i] is not None and r[i] == r[0] for r in rows)
        result[name] = dict(issued=issued, correct=hits, errors=issued - hits,
                            abstained=len(rows) - issued)
    issued, hits = result["agreement"]["issued"], result["agreement"]["correct"]
    result["passed"] = issued > 0 and 2 * issued >= len(rows) and 10 * hits >= 9 * issued
    return result


def score(db, payload, digest):
    predictions = list(predict(db))
    if sha256(payload).hexdigest() != digest or payload != encode(predictions):
        raise ValueError("Check E10 predictions before opening color object keys")
    objects = {oid: (kh, int(archive or 0)) for oid, kh, archive in db.execute(
        "SELECT khipu_id, okr_num, archive_num FROM khipu_main")}
    labels = defaultdict(set)
    for key, obj in db.execute("SELECT cord_id, khipu_id FROM ascher_cord_color WHERE pcord_flag=0"):
        labels[key].add(obj)

    colors, knots = {}, {}
    groups = {field: {} for field in ("object", "archive", "gap")}
    for kind, key, lo, hi, nearest, agree in predictions:
        if kind == "knot":
            knots[key] = agree
            continue
        true = next(iter(labels[key])) if len(labels[key]) == 1 else None
        colors[key] = (true, nearest, agree)
        groups["object"][key] = true
        groups["archive"][key] = objects.get(true, (None, 0))[1]
        groups["gap"][key] = (lo, hi)

    sensitivity = {}
    for field, values in groups.items():
        counts = Counter(values.values())
        def rank(key):
            parts = key if isinstance(key, tuple) else (key,)
            return -counts[key], tuple(-1 if v is None else v for v in parts)
        largest = min(counts, key=rank)
        keep = [r for k, r in colors.items() if values[k] != largest]
        sensitivity[field] = dict(removed=largest, **performance(keep))

    candidates = Counter(obj for obj in knots.values() if obj is not None)
    issued_objects = {obj for _, _, obj in colors.values() if obj is not None}
    return dict(
        forecast_sha256=digest, colors=performance(list(colors.values())), drop=sensitivity,
        unlabelled=sum(t is None for t, _, _ in colors.values()),
        missing_object=sum(t is not None and t not in objects for t, _, _ in colors.values()),
        color_objects=len(issued_objects),
        knots=dict(total=len(knots), issued=sum(candidates.values()),
                   abstained=len(knots) - sum(candidates.values()),
                   overlap_objects=len(issued_objects & candidates.keys()),
                   leads={objects[k][0]: n for k, n in candidates.items()}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["freeze", "score"])
    args = parser.parse_args()
    require("S01")
    with closing(sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as db:
        if args.mode == "freeze":
            freeze(db)
        else:
            data = score(db, FORECAST.read_bytes(), DIGEST.read_text(encoding="ascii").strip())
            (ROOT / "reports/cord_neighbors.json").write_text(
                json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n")
            print("E10:", data["colors"], data["knots"])
