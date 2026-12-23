"""E10. Freeze neighboring-object forecasts without looking up color object keys."""
import argparse
from bisect import bisect_left
from contextlib import closing
from hashlib import sha256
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["freeze"])
    parser.parse_args()
    require("S01")
    with closing(sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as db:
        freeze(db)
