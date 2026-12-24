"""E25. Reconstruct fixed published rows from S02 and score one pairing."""
from bisect import bisect_right
from fractions import Fraction
from hashlib import sha256
from io import BytesIO
from itertools import permutations
import json
import re
from statistics import mean
from zipfile import ZipFile

from build import xlsx_rows
from lluta_differences import DELTAS
from inputs import RAW, ROOT, require

EXPERIMENTS = ROOT / "experiments"
ROWS = tuple(range(6))
THRESHOLD = Fraction(1, 20)


def source_positions(layout, cords):
    """Map worksheet pendant IDs (including markers) to position and group."""
    starts = [int(c["A"][1:]) for c in cords if "s" not in c["A"] and c["H"].startswith("SR(")]
    # Table 1 has ten groups. The extra red/white p1572 lies within the last one.
    if starts != [1, 147, 225, 393, 554, 736, 930, 1114, 1290, 1467, 1572]:
        raise ValueError("Unexpected AS069 markers")
    positions = {}
    clusters = [0] * 10
    for line in layout:
        match = re.search(r"group of (\d+) pendants \((\d+)-(\d+)\)", line["A"])
        if not match:
            continue
        size, start, end = map(int, match.groups())
        if size < 5 or start == 702:  # Five consecutive colored markers at p702вЂ“706.
            continue
        if end - start + 1 != size or size not in (5, 6, 7, 12, 13, 14):
            raise ValueError("Unexpected AS069 cluster")
        col = bisect_right(starts[:10], start) - 1
        # Thompson p. 86 splits the three long clusters as 6+6, 6+7, 7+7.
        split = start + size // 2 if size > 7 else end + 1
        clusters[col] += 1 + (size > 7)
        for p in range(start, end + 1):
            positions[p] = (p - (start if p < split else split), col)
    return positions, clusters


def workbook(archive, name):
    path, = [p for p in archive.namelist() if p.endswith(f"/data/KFG_DB_Excel/{name}.xlsx")]
    with ZipFile(BytesIO(archive.read(path))) as book:
        layout = list(xlsx_rows(book, 4))
        cords = list(xlsx_rows(book, 5))[1:]
    if name == "AS069":
        positions, clusters = source_positions(layout, cords)
    else:
        # Table 4 includes p68вЂ“77 in row seven and excludes p78вЂ“88.
        positions = {2 + r * 11 + c: (r, c) for r in range(7) for c in range(10)}
        clusters = [1] * 7
    grid = [[0] * 10 for _ in range(7)]
    included = []
    for cord in cords:
        parent = int(cord["A"].split("s")[0][1:])
        if parent in positions:
            r, c = positions[parent]
            grid[r][c] += int(cord["I"])  # Missing/non-numeric values must fail.
            included.append(cord)
    audit = {
        "clusters": clusters,
        "pendants": len(positions),
        "included": len(included),
        "excluded": len(cords) - len(included),
        "blank_knots": sum(not c.get("D") for c in included),
        "numeric_zeros": sum(int(c["I"]) == 0 for c in included),
        "broken": [c["A"] for c in included if c.get("F") == "B"],
        "value_sum": sum(map(sum, grid)),
    }
    return grid, audit


def readings(grid, side):
    """Apply signed differences to the workbook once, then to Scenario 1 once."""
    first = [r.copy() for r in grid]
    second = [r.copy() for r in grid]
    for (r, c), delta in DELTAS.items():
        first[r-1][c-1] += delta[side]
        second[r-1][c-1] += delta[side] + delta[side+2]
    return first, second


def shares(row):
    total = sum(row)
    if len(row) != 10 or min(row) < 0 or not total:
        raise ValueError("A complete nonnegative row with positive total is required")
    return tuple(Fraction(v, total) for v in row)


def seal(sources):
    text = "".join(",".join(map(str, row)) + "\n" for matrix in sources for row in matrix)
    digest = sha256(text.encode("ascii")).hexdigest()
    if digest != (EXPERIMENTS / "E25-forecast.sha256").read_text().strip():
        raise ValueError("The source predictions differ from the frozen forecast")
    return digest


def distance(p, q):
    return sum(abs(x-y) for x, y in zip(p, q, strict=True)) / 2


def profile(donors):
    return tuple(map(mean, zip(*donors, strict=True)))


def evaluate(source, target, keep):
    errors = []
    for i in keep:
        others = [j for j in keep if j != i]
        predictions = {
            "paired": source[i],
            "target": profile(shares(target[j]) for j in others),
            "source": profile(source[j] for j in others),
        }
        actual = shares(target[i])
        errors.append({key: distance(pred, actual) for key, pred in predictions.items()})
    means = {key: mean(row[key] for row in errors) for key in errors[0]}
    means["gain"] = min(means["target"], means["source"]) - means["paired"]
    return means, errors


def scenario(source, target):
    means, errors = evaluate(source, target, ROWS)
    omissions = []
    for i in ROWS:
        remaining, _ = evaluate(source, target, [j for j in ROWS if j != i])
        omissions.append({"omitted": i+1, **remaining})

    costs = [[distance(src, shares(dst)) for src in source[:6]] for dst in target[:6]]
    trials = [mean(costs[i][j] for i, j in enumerate(order)) for order in permutations(ROWS)]
    better = sum(cost < means["paired"] for cost in trials)
    tied = trials.count(means["paired"])
    return {
        "rows": errors,
        "mean": means,
        "orders": {"count": len(trials), "better": better, "tied": tied,
                   "first_rank": better+1, "last_rank": better+tied},
        "omissions": omissions,
        "row_seven": {
            "source_nonzero_columns": [c+1 for c, v in enumerate(source[6]) if v],
            "target_nonzero_columns": [c+1 for c, v in enumerate(target[6]) if v],
            "paired": distance(source[6], shares(target[6])),
        },
    }


def main():
    require("S02")
    with ZipFile(RAW / "kfg-2024.zip") as archive:
        raw_a, a = workbook(archive, "AS069")
        sources = [list(map(shares, matrix)) for matrix in readings(raw_a, 0)]
        digest = seal(sources)
        raw_b, b = workbook(archive, "KH0083")
        targets = readings(raw_b, 1)

    primary, sensitivity = [scenario(s, t) for s, t in zip(sources, targets, strict=True)]
    large = primary["mean"]["gain"] >= THRESHOLD
    stable = all(row["gain"] > 0 for row in primary["omissions"])
    report = {
        "forecast_sha256": digest,
        "s02": {"AS069": a, "KH0083": b},
        "primary": primary,
        "sensitivity": sensitivity,
        "minimum_met": large, "stable": stable,
        "outcome": "positive" if large and stable else "negative",
    }
    (ROOT / "reports/lluta.json").write_text(
        json.dumps(report, indent=2, default=lambda x: round(float(x), 10)) + "\n",
        encoding="utf8", newline="\n",
    )
    print("E25", report["outcome"], "gain", float(primary["mean"]["gain"]))


if __name__ == "__main__":
    main()
