"""E21. Score family coverage and rebuild support under three conditional controls."""
from collections import Counter, defaultdict
from fractions import Fraction
import json
from random import Random
from statistics import mean

from color_sequences import LENGTHS, ROOT, SITES, windows

SEEDS = {"palette": 2101, "slot": 2102, "pair": 2103}
DRAWS = 499


def shape(word):
    """Label colors by order of first occurrence within a window."""
    labels = {}
    return tuple(labels.setdefault(code, len(labels)) for code in word)


def collect(matrices, mode="exact"):
    found = {n: defaultdict(set) for n in LENGTHS}
    counts = {n: Counter() for n in LENGTHS}
    for m in matrices:
        for n in LENGTHS:
            bag = found[n][m.family]
            for row in m.rows:
                for word in windows(row, n):
                    if mode == "mixed" and len(set(word)) == 1:
                        continue
                    counts[n][m.family] += 1
                    bag.add(shape(word) if mode == "shape" else word)
    return {n: ({f: s for f, s in found[n].items() if s}, counts[n]) for n in LENGTHS}


def fractions(bags, predictions=None):
    if predictions is None:
        # Each test type accounts for exactly one vote. Remove it before requiring two others.
        votes = Counter(word for words in bags.values() for word in words)
        recurrent = {word for word, count in votes.items() if count >= 3}
    return {f: Fraction(len(words & (recurrent if predictions is None else predictions[f])),
                        len(words)) for f, words in bags.items()}


def summarize(bags, counts, predictions=None):
    rates = fractions(bags, predictions)
    return dict(families=len(rates), windows=counts.total(), distinct=sum(map(len, bags.values())),
                hits=sum(int(rate * len(bags[f])) for f, rate in rates.items()),
                rate=mean(rates.values()) if rates else None)


def profile(matrices, *, predictions=None, mode="exact"):
    return {n: summarize(bags, counts, predictions)
            for n, (bags, counts) in collect(matrices, mode).items()}


def pools(rows, control):
    """Partition each matrix into exchangeable cells in the order fixed by the plan."""
    if control == "palette":
        for i, row in enumerate(rows):
            yield [(i, j) for j in range(len(row))]
    else:
        for j in range(int(control == "pair"), len(rows[0])):
            indices = defaultdict(list)
            for i, row in enumerate(rows):
                indices[row[j - 1] if control == "pair" else None].append((i, j))
            for k in sorted(indices):
                yield indices[k]


def shuffle(rows, control, rng):
    out = [list(r) for r in rows]
    for cells in pools(rows, control):
        codes = [rows[i][j] for i, j in cells]
        rng.shuffle(codes)
        if control == "pair":
            i, j = cells[0]
            prev = rows[i][j - 1]
            cells = [(h, j) for h, r in enumerate(out) if r[j - 1] == prev]
        for (i, j), code in zip(cells, codes, strict=True):
            out[i][j] = code
    return tuple(map(tuple, out))


def calibration(rates, observed):
    ordered = sorted(rates)
    higher = sum(x >= observed for x in rates)
    p = Fraction(higher + 1, len(rates) + 1)
    baseline = mean(rates)
    return dict(mean=baseline, lower=ordered[12], upper=ordered[-13],
                gain_pp=100 * (observed - baseline), ties_or_above=higher,
                p=p, adjusted=min(1, 12 * p))


def control_run(matrices, original, control):
    rng = Random(SEEDS[control])
    trials = {n: [] for n in LENGTHS}
    sizes = Counter()
    for m in matrices:
        for cells in pools(m.rows, control):
            sizes[len({m.rows[i][j] for i, j in cells}) > 1] += 1
    changed = Counter()
    moved = []
    for _ in range(DRAWS):
        draw = [m._replace(rows=shuffle(m.rows, control, rng)) for m in matrices]
        moved.append(sum(x != y for m, d in zip(matrices, draw)
                         for a, b in zip(m.rows, d.rows) for x, y in zip(a, b)))
        for n, (bags, _) in collect(draw).items():
            changed[n] += bags != original[n][0]
            trials[n].append(mean(fractions(bags).values()))

    by_length = {}
    for n, rates in trials.items():
        obs = mean(fractions(original[n][0]).values())
        by_length[n] = dict(changed_draws=changed[n], **calibration(rates, obs))
    return dict(pools=sizes.total(), movable=sizes[True], changed_positions=sum(moved),
                min_changed=min(moved), max_changed=max(moved), lengths=by_length)


def decision(controls, families):
    triples = [c["lengths"][3] for c in controls.values()]
    if families < 3 or any(not c["changed_draws"] for c in triples):
        return "inconclusive"
    if all(c["gain_pp"] >= 5 and c["adjusted"] <= Fraction(1, 20) for c in triples):
        return "positive"
    return "negative"


def score(matrices, coverage, predictions, digest):
    families = {f: set(v) for f, v in predictions["family"].items()}
    primary = profile(matrices, predictions=families)
    if primary != profile(matrices):
        raise ValueError("Training set and full-count calculation disagree")
    original = collect(matrices)
    controls = {name: control_run(matrices, original, name) for name in SEEDS}
    sites = {}
    for site in SITES:
        local = [m for m in matrices if m.site == site]
        site_dict = dict.fromkeys(families, set(predictions["site"][site]))
        sites[site] = dict(family=profile(local, predictions=families),
                           withheld=profile(local, predictions=site_dict))
    bags, counts = original[3]
    rates = fractions(bags, families)
    hardest = min(rates, key=lambda k: (rates[k], k))
    largest = min(counts, key=lambda k: (-counts[k], k))
    omissions = {f: profile([m for m in matrices if m.family != f])[3]["rate"] for f in families}
    joined = [m._replace(family="L") if m.kh == "KH0258" else m for m in matrices]
    report = dict(
        forecast_sha256=digest, coverage=coverage, positions=sum(len(row) for m in matrices for row in m.rows),
        primary=primary, sites=sites, mixed=profile(matrices, mode="mixed"),
        shape=profile(matrices, mode="shape"), joined_L=profile(joined),
        triple_families=dict(no_hits=sum(v == 0 for v in rates.values()),
                             all_hits=sum(v == 1 for v in rates.values()),
                             single_type_hits=sum(v == 1 and len(bags[f]) == 1 for f, v in rates.items())),
        largest=dict(family=largest, windows=counts[largest],
                     without=profile([m for m in matrices if m.family != largest])),
        hardest=dict(family=hardest, **summarize({hardest: bags[hardest]},
                     Counter({hardest: counts[hardest]}), families)),
        omit_triple_rates=omissions, controls=controls, draws_per_control=DRAWS,
        outcome=decision(controls, len(bags)))
    (ROOT / "reports/color_sequences.json").write_text(
        json.dumps(report, indent=2, sort_keys=True, default=lambda x: round(float(x), 8)) + "\n",
        encoding="utf8", newline="\n")
    print("E21", report["outcome"], "on", len(bags), "families with triples")
