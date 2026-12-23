"""Recount E17 on raw S01, walking past one gap and tracking every map in bit sets."""
from collections import Counter
from contextlib import closing
import csv
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.check_santa_alignment import Index, raw_counts
from scripts.inputs import RAW, ROOT, require


def survivors(index, sheet):
    """Bit sets for at most zero, one and two mismatches so far."""
    exact = one = two = (1 << len(index.maps)) - 1
    for cell, count in zip(index.cells, sheet, strict=True):
        matching = cell.get(count, 0)
        two = (two & matching) | one
        one = (one & matching) | exact
        exact &= matching
    return one, two


def votes(index, mask):
    """One zero-based column per row, with None wherever any two maps differ."""
    if not mask:
        return None
    first = mask.bit_length() - 1
    agreed = index.maps[first].copy()
    mask ^= 1 << first
    while mask:
        key = mask.bit_length() - 1
        for r, address in enumerate(index.maps[key]):
            if agreed[r] != address:
                agreed[r] = None
        mask ^= 1 << key
    return agreed


def recount(index, counts, gap):
    truth = list(range(len(counts)))
    truth.pop(gap)
    generator = 1 << index.maps.index(truth)
    sheet = [counts[p] for p in truth]
    baseline = 0
    scores = {1: [], 2: []}
    worst = None
    for i in range(len(sheet)):
        sheet[i] += 1
        baseline += index.search(sheet, truth, True)["fixed"] >= 50
        for j in range(i + 1, len(sheet)):
            sheet[j] += 1
            one, two = survivors(index, sheet)
            sheet[j] -= 1
            if one & generator or not two & generator:
                raise ValueError("Unexpected disagreement count for the true map")
            for limit, mask in ((1, one), (2, two)):
                agreed = votes(index, mask)
                if agreed is None:
                    continue
                uncertain = [r + 1 for r, vote in enumerate(agreed) if vote is None]
                mistakes = [dict(row=r + 1, actual=truth[r] + 1, assigned=p + 1)
                            for r, p in enumerate(agreed) if p is not None and p != truth[r]]
                if limit == 2 and mistakes:
                    raise ValueError("Two-error control failed in raw recount")
                scores[limit].append((len(uncertain), len(mistakes), mask.bit_count()))
                if mistakes and (worst is None or len(mistakes) > len(worst["wrong"])):
                    worst = dict(omitted=gap + 1, edits=[i + 1, j + 1], maps=mask.bit_count(),
                                 ambiguous=uncertain, wrong=mistakes)
        sheet[i] -= 1
    return baseline, scores, worst


def summarize(scores):
    ambiguous = sum(a for a, _, _ in scores)
    wrong = sum(w for _, w, _ in scores)
    return dict(cases=1378, empty=1378 - len(scores), nonempty=len(scores),
                ambiguous_rows=ambiguous, wrong_rows=wrong,
                correct_rows=53 * len(scores) - ambiguous - wrong,
                fixed_50=sum(a <= 3 for a, _, _ in scores),
                wrong_lists=sum(w > 0 for _, w, _ in scores),
                wrong_with_50=sum(w > 0 and a <= 3 for a, w, _ in scores),
                wrong_multiple_maps=sum(w > 0 and k > 1 for _, w, k in scores))


def verify(counts, report, rows):
    index = Index(counts)
    if len(index.maps) != 5724 or len(rows) != 108:
        raise ValueError("Expected 5,724 maps and 54 omissions at each of two budgets")
    total = {1: Counter(), 2: Counter()}
    benchmark = 0
    worst = None
    for gap in range(54):
        fixed, scores, example = recount(index, counts, gap)
        benchmark += fixed
        if example and (worst is None or len(example["wrong"]) > len(worst["wrong"])):
            worst = example
        for limit, values in scores.items():
            result = summarize(values)
            if rows[2 * gap + limit - 1] != dict(omitted=gap + 1, budget=limit, **result):
                raise ValueError(f"Check E17 omission {gap + 1}, budget {limit}")
            total[limit].update(result)
    expected = dict(
        maps=len(index.maps), one=dict(total[1]), two=dict(total[2]), worst=worst,
        e08=dict(cases=2862, fixed_50=benchmark),
        forecast_matches=dict(wrong_with_50=total[1]["wrong_with_50"] > 0,
                              wrong_multiple_maps=total[1]["wrong_multiple_maps"] > 0))
    if benchmark != 2330 or report != expected:
        raise ValueError("E17 report or E08 benchmark disagrees with raw S01")


if __name__ == "__main__":
    require("S01")
    with closing(sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as db:
        counts = raw_counts(db)
    path = ROOT / "reports/santa_errors.json"
    with path.with_suffix(".csv").open(encoding="utf8", newline="") as stream:
        rows = [{k: int(v) for k, v in row.items()} for row in csv.DictReader(stream)]
    verify(counts, json.loads(path.read_text(encoding="utf8")), rows)
    print("E17: verified E08 benchmark, 74,412 double edits at both limits and worst example on raw S01.")
