"""Verify E08 against raw S01 using a walk around the full sequence and bit sets."""
from contextlib import closing
import csv
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from inputs import ROOT, RAW, require


def raw_counts(db):
    rows = db.execute("""
        SELECT p.investigator_cord_num, count(c.cord_id)
        FROM khipu_main m JOIN cord p USING (khipu_id)
        LEFT JOIN cord c ON c.khipu_id=m.khipu_id AND c.pendant_from=p.cord_id AND c.cord_level=2
        WHERE m.okr_num='KH0324' AND m.investigator_num='UR088' AND m.museum_num='1'
          AND p.cord_level=1
        GROUP BY p.cord_id ORDER BY p.investigator_cord_num
    """).fetchall()
    if [n for n, _ in rows] != list(range(1, 55)) or sum(n for _, n in rows) != 48:
        raise ValueError("Unexpected Santa Valley No. 1 frame or parent links")
    return [k for _, k in rows]


class Index:
    """A bit identifies one map. Each cell indexes all maps predicting its count."""

    def __init__(self, counts):
        n = len(counts)
        self.cells = [{} for _ in range(n - 1)]
        self.maps = []
        for start in range(n):
            for d in (-1, 1):
                walk = [(start + d * i) % n for i in range(n)]
                for skip in range(1, n):
                    kept = walk[:skip] + walk[skip + 1:]
                    flag = 1 << len(self.maps)
                    self.maps.append(kept)
                    for cell, p in zip(self.cells, kept):
                        cell[counts[p]] = cell.get(counts[p], 0) | flag

    def search(self, sheet, correct, allow_error):
        perfect = (1 << len(self.maps)) - 1
        one = 0
        for cell, count in zip(self.cells, sheet, strict=True):
            matches = cell.get(count, 0)
            one = (one & matches) | (perfect & ~matches)
            perfect &= matches
        keep = perfect | one if allow_error else perfect
        total = keep.bit_count()
        ambiguous = set()
        gaps = set()
        found = False
        while keep:
            lowest = keep & -keep
            mapping = self.maps[lowest.bit_length() - 1]
            gaps.add(len(mapping) * (len(mapping) + 1) // 2 - sum(mapping) + 1)
            found |= mapping == correct
            ambiguous.update(i for i, p in enumerate(mapping, 1) if correct[i - 1] != p)
            keep ^= lowest
        if not found:
            raise ValueError("Generating map missing from raw recount")
        return dict(maps=total, fixed=len(sheet) - len(ambiguous), uncertain=sorted(ambiguous), gaps=sorted(gaps))


def verify(counts, report, rows):
    index = Index(counts)
    if len(rows) != 54:
        raise ValueError("Expected one CSV row per omission")
    minimum = 54
    successes = wins = ties = losses = always = clean_one = clean_exact = 0
    for omitted, row in enumerate(rows, 1):
        correct = list(range(54))
        correct.pop(omitted - 1)
        sheet = [counts[p] for p in correct]
        precise = index.search(sheet, correct, False)
        tolerant = index.search(sheet, correct, True)
        exact, clean = precise["fixed"], tolerant["fixed"]
        clean_one += clean >= 50
        clean_exact += exact >= 50
        scores = []
        for i in range(53):
            sheet[i] += 1
            result = index.search(sheet, correct, True)
            sheet[i] -= 1
            if (omitted, i) == (8, 22):
                example = dict(clean_exact=precise, clean_one=tolerant, added=result)
            score = result["fixed"]
            if score < minimum:
                minimum = score
                worst = dict(omitted=omitted, added_at=i + 1, **result)
            scores.append(score)
        hit = sum(s >= 50 for s in scores)
        better = sum(s > clean for s in scores)
        worse = sum(s < clean for s in scores)
        same = 53 - better - worse
        if row != dict(omitted=omitted, clean_exact=exact, clean_one=clean,
                       added_min=min(scores), added_max=max(scores), at_least_50=hit,
                       improved=better, tied=same, worse=worse):
            raise ValueError(f"Recheck omission {omitted}")
        successes += hit
        wins += better
        ties += same
        losses += worse
        always += hit == 53

    expected = dict(
        parents=54, candidates=len(index.maps), worst=worst, example=example,
        omissions_at_least_50=dict(added_min=always, clean_one=clean_one, clean_exact=clean_exact),
        added=dict(cases=wins + ties + losses, improved=wins, tied=ties, worse=losses,
                   at_least_50=successes),
        forecast_matches=dict(paper=example["added"]["maps"] == 4 and example["added"]["fixed"] == 50,
                              threshold=successes > 1431, improvement=wins > 1431))
    if expected != report:
        raise ValueError("Raw Santa Valley alignment results differ from E08")


if __name__ == "__main__":
    require("S01")
    with closing(sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as db:
        counts = raw_counts(db)
    path = ROOT / "reports/santa_alignment.json"
    with path.with_suffix(".csv").open(encoding="utf8", newline="") as stream:
        rows = [{k: int(v) for k, v in row.items()} for row in csv.DictReader(stream)]
    verify(counts, json.loads(path.read_text(encoding="utf8")), rows)
    print("E08: checked 54 omissions, both clean controls and 2,862 altered lists against S01.")
