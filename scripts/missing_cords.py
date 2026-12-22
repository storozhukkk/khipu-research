"""E03: predict absent knot references from non-primary color keys in S01."""
import argparse
from bisect import bisect_left
from contextlib import closing
from hashlib import sha256
import sqlite3

from inputs import DERIVED, RAW, ROOT, require

FORECAST = DERIVED / "missing_cords.csv"
DIGEST = ROOT / "experiments/E03-forecast.sha256"


def candidates(db):
    """Return missing color IDs and inclusive bounds of their gaps, before reveal."""
    cords = [key for key, in db.execute("SELECT cord_id FROM cord ORDER BY cord_id")]
    result = {}
    for key, in db.execute("""
        SELECT DISTINCT cord_id FROM ascher_cord_color
        WHERE pcord_flag=0 AND typeof(cord_id)='integer' ORDER BY cord_id
    """):
        i = bisect_left(cords, key)
        if i < len(cords) and cords[i] == key:
            continue
        result[key] = (cords[i-1] + 1, cords[i] - 1) if 0 < i < len(cords) else None
    return result


def serialize(predictions):
    lines = ["cord_id,first_missing,last_missing,forecast"]
    for key, gap in sorted(predictions.items()):
        lines.append(f"{key},{gap[0]},{gap[1]},hit" if gap else f"{key},,,abstain")
    return ("\n".join(lines) + "\n").encode("ascii")


def freeze(db):
    predictions = candidates(db)
    payload = serialize(predictions)
    digest = sha256(payload).hexdigest()
    if DIGEST.exists() and digest != DIGEST.read_text(encoding="ascii").strip():
        raise ValueError("Forecast differs from the preregistered digest")
    FORECAST.parent.mkdir(parents=True, exist_ok=True)
    FORECAST.write_bytes(payload)
    print(f"Candidates {len(predictions)}, issued {sum(map(bool, predictions.values()))}")
    print(digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["freeze"])
    parser.parse_args()
    require("S01")
    with closing(sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as db:
        freeze(db)
