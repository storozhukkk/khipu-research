"""E17. Test unanimity when two branch counts change but only one error is allowed."""
from collections import Counter, defaultdict
from contextlib import closing
import csv
import hashlib
from itertools import combinations
import json
import sqlite3

from build import DB
from inputs import ROOT, require
from santa_alignment import analyze as benchmark, assignments, read_counts

FORECAST = ROOT / "experiments/E17-forecast.csv"
SHA = "df4fbd303b4c6303a5b26bc3b24d74721e047b269ee97eb68fad27d2143b8eff"


class Search:
    """At most two mismatches leave at least one of three disjoint row sets intact."""

    def __init__(self, counts):
        self.maps = list(assignments(len(counts)))
        self.expected = [tuple(counts[p - 1] for p in m) for m in self.maps]
        self.parts = [defaultdict(list) for _ in range(3)]
        for key, predicted in enumerate(self.expected):
            for offset, part in enumerate(self.parts):
                part[predicted[offset::3]].append(key)

    def find(self, sheet):
        candidates = set()
        for offset, part in enumerate(self.parts):
            candidates.update(part.get(tuple(sheet[offset::3]), ()))
        one, two = [], []
        for key in candidates:
            errors = sum(a != b for a, b in zip(sheet, self.expected[key], strict=True))
            if errors <= 2:
                two.append(self.maps[key])
                if errors <= 1:
                    one.append(self.maps[key])
        return one, two


def classify(fits, truth):
    """Return ambiguous and unanimously wrong rows. Empty searches have no votes."""
    if not fits:
        raise ValueError("No maps to classify")
    ambiguous, wrong = [], []
    columns = zip(*fits, strict=True)
    for row, (votes, actual) in enumerate(zip(columns, truth, strict=True), 1):
        if len(set(votes)) > 1:
            ambiguous.append(row)
        elif votes[0] != actual:
            wrong.append(dict(row=row, actual=actual, assigned=votes[0]))
    return ambiguous, wrong


def record(total, fits, truth):
    total["cases"] += 1
    if not fits:
        total["empty"] += 1
        return [], []
    ambiguous, wrong = classify(fits, truth)
    fixed = len(truth) - len(ambiguous)
    total["nonempty"] += 1
    total["correct_rows"] += fixed - len(wrong)
    total["wrong_rows"] += len(wrong)
    total["ambiguous_rows"] += len(ambiguous)
    total["fixed_50"] += fixed >= 50
    total["wrong_lists"] += bool(wrong)
    total["wrong_with_50"] += bool(wrong) and fixed >= 50
    total["wrong_multiple_maps"] += bool(wrong) and len(fits) > 1
    return ambiguous, wrong


def analyze(counts):
    engine = Search(counts)
    totals = {budget: Counter() for budget in (1, 2)}
    rows = []
    worst = None
    for gap in range(1, len(counts) + 1):
        truth = tuple(p for p in range(1, len(counts) + 1) if p != gap)
        clean = [counts[p - 1] for p in truth]
        block = {budget: Counter(cases=0, empty=0, nonempty=0, correct_rows=0, wrong_rows=0,
                                 ambiguous_rows=0, fixed_50=0, wrong_lists=0, wrong_with_50=0,
                                 wrong_multiple_maps=0) for budget in totals}
        for i, j in combinations(range(len(clean)), 2):
            sheet = clean.copy()
            sheet[i] += 1
            sheet[j] += 1
            one, two = engine.find(sheet)
            if truth in one or truth not in two:
                raise ValueError("The generating map must have exactly two disagreements")
            ambiguous, wrong = record(block[1], one, truth)
            _, control_wrong = record(block[2], two, truth)
            if control_wrong:
                raise ValueError("Wrong address under two-error control")
            if wrong and (worst is None or len(wrong) > len(worst["wrong"])):
                worst = dict(omitted=gap, edits=[i + 1, j + 1], maps=len(one),
                             ambiguous=ambiguous, wrong=wrong)
        for budget, part in block.items():
            totals[budget].update(part)
            rows.append(dict(omitted=gap, budget=budget, **part))
    return dict(maps=len(engine.maps), one=totals[1], two=totals[2], worst=worst), rows


def main():
    require("S01")
    if hashlib.sha256(FORECAST.read_bytes()).hexdigest() != SHA:
        raise ValueError("Frozen E17 forecast changed")
    with FORECAST.open(newline="", encoding="utf8") as stream:
        forecast, = csv.DictReader(stream)
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as db:
        counts = read_counts(db)
    previous, _ = benchmark(counts)
    baseline = previous["added"]
    if (baseline["cases"], baseline["at_least_50"]) != (2862, 2330):
        raise ValueError("E08 benchmark changed")
    report, rows = analyze(counts)
    one, two = report["one"], report["two"]
    if (report["maps"] != int(forecast["maps"]) or one["cases"] != int(forecast["cases"])
            or two["cases"] != one["cases"] or two["empty"] != int(forecast["control_empty"])
            or two["wrong_lists"] != int(forecast["control_wrong"])):
        raise ValueError("Unexpected enumeration or failed control")
    report["e08"] = dict(cases=baseline["cases"], fixed_50=baseline["at_least_50"])
    report["forecast_matches"] = {
        key: one[key] >= int(forecast["min_" + key]) for key in ("wrong_with_50", "wrong_multiple_maps")
    }
    path = ROOT / "reports/santa_errors.json"
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n")
    with path.with_suffix(".csv").open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"E17: {one['wrong_lists']} lists have a wrong unanimous row among {one['nonempty']} with a fit.")


if __name__ == "__main__":
    main()
