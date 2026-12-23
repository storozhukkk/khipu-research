"""E08. Stress-test the Santa Valley No. 1 address count with synthetic inventories."""
from collections import Counter
from contextlib import closing
import csv
import hashlib
import json
import sqlite3

from build import DB
from inputs import ROOT, require

FORECAST = ROOT / "experiments/E08-forecast.csv"
SHA = "2d0f7459d9ef8b9db3659a6b44bf981a8995daf9f12d74bb07c385ba3458a83d"


def read_counts(db):
    rows = db.execute("""
        SELECT investigator_cord_num, cord_id, level, pendant_from
        FROM cords WHERE kh='KH0324' ORDER BY investigator_cord_num
    """).fetchall()
    parents = [(n, cord) for n, cord, level, _ in rows if level == 1]
    children = Counter(parent for _, _, level, parent in rows if level == 2)
    if [n for n, _ in parents] != list(range(1, 55)) or sum(children.values()) != 48:
        raise ValueError("Expected the 54 parents and 48 direct children of KH0324")
    if children.keys() - {cord for _, cord in parents}:
        raise ValueError("Missing KH0324 parent")
    return tuple(children[cord] for _, cord in parents)


def assignments(size):
    """All possible one-based pendant addresses in sheet order."""
    for gap in range(1, size + 1):
        kept = tuple(i for i in range(1, size + 1) if i != gap)
        for order in (kept, kept[::-1]):
            for start in range(len(order)):
                yield order[start:] + order[:start]


def within(sheet, expected, budget):
    for a, b in zip(sheet, expected, strict=True):
        if a != b:
            budget -= 1
            if budget < 0:
                return False
    return True


def evaluate(sheet, candidates, budget, truth):
    fits = [mapping for mapping, counts in candidates if within(sheet, counts, budget)]
    if truth not in fits:
        raise ValueError("Lost the generating alignment")
    uncertain = [i for i, positions in enumerate(zip(*fits), 1) if len(set(positions)) > 1]
    positions = set(range(1, len(sheet) + 2))
    gaps = sorted({p for mapping in fits for p in positions.difference(mapping)})
    return dict(maps=len(fits), fixed=len(sheet) - len(uncertain), uncertain=uncertain, gaps=gaps)


def analyze(counts):
    positions = tuple(range(1, len(counts) + 1))
    candidates = [(m, tuple(counts[i - 1] for i in m)) for m in assignments(len(counts))]
    omissions = []
    worst = None
    for gap in positions:
        truth = tuple(i for i in positions if i != gap)
        clean = tuple(counts[i - 1] for i in truth)
        # One edit can repair at most one mismatch. A third rules out that map for every variant.
        nearby = [(m, c) for m, c in candidates if within(clean, c, 2)]
        exact = evaluate(clean, nearby, 0, truth)
        baseline = evaluate(clean, nearby, 1, truth)
        fixed = []
        for row in range(1, len(clean) + 1):
            altered = list(clean)
            altered[row - 1] += 1
            result = evaluate(altered, nearby, 1, truth)
            fixed.append(result["fixed"])
            if (gap, row) == (8, 23):
                example = dict(clean_exact=exact, clean_one=baseline, added=result)
            if worst is None or result["fixed"] < worst["fixed"]:
                worst = dict(omitted=gap, added_at=row, **result)
        omissions.append(dict(omitted=gap, clean_exact=exact["fixed"], clean_one=baseline["fixed"],
                              added_min=min(fixed), added_max=max(fixed),
                              at_least_50=sum(n >= 50 for n in fixed),
                              improved=sum(n > baseline["fixed"] for n in fixed), tied=fixed.count(baseline["fixed"]),
                              worse=sum(n < baseline["fixed"] for n in fixed)))
    added = {k: sum(r[k] for r in omissions) for k in ("at_least_50", "improved", "tied", "worse")}
    added["cases"] = len(positions) * (len(positions) - 1)
    control = {k: sum(r[k] >= 50 for r in omissions) for k in ("clean_exact", "clean_one", "added_min")}
    return dict(parents=len(positions), candidates=len(candidates), example=example, worst=worst,
                omissions_at_least_50=control, added=added), omissions


def main():
    require("S01")
    if hashlib.sha256(FORECAST.read_bytes()).hexdigest() != SHA:
        raise ValueError("Frozen E08 forecast changed")
    with FORECAST.open(newline="", encoding="utf8") as stream:
        prediction, = csv.DictReader(stream)
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as db:
        report, rows = analyze(read_counts(db))
    paper, added = report["example"]["added"], report["added"]
    report["forecast_matches"] = {
        "paper": (paper["maps"], paper["fixed"]) == (int(prediction["paper_maps"]), int(prediction["paper_fixed"])),
        "threshold": added["at_least_50"] >= int(prediction["min_added_at_least_50"]),
        "improvement": added["improved"] >= int(prediction["min_added_improves_on_clean"])
    }
    path = ROOT / "reports/santa_alignment.json"
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n")
    with path.with_suffix(".csv").open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"E08: {added['at_least_50']}/{added['cases']} altered lists fix at least 50 rows")


if __name__ == "__main__":
    main()
