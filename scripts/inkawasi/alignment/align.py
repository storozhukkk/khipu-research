"""Compare ordered lists of structural keys. No encoded amounts enter the matcher."""

from collections import Counter

from .extract import encode, require, tocsv

MODELS = ("tree", "count", "pattern", "literal", "edges", "spacing", "okr", "spans")
MASKS = ("full", "window", "expanded")
DIRECTIONS = ("forward", "reverse")


def pattern(codes):
    index = {}
    return tuple(index.setdefault(x, len(index)) for x in codes)


def select(group, mask, model, reverse=False):
    """Return a match key or the first applicable exclusion, in coverage-table order."""
    if not group["ordinary"]:
        return None, "landmark"
    if mask != "full" and group[mask]:
        return None, "exposed"
    if model != "okr" and not group["same_span"]:
        return None, "span_dispute"
    if model not in ("okr", "spans") and not group["same_tree"]:
        return None, "tree_dispute"
    if model in ("edges", "spacing") and not group[model]:
        return None, "edge_filter"
    step = -1 if reverse else 1
    shape = tuple(group["shape"][::step])
    if model in ("literal", "pattern"):
        if not group["colors"]:
            return None, "unclear_color"
        color = tuple(group["colors"][::step])
        return (shape, color if model == "literal" else pattern(color)), ""
    return (len(shape) if model in ("count", "spans") else shape), ""


def chains(left, right):
    """An edge is an ordered index pair. Each matching has exactly one last edge."""
    edges = [(i, j) for i, x in enumerate(left) for j, y in enumerate(right) if x == y]

    def best(items):
        size, n = 0, 1
        for length, count in items:
            if length > size:
                size, n = length, count
            elif length == size:
                n += count
        return size, n

    def scan(direction):
        done = {}
        for i, j in edges[::direction]:
            size, n = best(
                v
                for (a, b), v in done.items()
                if direction * (i - a) > 0 and direction * (j - b) > 0
            )
            done[i, j] = size + 1, n
        return done

    before, after = scan(1), scan(-1)
    size, count = best(before.values())
    support = {
        e: before[e][1] * after[e][1] for e in edges if before[e][0] + after[e][0] - 1 == size
    }
    require(sum(support.values()) == count * size, "Inconsistent edge counts")
    return size, count, support


def analyze(data, pair, mask, model, direction):
    meta = dict(pair=pair, mask=mask, model=model, direction=direction)
    sides = ["L" + pair, "R" + pair]
    active, reasons = {}, {}
    for side in sides:
        rev = side.startswith("R") and direction == "reverse"
        active[side] = {}
        for g in data[side][:: (-1 if rev else 1)]:
            key, why = select(g, mask, model, rev)
            if why:
                reasons[side, g["id"]] = why
            else:
                active[side][g["id"]] = key
    a, b = (active[s] for s in sides)
    u, v = list(a), list(b)
    size, count, support = chains(list(a.values()), list(b.values()))
    weights = {(u[i], v[j]): w for (i, j), w in support.items()}
    forced = {e for e, w in weights.items() if w == count}
    rank = set(zip(u, v))
    left_counts, right_counts = Counter(a.values()), Counter(b.values())
    unique = {
        (i, j)
        for i, x in a.items()
        for j, y in b.items()
        if x == y and left_counts[x] == right_counts[x] == 1
    }
    result = dict(
        **meta,
        left=len(u),
        right=len(v),
        maximum=size,
        alignments=count,
        forced=len(forced),
        possible_edges=len(weights),
        rank_pairs=len(rank),
        rank_compatible=sum(a[i] == b[j] for i, j in rank),
        forced_at_rank=len(forced & rank),
        unique_no_order=len(unique),
        forced_unique_no_order=len(unique & forced),
        # When a link is dropped, the remaining edges still form a valid matching.
        required_if_one_less=0,
    )
    ledger = []
    for idx, s in enumerate(sides):
        states = Counter()
        for g in data[s]:
            k = g["id"]
            links = sorted((e[1 - idx], w) for e, w in weights.items() if e[idx] == k)
            skip = count - sum(w for _, w in links)
            require(skip >= 0, "Overlapping partner counts")
            excluded = reasons.get((s, k))
            if excluded:
                state = excluded
            elif not links:
                state = "unmatched"
            elif len(links) == 1 and not skip:
                state = "forced"
            else:
                state = "ambiguous"
            states[state] += 1
            ledger.append(
                dict(
                    **meta,
                    side=s,
                    cluster=k,
                    state=state,
                    possible=" ".join(f"{j}@{w}" for j, w in links),
                    skipped_in=skip if not excluded else "",
                    partner_without_order=next((e[1 - idx] for e in unique if e[idx] == k), ""),
                )
            )
        prefix = ("left", "right")[idx] + "_"
        for name in (
            "forced",
            "ambiguous",
            "unmatched",
            "landmark",
            "exposed",
            "span_dispute",
            "tree_dispute",
            "unclear_color",
            "edge_filter",
        ):
            result[prefix + name] = states[name]
        require(
            sum(states[n] for n in ("forced", "ambiguous", "unmatched")) == len(active[s]),
            "Incomplete coverage",
        )
        require(states["forced"] == len(forced), "Asymmetric matching")
    return result, ledger, forced


def run(data):
    rows, ledger, summary = [], [], {}
    for pair in ("1", "2"):
        sets = {}
        for mask in MASKS:
            for model in MODELS:
                for direction in DIRECTIONS:
                    row, log, forced = analyze(data, pair, mask, model, direction)
                    rows.append(row)
                    ledger.extend(log)
                    sets[mask, model, direction] = forced

        def common(masks, models, directions):
            keep = set.intersection(
                *(sets[t, m, d] for t in masks for m in models for d in directions)
            )
            return [list(edge) for edge in sorted(keep)]

        tests = ("tree", "count", "pattern", "edges")
        summary[pair] = {
            "outside_forward": common(["window"], ["tree"], ["forward"]),
            "outside_reverse": common(["window"], ["tree"], ["reverse"]),
            "outside_both": common(["window"], ["tree"], DIRECTIONS),
            "tree_all_masks_forward": common(MASKS, ["tree"], ["forward"]),
            "tree_all_masks_reverse": common(MASKS, ["tree"], ["reverse"]),
            "tree_all_masks_both": common(MASKS, ["tree"], DIRECTIONS),
            "stable_forward": common(MASKS, tests, ["forward"]),
            "stable_reverse": common(MASKS, tests, ["reverse"]),
            "stable_both": common(MASKS, tests, DIRECTIONS),
        }
    return {
        "alignments.csv": tocsv(rows),
        "partners.csv": tocsv(ledger),
        "stability.json": encode(summary),
    }
