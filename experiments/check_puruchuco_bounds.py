"""E09. Enumerate equality patterns from raw S01 knot rows and check both reports."""
from contextlib import closing
import csv
from itertools import product
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from inputs import RAW, ROOT, require


def raw(db):
    result = {"UR068": [], "UR067": [], "UR066": []}
    sql = """
        SELECT m.investigator_num, m.okr_num, c.cord_ordinal, c.termination, c.cord_id,
               (SELECT count(*) FROM knot k WHERE k.cord_id=c.cord_id)
        FROM khipu_main m JOIN cord c USING (khipu_id)
        WHERE c.cord_level=1 AND (
            (m.investigator_num='UR068' AND c.cord_ordinal BETWEEN 14 AND 73) OR
            (m.investigator_num IN ('UR067','UR066') AND c.cord_ordinal BETWEEN 13 AND 32))
        ORDER BY m.investigator_num, c.cord_ordinal
    """
    expected = {"UR068": "KH0305", "UR067": "KH0304", "UR066": "KH0303"}
    for code, kh, p, end, cord, n in db.execute(sql):
        if expected[code] != kh or not end or p != len(result[code]) + (14 if code == "UR068" else 13):
            raise ValueError(f"Check raw frame for {code} p{p}")
        knots = [v for v, in db.execute("SELECT knot_value_type FROM knot WHERE cord_id=?", (cord,))]
        if len(knots) != n or any(type(v) is not int or v < 0 for v in knots):
            raise ValueError(f"Check raw knot values for {code} p{p}")
        result[code].append((end, knots))
    if [len(v) for v in result.values()] != [60, 20, 20]:
        raise ValueError("Incomplete raw frame")
    return result


def completions(addends, targets):
    # For a variable sum, equality can change only at an observed target.
    floor = sum(v or 0 for v in addends)
    sums = {floor}
    if None in addends:
        sums.update(y for y in targets if y is not None and y >= floor)
        sums.add(max(sums) + 1)
    scores = []
    for s in sums:
        choices = [[s, s + 1] if y is None else [y] for y in targets]
        for a, b in product(*choices):
            scores.append((int(s == a), int(s == b), (s == a) + (s == b)))
    out = dict(subtotal=floor, free_sources=addends.count(None))
    for key, col in zip(("ur067", "ur066", "joint"), zip(*scores), strict=True):
        out[key + "_min"] = min(col)
        out[key + "_max"] = max(col)
    return out


def verify(frames, report, rows):
    flags = dict(broken_cut=0, empty=0, zero_knot=0)
    for frame in frames.values():
        for end, knots in frame:
            flags["broken_cut"] += end in ("B", "C")
            flags["empty"] += not knots
            flags["zero_knot"] += 0 in knots
    expected = dict(pendants=sum(map(len, frames.values())), comparisons=40, flags=flags)
    cursor = 0
    for model in ("recorded", "empty_zero", "unknown", "knotted_end"):
        def classify(end, knots):
            if model != "recorded":
                if 0 in knots or end in {"B", "C"}:
                    return None
                if not knots and model != "empty_zero":
                    return None
                if model == "knotted_end" and end != "K":
                    return None
            return sum(knots)

        a, b, c = [[classify(*row) for row in frames[k]] for k in ("UR068", "UR067", "UR066")]
        shifts = {}
        for shift in range(0, 20, 4):
            totals = {}
            cols = zip(a[:20], a[20:40], a[40:], strict=True)
            rotated = list(zip(b, c, strict=True))
            rotated = rotated[shift:] + rotated[:shift]
            for i, (parts, targets) in enumerate(zip(cols, rotated, strict=True)):
                check = completions(parts, targets)
                item = dict(model=model, shift=shift, column=i + 1, target_pos=13 + (i + shift) % 20, **check)
                if cursor >= len(rows) or rows[cursor] != {k: str(v) for k, v in item.items()}:
                    raise ValueError(f"CSV disagreement at {model} shift {shift} column {i+1}")
                cursor += 1
                for key, count in check.items():
                    if key.endswith(("_min", "_max")):
                        totals[key] = totals.get(key, 0) + count
            shifts[str(shift)] = totals
        score, best = min((-s["joint_max"], int(k)) for k, s in shifts.items() if k != "0")
        expected[model] = dict(unknown_cords=(a + b + c).count(None), shifts=shifts,
                               strongest_shift=best, shifted_max=-score, gap=shifts["0"]["joint_min"] + score)
    expected["forecast_met"] = expected["unknown"]["gap"] > 0
    if cursor != len(rows) or report != expected:
        raise ValueError("E09 raw recount disagrees with reported bounds")


if __name__ == "__main__":
    require("S01")
    dest = ROOT / "reports/puruchuco_bounds.json"
    with closing(sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as db:
        data = raw(db)
    with dest.with_suffix(".csv").open(encoding="utf8", newline="") as stream:
        verify(data, json.loads(dest.read_text(encoding="utf8")), list(csv.DictReader(stream)))
    print("E09 verified all four rules and five alignments against raw pendant and knot records.")
