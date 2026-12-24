"""Verify E25 from individual S02 cords, publication checksums and integer overlap."""
from contextlib import closing
from hashlib import sha256
from itertools import groupby, permutations
import json
from math import gcd, lcm
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from lluta_differences import DELTAS

# SHA-256 of str(list of seven lists of ten integers), ASCII, no trailing LF.
# From two text renderings of Thompson, pp. 97вЂ“98, before the S02 comparison.
PRINT = {
    "7A": "91d508966fd55e90523ecbbe4910a0af784c56e9b61d0f2f24f854b690ab4e79",
    "7B": "0c7a35f94b8ec1223a849fd28e2f15432f49f34f64dcbfd34c9ebac0cd9d5f5a",
    "8A": "d6118db11973a75d611a48aedeb68d22745e75150cb7b1ac7285994355a64c33",
    "8B": "9605b45cab5c75fb827877cbeabd49140dbe8e164056a929add4093a79be9e9f",
}


def check(actual, expected, label):
    if actual != expected:
        raise ValueError(f"E25 discrepancy in {label}")


def recount(db, book):
    records = db.execute("""
        SELECT name, color, termination, knots, value FROM kfg
        WHERE edition = '2024' AND book = ? ORDER BY sheet_row
    """, (book,)).fetchall()
    colors = {int(n[1:]): color for n, color, *_ in records if "s" not in n}
    if book == "AS069":
        # White runs independently locate pendants, except pink p862 inside
        # a cluster and white p1327 between two clusters (worksheet 4).
        clusters = []
        for pendant, part in groupby(colors, lambda i: (colors[i] == "W" and i != 1327) or i == 862):
            if pendant:
                chunk = list(part)
                if len(chunk) > 7:
                    split = {12: 6, 13: 6, 14: 7}[len(chunk)]
                    clusters.append(chunk[:split])
                    chunk = chunk[split:]
                clusters.append(chunk)
        sizes = [18, 10, 22, 21, 23, 24, 25, 23, 24, 25]
        check(len(clusters), sum(sizes), "cluster count")
        columns = [c for c, n in enumerate(sizes) for _ in range(n)]
        slots = {p: (r, c) for c, cluster in zip(columns, clusters) for r, p in enumerate(cluster)}
    else:
        sizes = [1] * 7
        markers = [p for p, color in colors.items() if color.startswith("SR(")]
        slots = {p: (r, p-m-1) for r, m in enumerate(markers) for p in range(m+1, m+11)}

    result = [[0 for _ in range(10)] for _ in range(7)]
    included = []
    for name, _, end, knots, value in records:
        parent = int(name[1:].partition("s")[0])
        if parent in slots:
            i, j = slots[parent]
            result[i][j] += value
            included.append((name, end, knots, value))
            check(knots is None, value == 0, name)
    return result, {
        "clusters": sizes, "pendants": len(slots), "included": len(included),
        "excluded": len(records) - len(included),
        "blank_knots": sum(k is None for _, _, k, _ in included),
        "numeric_zeros": sum(v == 0 for *_, v in included),
        "broken": [n for n, end, *_ in included if end == "B"],
        "value_sum": sum(v for *_, v in included),
    }


def recover(raw, side):
    tables = {"7": [row[:] for row in raw], "8": [row[:] for row in raw]}
    for (r, c), (da, db, change_a, change_b) in DELTAS.items():
        base, change = (da, change_a) if side == "A" else (db, change_b)
        tables["7"][r-1][c-1] += base
        tables["8"][r-1][c-1] += base + change
    for n, matrix in tables.items():
        check(sha256(str(matrix).encode("ascii")).hexdigest(), PRINT[n+side], "Table " + n+side)
    return tables


def reduced(v, total):
    d = gcd(v, total)
    return str(v // d) if d == total else f"{v//d}/{total//d}"


def verify_scores(a, b, result):
    # Expand all rows onto the same integer scale. TV = 1 - common mass.
    unit = lcm(*map(sum, a+b))

    def expand(row):
        return [v * (unit // sum(row)) for v in row]

    x, y = list(map(expand, a)), list(map(expand, b))

    def loss(u, v):
        return sum(u) - sum(map(min, u, v))

    def number(n, d):
        return round(n / d, 10)

    def compare(indices):
        donors = len(indices)-1
        denominator = unit * donors
        columns = {"paired": [], "target": [], "source": []}
        for i in indices:
            columns["paired"].append(donors * loss(x[i], y[i]))
            scaled = [val * donors for val in y[i]]
            for label, matrix in (("source", x), ("target", y)):
                pooled = [sum(row[j] for k, row in enumerate(matrix) if k in indices and k != i)
                          for j in range(10)]
                columns[label].append(loss(scaled, pooled))
        if len(indices) == 6:
            for i in indices:
                check(result["rows"][i], {k: number(v[i], denominator) for k, v in columns.items()},
                      f"row {i+1} losses")
        totals = {k: sum(v) for k, v in columns.items()}
        totals["gain"] = min(totals["source"], totals["target"]) - totals["paired"]
        return {k: number(v, denominator * len(indices)) for k, v in totals.items()}

    full = compare(range(6))
    check(result["mean"], full, "mean errors and gain")
    omissions = []
    for i in range(6):
        row = compare(set(range(6)) - {i})
        omissions.append({"omitted": i+1, **row})
    check(result["omissions"], omissions, "refitted baselines")
    observed = sum(map(loss, x[:6], y[:6]))
    costs = sorted(sum(map(loss, x[:6], order)) for order in permutations(y[:6]))
    start, ties = costs.index(observed), costs.count(observed)
    check(result["orders"], {"count": len(costs), "better": start, "tied": ties,
                             "first_rank": start+1, "last_rank": start+ties}, "order ranks")
    check(result["row_seven"], {
        "source_nonzero_columns": [i for i, v in enumerate(a[-1], 1) if v],
        "target_nonzero_columns": [i for i, v in enumerate(b[-1], 1) if v],
        "paired": number(loss(x[6], y[6]), unit),
    }, "sparse seventh row")
    return full["gain"] >= 0.05, min(row["gain"] for row in omissions) > 0


def main():
    report = json.loads((ROOT / "reports/lluta.json").read_bytes())
    path = ROOT / "data/derived/corpus.sqlite"
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        raw_a, audit_a = recount(db, "AS069")
        raw_b, audit_b = recount(db, "KH0083")
    check(report["s02"], {"AS069": audit_a, "KH0083": audit_b}, "workbook exclusions")
    a, b = recover(raw_a, "A"), recover(raw_b, "B")
    forecast = "".join(",".join(reduced(v, sum(row)) for v in row) + "\n"
                       for matrix in a.values() for row in matrix)
    digest = sha256(forecast.encode("ascii")).hexdigest()
    check(digest, (ROOT / "experiments/E25-forecast.sha256").read_text().strip(), "forecast")
    check(digest, report["forecast_sha256"], "reported forecast")
    large, stable = verify_scores(a["7"], b["7"], report["primary"])
    verify_scores(a["8"], b["8"], report["sensitivity"])
    check((report["minimum_met"], report["stable"]), (large, stable), "criteria")
    check(report["outcome"], "positive" if large and stable else "negative", "outcome")
    print("E25 verified both workbooks, four table digests, both scenarios and all omissions.")


if __name__ == "__main__":
    main()
