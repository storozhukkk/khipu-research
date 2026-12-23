"""E14. Enumerate required shifted hits using raw S01 and S03 records."""
from contextlib import closing
import csv
from functools import lru_cache
from itertools import product
import json
from pathlib import Path
import sqlite3
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from inputs import RAW, ROOT, require
from check_puruchuco import from_book
from check_puruchuco_alignment import frame, lower_bound
from check_puruchuco_bounds import raw


def expect(actual, wanted, label):
    if actual != wanted:
        raise ValueError(f"{label} disagrees with raw recount")


def originals():
    book = RAW / "KH0304.xlsx"
    with ZipFile(book) as archive:
        def tree(path):
            return ET.fromstring(archive.read("xl/" + path + ".xml"))

        expect(tree("workbook").findall(".//{*}sheet")[5].get("name"), "ChangeLog", "Sheet")
        strings = ["".join(e.itertext()) for e in tree("sharedStrings")]
        changes = []
        for row in tree("worksheets/sheet6").findall(".//{*}row"):
            record = {}
            for cell in row.findall("{*}c"):
                text = cell.findtext("{*}v")
                record[cell.get("r")[0]] = strings[int(text)] if cell.get("t") == "s" else text
            if record.get("C") == "Cords / p13 / value":
                changes.append((record["D"], record["E"]))
    expect(changes, [("0", "6")], "ChangeLog")
    expect(from_book(book)[13][0], 6, "Cords")
    with closing(sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as db:
        records = raw(db)
    floor, uncertain, extra = {}, {}, []
    for code, values in records.items():
        for p, (end, knots) in enumerate(values, 14 if code == "UR068" else 13):
            key = f"{code} p{p}"
            floor[key] = sum(knots)
            if not knots or 0 in knots or end != "K":
                uncertain[key] = dict(recorded=sum(knots) if knots else None,
                                      end=end, zero_knots=knots.count(0))
                if knots and 0 not in knots and end not in ("B", "C"):
                    extra.append(key)
    expect((len(floor), len(uncertain), len(extra)), (100, 30, 8), "Eligibility")
    return floor, uncertain, sorted(extra)


def demands(bounds, following):
    """Feasible sums meeting a subset of the two shifted equalities."""
    for mask in product((False, True), repeat=len(following)):
        low, high = bounds
        shared = 0
        for keep, (a, b) in zip(mask, following):
            if keep:
                low, high = max(low, a), min(high, b)
                shared += a != b
        if low <= high:
            # At most four forbidden values: two fixed targets and two neighbors.
            choices = range(low, high+1) if high-low < 4 else (None,)
            yield choices, shared, sum(mask)


@lru_cache(maxsize=2048)
def enumerate_hits(cols, step):
    n = len(cols)
    options, fixed = [], []
    for i, (terms, pair) in enumerate(cols):
        limits = (sum(a for a, b in terms), sum(b for a, b in terms))
        options.append(demands(limits, cols[(i+step) % n][1]))
        fixed.append([a for a, b in pair if a == b])
    best = 2*n
    for choice in product(*options):
        domains, shared, hits = zip(*choice)
        cost = -sum(hits)
        if cost >= best:
            continue
        for values in product(*domains):
            # A wide domain can always be assigned last, avoiding all its conflicts.
            forced = sum(fixed[i].count(v) + shared[i] * (v == values[(i+step) % n])
                         for i, v in enumerate(values) if v is not None)
            best = min(best, cost + forced)
    return best


def margins(table, solver):
    columns = frame(table)
    return [sum(solver(columns[i::4], step) for i in range(4)) for step in range(1, 5)]


def example(domains, uncertain, event, scores):
    chosen = event["assignment"]
    expect(set(chosen), set(uncertain), "Assignment keys")
    if any(type(v) is not int or not domains[k][0] <= v <= domains[k][1] for k, v in chosen.items()):
        raise ValueError("Assignment exceeds bounds")
    columns = frame({k: chosen.get(k, a) for k, (a, b) in domains.items()})
    shift = 4 * (1 + scores.index(min(scores)))

    def count(step):
        return sum(pair.count(sum(columns[(i-step) % 20][0])) for i, (_, pair) in enumerate(columns))

    a, b = count(0), count(shift)
    expect((event["shift"], event["published"], event["shifted"], event["margin"]),
           (shift, a, b, a-b), "Witness counts")
    expect(a-b, min(scores), "Witness optimum")


def verify(report, rows):
    base, uncertain, extra = originals()
    expect(report["uncertain"], uncertain, "Uncertainty flags")
    expect(report["candidates"], extra, "Candidate list")
    for group in (uncertain.keys()-set(extra), uncertain.keys()):
        score = min(margins(base | dict.fromkeys(group), lower_bound))
        expect(report["unrestricted"][str(len(group))], score, "E12 control")
    cap = max(max(sum(parts), *pair) for parts, pair in frame(base)) + 60
    expect(report["cap"], cap, "Search bound")

    def intervals(model, d, kept):
        result = {k: (v, v+d if k in uncertain and k not in kept else v) for k, v in base.items()}
        if model == "corrected":
            result["UR067 p13"] = (6, 6)
        return result

    actual = {}
    for row in rows:
        model, d = row["model"], int(row["bound"])
        kept = tuple(row["confirmed"].split(" | ")) if row["confirmed"] else ()
        if (model, d, kept) in actual:
            raise ValueError("Duplicate case")
        scores = margins(intervals(model, d, kept), enumerate_hits)
        expect([int(row[f"shift_{i}"]) for i in range(4, 17, 4)], scores, "CSV margins")
        actual[model, d, kept] = scores

    expected = set()
    for model in ("corrected", "free"):
        levels = (0, 1, 9, cap)

        def margin(d):
            expected.add((model, d, ()))
            return min(actual[model, d, ()])

        expect(report[model]["margins"], {str(d): margin(d) for d in levels}, "Benchmarks")
        for label, target in (("tie_or_worse", 0), ("loss", -1)):
            event = report[model][label]
            if margin(cap) > target:
                expect(event, None, "Unreachable event")
                continue
            d = event["bound"]
            previous = margin(d-1) if d else None
            if not 0 <= d <= cap or margin(d) > target or (d and previous <= target):
                raise ValueError("Threshold is not minimal")
            expect(event["previous"], previous, "Adjacent bound")
            example(intervals(model, d, ()), uncertain, event, actual[model, d, ()])
            # Account for all interior probes expected from the frozen search.
            a, b = -1, cap
            while b-a > 1:
                mid = (a+b)//2
                margin(mid)
                if mid < d:
                    a = mid
                else:
                    b = mid
    expect(report["forecast_met"], min(actual["corrected", 9, ()]) > 0, "Forecast")
    first = report["corrected"]["loss"]
    inspection = None
    if first:
        safe = []
        d = first["bound"]
        for flags in product((0, 1), repeat=8):
            keys = tuple(k for k, keep in zip(extra, flags) if keep)
            case = ("corrected", d, keys)
            expected.add(case)
            if min(actual[case]) > 0:
                safe.append(list(keys))
        size = min(map(len, safe))
        inspection = dict(bound=d, protected=len(safe), shortest=sorted(g for g in safe if len(g) == size),
                          singles={k: min(actual["corrected", d, (k,)]) for k in extra})
    expect(report["inspection"], inspection, "Inspection alternatives")
    expect(set(actual), expected, "Search coverage")


if __name__ == "__main__":
    require("S01", "S03")
    path = ROOT / "reports/puruchuco_additions.json"
    with path.with_suffix(".csv").open(encoding="utf8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    verify(json.loads(path.read_text(encoding="utf8")), rows)
    print(f"E14 verified {4*len(rows)} margins, both source checks and all threshold witnesses.")
