"""E23. Evaluate fixed forecasts and matched permutations."""
from collections import Counter, defaultdict
from fractions import Fraction
import json
from random import Random

from subsidiary_links import ROOT, METHODS, decide, features, vote


def rounded(value):
    return round(float(value), 8) if value is not None else None


def accuracy(tp, tn, pos, neg):
    if pos and neg:
        return (Fraction(tp, pos) + Fraction(tn, neg)) / 2


def assess(rows, predictions, *, all_models=False):
    pos = sum(r.child for r in rows)
    neg = len(rows) - pos
    metrics, rates = {}, {}
    for name, predicted in zip(METHODS, zip(*predictions), strict=True):
        counts = Counter((r.child, guess) for r, guess in zip(rows, predicted, strict=True))
        tp, fp = counts[1, True], counts[0, True]
        tn, fn = counts[0, False], counts[1, False]
        rates[name] = accuracy(tp, tn, pos, neg)
        metrics[name] = dict(tp=tp, fp=fp, tn=tn, fn=fn, abstained=len(rows)-tp-fp-tn-fn,
                             precision=rounded(tp / (tp + fp)) if tp + fp else None,
                             recall=rounded(tp / pos) if pos else None,
                             balanced=rounded(rates[name]))
    best = max(METHODS[:-1], key=rates.get) if pos and neg else None
    gain = 100 * (rates["PCTA"] - rates[best]) if best else None
    result = dict(n=len(rows), positive=pos, negative=neg, best=best, gain_pp=rounded(gain),
                  full=metrics["PCTA"])
    if all_models:
        result["alternatives"] = {k: metrics[k] for k in METHODS[:-1]}
    elif best:
        result["baseline"] = metrics[best]
    return result, gain


def refit(rows, attrs):
    """Subtract excluded counts from corpus counts for each new assignment."""
    positive = sum(r.child for r in rows)
    sizes = defaultdict(lambda: [0, 0])
    tables = [defaultdict(lambda: [0, 0]) for _ in range(6)]
    local = defaultdict(lambda: [defaultdict(lambda: [0, 0]) for _ in range(6)])
    for r, x in zip(rows, attrs, strict=True):
        sizes[r.block][0] += r.child
        sizes[r.block][1] += 1
        for shared, group, key in zip(tables, local[r.block], x, strict=True):
            shared[key][0] += r.child
            shared[key][1] += 1
            group[key][0] += r.child
            group[key][1] += 1
    models = {}
    for block, (held_pos, held_size) in sizes.items():
        n, yes = len(rows) - held_size, positive - held_pos
        cols = []
        for shared, group in zip(tables, local[block]):
            cols.append({k: vote(shared[k][0] - h, shared[k][1] - m, yes, n)
                         for k, (h, m) in group.items()})
        models[block] = (yes * 2 > n, cols) if n else None
    out = []
    for r, x in zip(rows, attrs):
        model = models[r.block]
        if model is None:
            out.append((None,) * len(METHODS))
        else:
            majority, (w, s, p, c, t, a) = model
            out.append(decide(majority, w[x[0]], s[x[1]], p[x[2]], c[x[3]], t[x[4]], a[x[5]]))
    return out


def matched(rows):
    strata = defaultdict(list)
    for i, r in enumerate(rows):
        strata[r.kh, r.width, r.slot, r.damaged].append(i)
    return [strata[key] for key in sorted(strata)]


def permute(attrs, strata, rng):
    # Complete feature rows can move as width and slot are constant within a stratum.
    shuffled = attrs.copy()
    for members in strata:
        values = [attrs[i] for i in members]
        rng.shuffle(values)
        for i, x in zip(members, values, strict=True):
            shuffled[i] = x
    return shuffled


def null(rows, predictions, observed):
    attrs = [features(r) for r in rows]
    if refit(rows, attrs) != predictions:
        raise ValueError("Refit disagrees with the sealed forecasts")
    strata = matched(rows)
    movable = [s for s in strata if len({attrs[i] for i in s}) > 1]
    if not movable:
        raise ValueError("No movable profiles")
    rng, draws, changed = Random(2341), [], []
    for _ in range(99):
        shuffled = permute(attrs, strata, rng)
        changed.append(sum(x != y for x, y in zip(shuffled, attrs)))
        draws.append(assess(rows, refit(rows, shuffled))[1])
    higher = sum(g >= observed for g in draws)
    return dict(strata=len(strata), movable=len(movable), movable_rows=sum(map(len, movable)),
                draws=len(draws), ties_or_higher=higher, p=(1 + higher) / 100,
                changed=sum(changed), min_changed=min(changed), max_changed=max(changed),
                low_pp=rounded(min(draws)), median_pp=rounded(sorted(draws)[49]),
                high_pp=rounded(max(draws)))


def size_band(r):
    return "1-24" if r.size < 25 else "25-99" if r.size < 100 else "100+"


def split(rows, predictions, key):
    indices = defaultdict(list)
    for i, r in enumerate(rows):
        indices[key(r)].append(i)
    return {name: assess([rows[i] for i in ix], [predictions[i] for i in ix])
            for name, ix in indices.items()}


def rerun(rows):
    return assess(rows, refit(rows, [features(r) for r in rows]), all_models=True)[0]


def score(rows, coverage, family, sites, digest):
    primary, gain = assess(rows, family, all_models=True)
    control = null(rows, family, gain)
    blocks = split(rows, family, lambda r: r.block)
    largest = min(blocks, key=lambda k: (-blocks[k][0]["n"], k))
    worst = min((v, k) for k, (_, v) in blocks.items() if v is not None)[1]
    # Delete test rows only. The separate largest-block check also rebuilds training.
    omissions = []
    for k in blocks:
        cohort, preds = zip(*((r, p) for r, p in zip(rows, family) if r.block != k))
        omissions.append(assess(cohort, preds)[1])
    coverage.update(eligible_records=len({r.kh for r in rows}), eligible_blocks=len(blocks),
                    widths=len({r.width for r in rows}), slots=len({r.slot for r in rows}),
                    layouts=len({(r.width, r.slot) for r in rows}), colors=len({r.color for r in rows}),
                    twist=Counter(r.twist for r in rows), attachment=Counter(r.attachment for r in rows),
                    damaged=sum(r.damaged for r in rows))
    report = dict(forecast_sha256=digest, coverage=coverage, family=primary,
                  site_transfer=assess(rows, sites, all_models=True)[0], shuffle=control,
                  passes=gain >= 2 and control["ties_or_higher"] <= 4,
                  worst=dict(block=worst, **blocks[worst][0]),
                  largest=dict(block=largest, **blocks[largest][0]),
                  omission_range_pp=[rounded(min(omissions)), rounded(max(omissions))],
                  without_largest=rerun([r for r in rows if r.block != largest]),
                  without_damage=rerun([r for r in rows if not r.damaged]),
                  omit_series={s: rerun([r for r in rows if r.current != s])
                               for s in sorted({r.current for r in rows})})
    for name, pred, group in [
        ("by_site", family, lambda r: r.site),
        ("transfer_by_site", sites, lambda r: r.site),
        ("by_size", family, size_band),
        ("by_original_series", family, lambda r: r.original),
    ]:
        report[name] = {k: v[0] for k, v in split(rows, pred, group).items()}
    (ROOT / "reports/subsidiary_links.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n")
