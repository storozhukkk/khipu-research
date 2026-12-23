"""E20. Score the sealed forecasts, then refit on omissions and palette shuffles."""
from collections import Counter, defaultdict
from fractions import Fraction
import json
from random import Random

from color_magnitude import ROOT, SITES, forecast

METHODS = ("majority", "layout", "color")


def rounded(x):
    return round(float(x), 8) if x is not None else None


def evaluate(rows, predictions, *, detail=False):
    # Rows are true classes, columns are guesses 0, 1, 2 and abstain.
    matrices = {m: [[0] * 4 for _ in range(3)] for m in METHODS}
    support = [0] * 3
    for row, prediction in zip(rows, predictions, strict=True):
        if row[:4] != prediction[:4]:
            raise ValueError("Wrong forecast key")
        true = int(row.total >= 10) + int(row.total >= 100)
        support[true] += 1
        for method, guess in zip(METHODS, prediction[4:7], strict=True):
            matrices[method][true][3 if guess is None else guess] += 1

    recalls = {}
    for method, matrix in matrices.items():
        recalls[method] = (sum(Fraction(matrix[i][i], n) for i, n in enumerate(support)) / 3
                           if all(support) else None)
    best = max(METHODS[:2], key=recalls.get) if all(support) else None
    gain = (recalls["color"] - recalls[best]) * 100 if best else None
    result = dict(positions=len(rows), records=len({r.kh for r in rows}),
                  blocks=len({r.block for r in rows}), support=support,
                  recalls={k: rounded(v) for k, v in recalls.items()}, best=best,
                  gain_pp=rounded(gain),
                  abstentions={m: sum(row[-1] for row in mat) for m, mat in matrices.items()})
    if detail:
        result["confusion"] = matrices
        result["fallback"] = {method: sum(p[i] for p in predictions)
                              for i, method in enumerate(("site", "layout", "color"), 7)}
    return result, gain


def shuffled(codes, groups, rng):
    out = codes.copy()
    for positions in groups:
        palette = [codes[i] for i in positions]
        rng.shuffle(palette)
        for i, code in zip(positions, palette, strict=True):
            out[i] = code
    return out


def null(rows, observed):
    groups = defaultdict(list)
    codes = [r.code for r in rows]
    for i, row in enumerate(rows):
        groups[row.kh, row.cluster].append(i)
    movable = [pos for pos in groups.values() if len({codes[i] for i in pos}) > 1]
    if not movable:
        raise ValueError("No movable palettes")
    rng = Random(2038)
    gains, changed, changed_groups = [], [], []
    for _ in range(99):
        draw = shuffled(codes, groups.values(), rng)
        moved = [a != b for a, b in zip(codes, draw, strict=True)]
        changed.append(sum(moved))
        changed_groups.append(sum(any(moved[i] for i in group) for group in movable))
        gains.append(evaluate(rows, forecast(rows, draw))[1])
    exceed = sum(g >= observed for g in gains)
    return dict(groups=len(groups), movable_groups=len(movable),
                movable_positions=sum(map(len, movable)), draws=len(gains),
                changed_groups=sum(changed_groups), changed_positions=sum(changed),
                changed_fraction=rounded(sum(changed) / (len(gains) * len(rows))),
                min_changed=min(changed), max_changed=max(changed),
                min_gain_pp=rounded(min(gains)), median_gain_pp=rounded(sorted(gains)[49]),
                max_gain_pp=rounded(max(gains)), ties_or_higher=exceed, p=(exceed + 1) / 100)


def refit(rows):
    return evaluate(rows, forecast(rows, [r.code for r in rows]))[0]


def score(rows, coverage, predictions, digest):
    main, gain = evaluate(rows, predictions, detail=True)
    if gain is None:
        raise ValueError("Missing class")
    control = null(rows, gain)
    report = dict(forecast_sha256=digest, coverage=coverage, primary=main, shuffle=control,
                  passes=gain >= 5 and control["ties_or_higher"] <= 4)
    for field in ("site", "series", "original"):
        report["omit_" + field] = {
            k: refit([r for r in rows if getattr(r, field) != k])
            for k in sorted({getattr(r, field) for r in rows})}

    def subset(field, value):
        indices = [i for i, r in enumerate(rows) if getattr(r, field) == value]
        return evaluate([rows[i] for i in indices], [predictions[i] for i in indices], detail=True)

    report["sites"] = {site: subset("site", site)[0] for site in SITES}
    sizes = Counter(r.block for r in rows)
    largest = min(sizes, key=lambda k: (-sizes[k], k))
    report["block_positions"] = sizes
    report["omit_largest"] = dict(block=largest, **refit([r for r in rows if r.block != largest]))
    blocks = {k: subset("block", k) for k in sizes}
    weakest = min(((delta, k) for k, (_, delta) in blocks.items() if delta is not None), default=None)
    report["worst"] = dict(block=weakest[1], **blocks[weakest[1]][0]) if weakest else None
    distinct = {}
    for row in rows:
        distinct.setdefault((row.kh, row.total), row)
    report["distinct"] = refit(list(distinct.values()))
    (ROOT / "reports/color_magnitude.json").write_text(
        json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf8", newline="\n")
