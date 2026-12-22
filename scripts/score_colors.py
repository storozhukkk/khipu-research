"""E02 evaluation. Called only after checking the local forecast and its digest."""
import hashlib
import itertools
import json
import math
import random
from collections import Counter, defaultdict
from fractions import Fraction

from color_transfer import METHODS, colors, pendants, period, predict
from inputs import ROOT

TRIALS = 9999
SEED = 20261222


def totals(predictions, answers):
    """Keys are offsets in the full test sequence, including skipped matches."""
    return {method: sum(predictions[i][j] == y for i, y in answers.items())
            for j, method in enumerate(METHODS)}


def cells(s):
    blocks = defaultdict(list)
    for i, (a, _) in enumerate(s.pairs):
        if s.source[i]:
            blocks[i < s.cut, a.group, a.end].append(i)
    return [idx for idx in blocks.values() if len({s.source[i] for i in idx}) > 1]


def reveal(db, s):
    test = s.pairs[s.cut:]
    name = s.name.split("-")[1]
    codes, flags = colors(db, name, {b.group for _, b in test})
    answers, relaxed, exclusions = {}, {}, Counter()
    predictions = predict(s, s.source)
    usage, correct = Counter(), Counter()
    paired = Counter()
    position_only_by_slot = Counter()
    for i, (_, b) in enumerate(test):
        if not s.source[s.cut+i]:
            exclusions["A_" + s.flags[s.cut+i]] += 1
            continue
        if b.id in codes:
            relaxed[i] = codes[b.id]
        if b.id in flags:
            exclusions["B_" + flags[b.id]] += 1
            continue
        answers[i] = y = codes[b.id]
        _, position, _, identity, dictionary, rule = predictions[i]
        if position == y and dictionary == y:
            paired["both"] += 1
        elif position == y:
            paired["position_only"] += 1
            position_only_by_slot[b.slot] += 1
        elif dictionary == y:
            paired["dictionary_only"] += 1
        else:
            paired["neither"] += 1
        if rule == "mapped":
            rule = "unchanged" if identity == dictionary else "substitution"
        usage[rule] += 1
        correct[rule] += dictionary == y

    examples = [y for x, y in zip(s.source, s.train) if x and y]
    _, training_flags = colors(db, name, {b.group for _, b in s.pairs[:s.cut]})
    train_exclusions = Counter()
    for i, (_, b) in enumerate(s.pairs[:s.cut]):
        if s.flags[i]:
            train_exclusions["A_" + s.flags[i]] += 1
        elif b.id in training_flags:
            train_exclusions["B_" + training_flags[b.id]] += 1
    positions = "".join(f"{a.pos},{b.pos}\n" for a, b in s.pairs)
    movable = [i for cell in cells(s) for i in cell]
    info = dict(
        family=s.family, alignment_sha256=hashlib.sha256(positions.encode()).hexdigest(),
        train_matches=s.cut, train_eligible=len(examples), train_exclusions=train_exclusions,
        test_matches=len(test), paired=paired, position_only_by_slot=position_only_by_slot,
        period=period(examples) if examples else None,
        issued=sum(p[-1] != "abstain" for p in predictions),
        eligible=len(answers), exclusions=exclusions, hits=totals(predictions, answers),
        dictionary_uses=usage, dictionary_hits=correct,
        relaxed=dict(eligible=len(relaxed), hits=totals(predictions, relaxed)),
        movable_train=sum(i < s.cut for i in movable),
        movable_test=sum(i >= s.cut for i in movable),
        movable_scored=sum(i - s.cut in answers for i in movable),
        ends=Counter(c.end or "unspecified" for i in answers for c in test[i]),
    )
    return info, answers


def aggregate(rows):
    """Pool hits inside each block. Preserve zeros in the method counts."""
    families = defaultdict(Counter)
    for family, n, hits in rows:
        if n:
            families[family].update(hits)
            families[family]["n"] += n
    return dict(families)


def compare(blocks):
    means = {m: sum(Fraction(b[m], b["n"]) for b in blocks) / len(blocks) for m in METHODS}
    best = max(METHODS[:-1], key=means.get)
    return means["dictionary"] - means[best], best, {m: float(v) for m, v in means.items()}


def resample(blocks):
    n = len(blocks)
    gains = sorted(compare(draw)[0] for draw in itertools.product(blocks, repeat=n))
    return [float(gains[math.ceil(q*len(gains))-1]) for q in (0.025, 0.975)]


def null_test(samples, answers, observed):
    rng = random.Random(SEED)
    designs = [(s, cells(s), answers[s.name]) for s in samples]
    tail = 0
    for _ in range(TRIALS):
        rows = []
        for s, groups, ys in designs:
            xs = s.source.copy()
            for indices in groups:
                values = [xs[i] for i in indices]
                rng.shuffle(values)
                for i, v in zip(indices, values):
                    xs[i] = v
            rows.append((s.family, len(ys), totals(predict(s, xs), ys)))
        gain = compare(list(aggregate(rows).values()))[0]
        tail += gain >= observed
    return dict(seed=SEED, trials=TRIALS, at_least_observed=tail, p=(1+tail)/(1+TRIALS))


def evaluate(db, samples, excluded, digest):
    pairs, answers = {}, {}
    for s in samples:
        pairs[s.name], answers[s.name] = reveal(db, s)
    families = aggregate((p["family"], p["eligible"], p["hits"]) for p in pairs.values())
    if not families:
        raise ValueError("No scorable families")
    blocks = list(families.values())
    gain, best, accuracy = compare(blocks)
    omit = {k: float(compare([v for f, v in families.items() if f != k])[0])
            for k in families if len(blocks) > 1}
    relaxed = aggregate((p["family"], p["relaxed"]["eligible"], p["relaxed"]["hits"])
                        for p in pairs.values())
    extra, winner, rates = compare(list(relaxed.values()))
    control = null_test(samples, answers, gain)
    objects = sorted({kh for pair in pairs for kh in pair.split("-")})
    report = dict(
        forecast_sha256=digest, screened_out=excluded, pairs=pairs, families=families,
        numeric_screen={kh: Counter(c.reason for c in pendants(db, kh)) for kh in objects},
        pooled={k: sum(b[k] for b in blocks) for k in (*METHODS, "n")},
        accuracy=accuracy, best=best, gain=float(gain), omit=omit,
        percentile95=resample(blocks), null=control,
        relaxed=dict(families=relaxed, gain=float(extra), best=winner, accuracy=rates),
        passes=(len(blocks) >= 3 and gain >= Fraction(1, 20)
                and min(omit.values()) > 0 and control["p"] <= 0.05),
    )
    (ROOT / "reports/color_transfer.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n")
    for k in ("pooled", "accuracy", "gain", "omit", "percentile95", "null", "passes"):
        print(k, report[k])
