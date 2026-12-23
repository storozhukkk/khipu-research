"""E09. Bound equality counts when selected whole pendants are unreadable."""
from collections import Counter
from contextlib import closing
import csv
import hashlib
import json
import sqlite3

from build import DB
from inputs import ROOT, require

FORECAST = ROOT / "experiments/E09-forecast.csv"
SHA = "931f42b92b355bcaf058d6c43a7d7b1e6b1041ec19c3b02a8f2d34dc623a232e"
SHIFTS = (0, 4, 8, 12, 16)
MODELS = ("recorded", "empty_zero", "unknown", "knotted_end")
KEYS = ("ur067_min", "ur067_max", "ur066_min", "ur066_max", "joint_min", "joint_max")


def read(db):
    inventory = {}
    for kh, first, last in (("KH0305", 14, 73), ("KH0304", 13, 32), ("KH0303", 13, 32)):
        rows = db.execute("""
            SELECT pos, termination, n_knots, raw_sum, zero_knots FROM cords
            WHERE kh=? AND level=1 AND pos BETWEEN ? AND ? ORDER BY pos
        """, (kh, first, last)).fetchall()
        if [r[0] for r in rows] != list(range(first, last + 1)):
            raise ValueError(f"Check pendant positions on {kh}")
        for pos, end, n, value, zeros in rows:
            if not end or not 0 <= zeros <= n or (value is None) != (n == 0) or (
                    n and (type(value) is not int or value < 0)):
                raise ValueError(f"Invalid reading on {kh} p{pos}")
            inventory[kh, pos] = (end, value, zeros)
    return inventory


def reading(model, end, value, zeros):
    if model == "recorded":
        return value or 0
    if end in ("B", "C") or zeros or (model == "knotted_end" and end != "K"):
        return None
    return 0 if model == "empty_zero" and value is None else value


def bounds(source, targets):
    """A free addend permits every integer at or above the fixed subtotal."""
    free = source.count(None)
    floor = sum(v for v in source if v is not None)
    eligible = Counter()
    result = dict(subtotal=floor, free_sources=free)
    for target, label in zip(targets, ("ur067", "ur066"), strict=True):
        fixed = target is not None and not free
        possible = target is None or target == floor or (free and target > floor)
        result[label + "_min"] = int(fixed and possible)
        result[label + "_max"] = int(possible)
        if target is not None and possible:
            eligible[target] += 1
    # One common source sum can satisfy only one distinct fixed target.
    result["joint_min"] = result["ur067_min"] + result["ur066_min"]
    result["joint_max"] = targets.count(None) + max(eligible.values(), default=0)
    return result


def analyze(inventory):
    detail = []
    report = dict(pendants=len(inventory), comparisons=40, flags={
        "broken_cut": sum(end in ("B", "C") for end, v, z in inventory.values()),
        "empty": sum(v is None for end, v, z in inventory.values()),
        "zero_knot": sum(z > 0 for end, v, z in inventory.values()),
    })
    for model in MODELS:
        values = {key: reading(model, *entry) for key, entry in inventory.items()}
        totals = {}
        for shift in SHIFTS:
            block = []
            for i in range(20):
                pos = 13 + (i + shift) % 20
                addends = [values["KH0305", start + i] for start in (14, 34, 54)]
                targets = [values[kh, pos] for kh in ("KH0304", "KH0303")]
                row = dict(model=model, shift=shift, column=i + 1, target_pos=pos,
                           **bounds(addends, targets))
                block.append(row)
            detail.extend(block)
            totals[str(shift)] = {k: sum(r[k] for r in block) for k in KEYS}
        best = max(SHIFTS[1:], key=lambda s: totals[str(s)]["joint_max"])
        peak = totals[str(best)]["joint_max"]
        report[model] = dict(unknown_cords=list(values.values()).count(None), shifts=totals,
                             strongest_shift=best, shifted_max=peak, gap=totals["0"]["joint_min"] - peak)
    return report, detail


def main():
    require("S01")
    if hashlib.sha256(FORECAST.read_bytes()).hexdigest() != SHA:
        raise ValueError("Frozen E09 forecast changed")
    with FORECAST.open(encoding="ascii", newline="") as stream:
        prediction, = csv.DictReader(stream)
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as db:
        report, rows = analyze(read(db))
    primary = report[prediction["model"]]
    gap = primary["shifts"][prediction["shift"]]["joint_min"] - primary["shifted_max"]
    report["forecast_met"] = gap >= int(prediction["minimum_gap_matches"])
    dest = ROOT / "reports/puruchuco_bounds.json"
    dest.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n")
    with dest.with_suffix(".csv").open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"E09: lower bound minus strongest shifted upper bound = {gap} matches")


if __name__ == "__main__":
    main()
