"""Check E03 directly in S01. This recount uses the same observations."""

import json
import sqlite3
import sys
from collections import Counter
from contextlib import closing
from fractions import Fraction
from itertools import groupby
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from inputs import RAW, require


# Stack references before grouping to avoid multiplying repeated source rows.
# Find each absent ID's two neighbors directly in the original primary key.
QUERY = """
    WITH refs(id, color, knot_row) AS (
        SELECT cord_id, 1, 0 FROM ascher_cord_color WHERE pcord_flag = 0
        UNION ALL
        SELECT cord_id, 0, 1 FROM knot
    )
    SELECT (SELECT max(cord_id) FROM cord WHERE cord_id < r.id),
           (SELECT min(cord_id) FROM cord WHERE cord_id > r.id),
           r.id, sum(color), sum(knot_row)
    FROM refs r
    WHERE typeof(r.id) = 'integer'
      AND NOT EXISTS (SELECT 1 FROM cord WHERE cord_id = r.id)
    GROUP BY r.id ORDER BY r.id
"""


def rotations(width, colors, knots):
    """Count matches at each shift by sliding across two copies of the mask."""
    if not knots:
        return Counter({0: width})
    doubled = colors | (colors << width)
    return Counter(((doubled >> shift) & knots).bit_count() for shift in range(width))


def recount(db):
    rows = list(db.execute(QUERY))
    shared = [row for row in rows if row[3] and row[4]]
    counts = {"shared_ids": len(shared), "issued": 0, "hits": 0}
    for name, index in (("color", 3), ("knot", 4)):
        counts[f"missing_{name}_ids"] = sum(row[index] > 0 for row in rows)
        counts[f"missing_{name}_rows"] = sum(row[index] for row in rows)
        counts[f"shared_{name}_rows"] = sum(row[index] for row in shared)

    expected = Fraction()
    weights = [1]
    for (left, right), gap in groupby(rows, key=lambda row: row[:2]):
        if left is None or right is None:
            continue
        width = right - left - 1
        colors = knots = 0
        for _, _, ident, n_colors, n_knots in gap:
            bit = 1 << (ident - left - 1)
            if n_colors:
                colors |= bit
            if n_knots:
                knots |= bit
        if not colors:
            continue
        counts["issued"] += colors.bit_count()
        counts["hits"] += (colors & knots).bit_count()
        expected += Fraction(colors.bit_count() * knots.bit_count(), width)

        # Multiply count polynomials. The exponent is the combined hit count.
        hist = rotations(width, colors, knots)
        product = [0] * (len(weights) + max(hist))
        for hits, ways in enumerate(weights):
            for extra, shifts in hist.items():
                product[hits + extra] += ways * shifts
        weights = product
    return counts, str(expected), {str(i): n for i, n in enumerate(weights) if n}


def main():
    require("S01")
    with closing(sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as db:
        counts, expected, weights = recount(db)
    report = json.loads((ROOT / "reports/missing_cords.json").read_text(encoding="utf8"))
    for section, values in (("counts", counts),
                            ("primary", {"expected_hits": expected, "weights": weights})):
        for field, value in values.items():
            actual = report[section][field]
            if actual != value:
                raise ValueError(f"{section}.{field}: report {actual}, source {value}")
    print(f"Verified {counts['missing_color_ids']} color IDs, {counts['missing_knot_ids']} "
          f"knot IDs, {counts['shared_ids']} shared IDs and their row counts.")
    print(f"Verified {counts['hits']}/{counts['issued']} hits, expected {expected} "
          "and the exact rotation distribution.")


if __name__ == "__main__":
    main()
