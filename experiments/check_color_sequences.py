"""Recount E21 from raw S01 with SQL groups, inverted support and column shuffles."""
from collections import Counter, defaultdict, deque
from contextlib import closing
from fractions import Fraction
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path
from random import Random
import sqlite3

from check_next_color_transfer import setup

ROOT = Path(__file__).resolve().parents[1]
SIZES = range(2, 6)


def extract(db):
    setup(db)  # E05 SQL eligibility and independent E19 family reconstruction
    batches = []
    columns = db.execute("""
        SELECT block,site,kh,width,g,slot,code
        FROM cells JOIN cohort USING(id) ORDER BY kh,width,g,slot
    """)
    for (block, site, _, _), rows in groupby(columns, lambda r: r[:4]):
        matrix = [tuple(r[6] for r in group) for _, group in groupby(rows, lambda r: r[4])]
        batches.append((block, site, matrix))
    excluded = db.execute("""
        SELECT excluded,count(*) FROM eligibility WHERE excluded IS NOT NULL GROUP BY excluded
    """)
    coverage = dict(records=db.execute("SELECT count(*) FROM sample").fetchone()[0],
                    groups=db.execute("SELECT count(*) FROM eligibility").fetchone()[0],
                    excluded=dict(excluded))
    return batches, coverage


def index(batches, n, variant=None):
    """Map a sequence to the families containing it, using shifted views of each group."""
    seen = defaultdict(set)
    totals = Counter()
    for f, site, rows in batches:
        for row in rows:
            for word in zip(*(row[i:] for i in range(n))):
                if variant == "mixed" and word.count(word[0]) == n:
                    continue
                if variant == "shape":
                    # Positions of first occurrence identify the same equality partition.
                    word = tuple(word.index(c) for c in word)
                seen[word].add(f)
                totals[f] += 1
    return seen, totals


def tally(seen, totals, training=None, excluded=None):
    support = training if training is not None else seen
    hits, distinct = Counter(), Counter()
    for word, holders in seen.items():
        distinct.update(holders)
        if training is None:
            if len(holders) > 2:
                hits.update(holders)
        else:
            for family in holders:
                if len(support[word] - (excluded or {family})) > 1:
                    hits[family] += 1
    rates = {f: Fraction(hits[f], distinct[f]) for f in distinct}
    result = dict(families=len(rates), windows=totals.total(), distinct=distinct.total(),
                  hits=hits.total(), rate=sum(rates.values()) / len(rates) if rates else None)
    return result, rates


def observed(batches, report):
    domains = {f for f, _, _ in batches}
    sites = {s for _, s, _ in batches}
    held = {s: {f for f, site, _ in batches if site == s} for s in sites}
    owners = {f: {f} for f in domains}
    truth = {n: index(batches, n) for n in SIZES}
    seal = {}
    for name, folds in (("site", held), ("family", owners)):
        seal[name] = {k: sorted(w for groups, _ in truth.values()
                                for w, fs in groups.items() if len(fs - omit) >= 2)
                      for k, omit in folds.items()}
    digest = sha256(json.dumps(seal, separators=(",", ":"), sort_keys=True).encode()).hexdigest()
    if digest != (ROOT / "experiments/E21-forecast.sha256").read_text().strip():
        raise ValueError("E21 dictionary mismatch")

    def profile(rows, variant=None):
        return {n: tally(*index(rows, n, variant))[0] for n in SIZES}

    report.update(forecast_sha256=digest, primary=profile(batches), mixed=profile(batches, "mixed"),
                  shape=profile(batches, "shape"), sites={}, omit_triple_rates={},
                  joined_L=profile([("L" if f == "KH0258" else f, s, rows)
                                    for f, s, rows in batches]))
    for s in sites:
        part = [row for row in batches if row[1] == s]
        report["sites"][s] = {
            key: {n: tally(*index(part, n), training=truth[n][0], excluded=omit)[0] for n in SIZES}
            for key, omit in (("family", None), ("withheld", held[s]))}
    triples, counts = truth[3]
    _, rates = tally(triples, counts)
    report["triple_families"] = dict(no_hits=list(rates.values()).count(0),
                                     all_hits=list(rates.values()).count(1),
                                     single_type_hits=sum(sum(f in owners for owners in triples.values()) == 1
                                                          for f in rates if rates[f] == 1))
    hardest = min(rates, key=lambda f: (rates[f], f))
    largest = min(counts, key=lambda f: (-counts[f], f))
    weakest = profile([b for b in batches if b[0] == hardest])
    report["hardest"] = dict(weakest[3], family=hardest, rate=rates[hardest],
                             hits=int(rates[hardest] * weakest[3]["distinct"]))
    for f in domains:
        rest = [b for b in batches if b[0] != f]
        report["omit_triple_rates"][f] = tally(*index(rest, 3))[0]["rate"]
        if f == largest:
            report["largest"] = dict(family=f, windows=counts[f], without=profile(rest))
    return truth


def shuffle_matrix(rows, name, rng, pools):
    def mix(pool):
        pools[len(set(pool)) > 1] += 1
        copy = list(pool)
        rng.shuffle(copy)
        return copy
    if name == "palette":
        return [mix(row) for row in rows]
    original = list(zip(*rows))
    if name == "slot":
        return list(zip(*(mix(col) for col in original)))
    columns = [original[0]]
    for before, after in zip(original, original[1:]):
        groups = defaultdict(list)
        for x, y in zip(before, after):
            groups[x].append(y)
        queues = {x: deque(mix(groups[x])) for x in sorted(groups)}
        columns.append([queues[x].popleft() for x in columns[-1]])
    return list(zip(*columns))


def controls(batches, truth, report):
    report.update(draws_per_control=499, controls={})
    passing, mobile = True, True
    for name, seed in (("palette", 2101), ("slot", 2102), ("pair", 2103)):
        rng = Random(seed)
        moves = []
        changed = Counter()
        rates = defaultdict(list)
        for _ in range(499):
            pools = Counter()
            draw = [(f, site, shuffle_matrix(rows, name, rng, pools)) for f, site, rows in batches]
            moves.append(sum(a != b for (_, _, before), (_, _, after) in zip(batches, draw)
                             for x, y in zip(before, after) for a, b in zip(x, y)))
            for n in SIZES:
                seen, totals = index(draw, n)
                changed[n] += seen != truth[n][0]
                rates[n].append(tally(seen, totals)[0]["rate"])
        lengths = {}
        for n, values in rates.items():
            obs = report["primary"][n]["rate"]
            ordered = sorted(values)
            gain = (obs - sum(values) / 499) * 100
            tail = len([v for v in values if v >= obs])
            lengths[n] = dict(changed_draws=changed[n], mean=sum(values) / 499,
                              lower=ordered[12], upper=ordered[486], gain_pp=gain,
                              ties_or_above=tail, p=(tail + 1) / 500,
                              adjusted=min(1, 12 * (tail + 1) / 500))
            if n == 3:
                passing &= gain >= 5 and 12 * (tail + 1) <= 25
                mobile &= changed[n] > 0
        report["controls"][name] = dict(pools=pools.total(), movable=pools[True],
                                        changed_positions=sum(moves), min_changed=min(moves),
                                        max_changed=max(moves), lengths=lengths)
    report["outcome"] = "positive" if passing else "negative"
    if not mobile or report["primary"][3]["families"] < 3:
        report["outcome"] = "inconclusive"


def main():
    src = ROOT / "data/raw/khipu.db"
    manifest = json.loads((ROOT / "data/manifest.json").read_text(encoding="utf8"))
    if sha256(src.read_bytes()).hexdigest() != next(i["sha256"] for i in manifest if i["source"] == "S01"):
        raise ValueError("Unexpected S01 checksum")
    with closing(sqlite3.connect(src.as_uri() + "?mode=ro", uri=True)) as db:
        batches, coverage = extract(db)
    report = dict(coverage=coverage, positions=sum(len(r) for _, _, rows in batches for r in rows))
    truth = observed(batches, report)
    controls(batches, truth, report)
    expected = json.loads(json.dumps(report, default=lambda x: round(float(x), 8)))
    if expected != json.loads((ROOT / "reports/color_sequences.json").read_bytes()):
        raise ValueError("E21 report differs from S01 recount")
    print("E21 verified prediction sets, coverage, omissions and all 1,497 shuffles from S01")


if __name__ == "__main__":
    main()
