"""E01. Compare a published alignment across three transcriptions. No parameter fitting."""
import csv
import json
import re
import sqlite3
from dataclasses import dataclass

from build import DB
from inputs import ROOT, require


@dataclass(frozen=True)
class Cord:
    value: int
    end: str
    zero_knot: bool = False

    @property
    def broken(self):
        return self.end in {"B", "C"}


def series(db, edition, kh, legacy, size):
    if edition == "okr":
        rows = db.execute("""SELECT pos, raw_sum, termination, zero_knots, n_knots
                              FROM cords WHERE kh=? AND level=1 ORDER BY pos""", (kh,))
        # Only this published comparison treats no recorded knots as a numeric zero.
        pairs = [(p, Cord(0 if n == 0 else v, end, zero > 0)) for p, v, end, zero, n in rows]
    else:
        rows = db.execute("""SELECT name,value,termination,knots FROM kfg
                             WHERE edition=? AND book=?""", (edition, legacy if edition == "2024" else kh))
        pairs = [(int(name[1:]), Cord(v, end, bool(knots and v == 0)))
                 for name, v, end, knots in rows if re.fullmatch(r"p\d+", name)]
    if len(pairs) != size or sorted(p for p, _ in pairs) != list(range(1, size+1)):
        raise ValueError(f"Non-unique or missing pendant positions: {edition} {kh}")
    if any(type(c.value) is not int or not c.end for _, c in pairs):
        raise ValueError(f"Unexpected missing metadata: {edition} {kh}")
    return dict(pairs)


def align(source, one, two, edition, shift=0):
    rows = []
    for i in range(20):
        group = [source[14+i+j] for j in (0, 20, 40)]
        pos = 13 + (i+shift) % 20
        row = dict(edition=edition, index=i+1, sum_068=sum(c.value for c in group))
        for name, target in (("067", one[pos]), ("066", two[pos])):
            members = group + [target]
            row["ur"+name] = target.value
            row["broken_"+name] = int(any(c.broken for c in members))
            row["zero_knot_"+name] = int(any(c.zero_knot for c in members))
        rows.append(row)
    return rows


def score(rows, name, mode):
    if mode not in {"all", "intact", "positive"}:
        raise ValueError(mode)
    eligible = [r for r in rows if mode == "all" or not r["broken_"+name]]
    if mode == "positive":
        # Require a nonzero sum on the source side only. Do not select by target agreement.
        eligible = [r for r in eligible if r["sum_068"] > 0 and not r["zero_knot_"+name]]
    return [sum(r["sum_068"] == r["ur"+name] for r in eligible), len(eligible)]


def analyze(db):
    details, results = [], {}
    for edition in ("okr", "2024", "2026"):
        source = series(db, edition, "KH0305", "UR068", 73)
        one = series(db, edition, "KH0304", "UR067", 32)
        two = series(db, edition, "KH0303", "UR066", 32)
        rows = align(source, one, two, edition)
        details.extend(rows)
        results[edition] = {}
        for name in ("067", "066"):
            stats = {mode: score(rows, name, mode) for mode in ("all", "intact", "positive")}
            stats["mismatches"] = [r["index"] for r in rows if r["sum_068"] != r["ur"+name]]
            stats["offset_checks"] = {str(s): score(align(source, one, two, edition, s), name, "positive")
                                      for s in (4, 8, 12, 16)}
            results[edition][name] = stats
    return details, results


def main():
    require("S01", "S02", "S03")
    db = sqlite3.connect(DB.as_uri()+"?mode=ro", uri=True)
    try:
        rows, results = analyze(db)
    finally:
        db.close()
    with (ROOT / "reports/puruchuco.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (ROOT / "reports/puruchuco.json").write_text(
        json.dumps(results, indent=2) + "\n", encoding="utf8", newline="\n")
    for edition, data in results.items():
        print(edition, data)


if __name__ == "__main__":
    main()
