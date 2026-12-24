"""E26. Check the workbook's cluster strings, S01 raw sums and printed examples."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[1]

# Independent transcription of the six pairs in each worked list (Hyland p. 176).
# Hash space-separated upper/lower integers, ASCII, no LF, before applying 6a.
PRINT = {
    8: "1d9bdf1b41a3adb32b56f38b9a3c30344bbc89c5b37df45707140d34b5467a30",
    7: "278bec16c70151fd68db2e9647cfc7930aa48102a69bd613d517b191de5d41ae",
}


def check(actual, expected, label):
    if actual != expected:
        raise ValueError(f"E26 discrepancy in {label}")


def worksheet(db):
    rows = db.execute("""
        SELECT c.pos, c.termination, c.raw_sum, k.knots, k.value
        FROM kfg k JOIN cords c ON k.name='p' || c.pos
        WHERE k.book='UR186' AND k.edition='2024' AND c.kh='KH0424' AND c.level=1
          AND (c.pos BETWEEN 2 AND 15 OR c.pos BETWEEN 18 AND 24 OR c.pos BETWEEN 52 AND 58)
        ORDER BY c.pos
    """).fetchall()
    check(len(rows), 28, "four sixes with four tops")
    check([p for p, end, *_ in rows if end == "B"], [4, 15], "damage")
    check([p for p, _, raw, *_ in rows if raw is None], [13, 22], "no S01 knot rows")
    values = {}
    for p, _, raw, knots, value in rows:
        if raw is None:
            check((knots, value), (None, 0), "explicit S02 zero")
        else:
            check(value, raw, f"p{p} across editions")
        items = knots.split(";") if knots else []
        parts = [int(item.rsplit(",", 1)[1]) for item in items]
        check(sum(parts), value, f"p{p} worksheet")
        if p == 7:
            check([part.split("(")[0] for part in items], ["1S", "1EE"], "loop")
            check(parts[-1], 1, "lower EE")
        low = parts[-1] if p in (2, 3, 5, 7, 9, 10, 11, 12, 14) else 0
        values[p] = value, low
    return values


def printed(pairs, group):
    text = " ".join(f"{value-low}/{low}" for value, low in pairs)
    check(sha256(text.encode("ascii")).hexdigest(), PRINT[group], f"group {group} print")


def recount(pairs):
    # Start with the additive workbook. Changing sign removes the lower part twice.
    added = sum(v for v, _ in pairs)
    low = sum(n for _, n in pairs)
    return {"upper": added - low, "lower": low, "add": added, "subtract": added - 2 * low}


def verify(values, report):
    control = {}
    for key, start, reference in (("1", 52, 596), ("6", 18, 75)):
        total = sum(values[p][0] for p in range(start, start + 6))
        top = values[start + 6][0]
        check((total, top), (reference, reference), f"control {key} in Hyland")
        control[key] = total
        check(report["controls"][key], {"prediction": total, "top": top, "residual": total-top}, key)

    damaged = [values[p] for p in range(9, 15)]
    readings = {"s02": recount(damaged)}
    # Second lower +1 and sixth upper +18 (note 6).
    damaged[1] = (damaged[1][0] + 1, damaged[1][1] + 1)
    damaged[5] = (damaged[5][0] + 18, damaged[5][1])
    printed(damaged, 7)
    readings["hyland"] = recount(damaged)
    allowed = {values[15][0] + digit for digit in range(10)}
    check(allowed, set(range(110, 120)), "surviving digits")
    seven = {"min": min(allowed), "max": max(allowed)}
    for name, reading in readings.items():
        fits = [op for op in ("add", "subtract") if reading[op] in allowed]
        seven[name] = {**reading, "compatible": fits}
    check(report["group7"], seven, "group 7 interval")

    intact = [values[p] for p in range(2, 8)]
    printed(intact, 8)
    sums = recount(intact)
    top = values[8][0]
    check(top, 89, "group 8 top in Hyland")
    eight = report["group8"]
    check(eight["top"], top, "group 8 top")
    check(eight["lower"], sums["lower"], "group 8 lower")
    branch = 2  # Locke p. 44, 6a and Hyland note 5
    check(eight["historical_subsidiary"], branch, "6a")
    for key in ("upper", "add", "subtract"):
        check(eight["diagnostics"][key], {"subtotal": sums[key], "difference": sums[key]-top}, key)

    grid = {}
    hits = []
    counts = {"hit": 0, "miss": 0, "unscored": 0, "indeterminate": 0}
    for operation in ("add", "subtract", "separate"):
        grid[operation] = {}
        for source, delta in (("unavailable", None), ("add", branch), ("subtract", -branch)):
            expected = error = None
            if operation == "separate":
                status = "unscored"
            elif delta is None:
                status = "indeterminate"
            else:
                expected = sums[operation] + delta
                error = sums[operation] - (top - delta)
                status = "miss" if error else "hit"
                if not error:
                    hits.append({"lower": operation, "subsidiary": source})
            counts[status] += 1
            cell = {"prediction": expected, "residual": error, "status": status}
            check(eight["grid"][operation][source], cell, (operation, source))
            grid[operation][source] = expected
    check(eight["counts"], counts, "scorable choices")
    check(eight["compatible"], hits, "exact matches")

    forecast = {"controls": control, "group7": readings, "group8": {"diagnostics": sums, "grid": grid}}
    digest = sha256(json.dumps(forecast, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    check(digest, report["forecast_sha256"], "report digest")
    check(digest, (ROOT / "experiments/E26-forecast.sha256").read_text().strip(), "seal")


if __name__ == "__main__":
    uri = (ROOT / "data/derived/corpus.sqlite").as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        verify(worksheet(db), json.loads((ROOT / "reports/huando.json").read_text()))
    print("Verified E26 controls, interval, nine cells, printed pairs and forecast.")
