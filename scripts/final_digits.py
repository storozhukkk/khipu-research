"""E07. Equal-accession tests of pendant endings across full decimal blocks."""
from collections import Counter, defaultdict
from contextlib import closing
import csv
from fractions import Fraction
import hashlib
import json
import re
import sqlite3

from build import DB
from inputs import ROOT, require

FORECAST = ROOT / "experiments/E07-forecast.csv"
SHA = "9cab9ebd60dc7385944744d1b178a799131ecdebe4761f6adde4975dae69be87"


def screen(numbers):
    keys = {kh: re.sub("[^A-Z0-9]", "", (number or "").upper()) for kh, number in numbers.items()}
    freq = Counter(keys.values())
    return {kh: "no_digit" if not re.search("[0-9]", key) else
            "shared" if freq[key] > 1 else "unique" for kh, key in keys.items()}


def category(total, zeros):
    if total is None:
        return "no_knot"
    if total == 0:
        return "zero_sum"
    if zeros:
        return "mixed_in_range" if 23 <= total <= 992 else "mixed_outside"
    return "in_range" if 23 <= total <= 992 else "outside"


def profile(groups, *, pooled=False, detail=False, forecast=None):
    """Each group is one nonempty sequence of readings after any deduplication."""
    hist = [Counter(v % 10 for v in values) for values in groups.values()]
    n = sum(c.total() for c in hist)
    if not n:
        return {"records": 0, "readings": 0, "cw": None, "excess": None}
    counts = [sum(c[d] for c in hist) for d in range(10)]
    if pooled:
        p = [Fraction(count, n) for count in counts]
    else:
        p = [sum(Fraction(c[d], c.total()) for c in hist) / len(hist) for d in range(10)]
    base = (p[8] + p[2]) / 2
    excess = p[0] - base
    cw = p[9] * p[6] / (p[1] * p[4]) if p[1] and p[4] and p[6] else None
    out = dict(records=len(hist), readings=n, cw=round(float(cw), 8) if cw is not None else None,
               excess=round(float(excess), 8))
    if detail:
        out.update(counts=counts, shares=[round(float(x), 8) for x in p], flanks=round(float(base), 8))
    if forecast is not None:
        if len(hist) < 50 or cw is None:
            raise ValueError("Abstain: insufficient support for E07")
        out.update(nine_pass=cw <= forecast[9], zero_pass=excess >= forecast[0])
    return out


def analyze(db, forecast):
    rows = db.execute("""
        SELECT kh, museum_num, upper(substr(alias, 1, 2)), coalesce(archive_num, 0)
        FROM objects WHERE kh <> 'KH0473'
    """).fetchall()
    labels = screen({kh: num for kh, num, _, _ in rows})
    prefix = {kh: tag for kh, _, tag, _ in rows}
    archive = {kh: str(int(a)) if a else "unknown" for kh, _, _, a in rows}

    inventory = defaultdict(Counter)
    kept, broken, mixed, all_ids = (defaultdict(list) for _ in range(4))
    for kh, end, total, zeros in db.execute("""
        SELECT kh, termination, raw_sum, zero_knots FROM cords
        WHERE level = 1 AND kh <> 'KH0473'
    """):
        reason = category(total, zeros)
        if end == "K" and reason == "in_range":
            all_ids[kh].append(total)
        if labels[kh] != "unique":
            continue
        inventory[end or "unknown"][reason] += 1
        if end == "K" and reason == "in_range":
            kept[kh].append(total)
        elif end == "K" and reason == "mixed_in_range":
            mixed[kh].append(total)
        elif end in ("B", "C") and reason == "in_range":
            broken[kh].append(total)

    distinct = {kh: set(v) for kh, v in kept.items()}
    primary = profile(distinct, detail=True, forecast=forecast)
    primary["abstained"] = Counter(labels.values())["unique"] - len(distinct)

    def augmented(extra):
        return profile({kh: set(kept.get(kh, ())) | set(extra.get(kh, ()))
                        for kh in kept.keys() | extra.keys()})

    records = {kh: v for kh, v in distinct.items() if len(v) >= 10}

    # Maximize the within-record difference in shares. Break ties by KH.
    def counterexample(kh):
        values = records[kh]
        return Fraction(sum((v % 10 == 9) - (v % 10 == 1) for v in values), len(values))

    worst = max(sorted(records), key=counterexample, default=None)
    example = dict(kh=worst, **profile({worst: records[worst]}, detail=True)) if worst else None
    return dict(
        forecast_sha256=SHA, identity=Counter(labels.values()), terminations=inventory, primary=primary,
        pooled_distinct=profile(distinct, pooled=True),
        pooled_cords=profile(kept, pooled=True, detail=True), equal_with_repeats=profile(kept),
        all_ids=profile({kh: set(v) for kh, v in all_ids.items()}),
        broken_or_cut=profile({kh: set(v) for kh, v in broken.items()}, detail=True),
        including_damage=augmented(broken), including_mixed=augmented(mixed),
        under_ten=profile({kh: v for kh, v in distinct.items() if len(v) < 10}),
        ten_or_more=profile(records), counterexample=example,
        by_prefix={p: profile({k: v for k, v in distinct.items() if prefix[k] == p})
                   for p in set(prefix.values())},
        omit_archive={a: profile({k: v for k, v in distinct.items() if archive[k] != a})
                      for a in set(archive.values())},
    )


def main():
    require("S01")
    if hashlib.sha256(FORECAST.read_bytes()).hexdigest() != SHA:
        raise ValueError("Frozen E07 forecast changed")
    with FORECAST.open(encoding="ascii", newline="") as f:
        forecast = {int(r["ending"]): Fraction(r["threshold"]) for r in csv.DictReader(f)}
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as db:
        report = analyze(db, forecast)
    (ROOT / "reports/final_digits.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n")
    print("E07:", report["primary"])


if __name__ == "__main__":
    main()
