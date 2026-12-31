"""Offline reconstruction from ordinal fields alone. No values, roles, sums or knots."""
import argparse
from collections import Counter, defaultdict
import csv
import io
from itertools import zip_longest
import json

from hashlib import sha256

from .extract import BASE, ROOT, build, path_name, require
from .inventory import check_inventory


def render(paths):
    """Each visit emits a complete preorder list, including the visited node."""
    ordered = sorted(paths)
    return [(p, q) for p in ordered for q in ordered if q[:len(p)] == p]


def spine(labels, n):
    """Each required pendant ordinal must occur in increasing order."""
    ways = [1] + [0] * n
    starts = []
    for i, token in enumerate(labels):
        require(token >= 1, "Invalid ordinal")
        if token <= n:
            ways[token] += ways[token-1]
        if token == len(starts) + 1 and token <= n:
            starts.append(i)
    require(ways[n] == 1 and starts[0] == 0, "Missing or ambiguous pendant sequence")
    return starts + [len(labels)]


def invert(tokens):
    """Exhaust ordered trees under one traversal, without accessing the reference paths."""
    # The first pass must be the preorder of the whole tree. The sum of path
    # lengths is necessary, since each ancestor (including self) emits a node.
    def extend(prefix, spent):
        if spent == len(tokens):
            flat = [path[-1] for head in prefix for path in prefix if path[:len(head)] == head]
            if flat == list(tokens):
                yield tuple(prefix)
            return
        last = prefix[-1]
        for size in range(1, len(last) + 1):
            if spent + size + 1 > len(tokens):
                break
            ordinal = 1 if size == len(last) else last[size] + 1
            if ordinal == tokens[len(prefix)]:
                following = last[:size] + (ordinal,)
                yield from extend(prefix + [following], spent + len(following))

    require(tokens, "Empty block")
    return list(extend([(tokens[0],)], 1))


def sensitivity(paths):
    """Post-review challenge. Keep the preorder pass, relax the repeat order."""
    ordered = sorted(paths)
    repeated = [p for p in ordered for _ in range(len(p)-1)]
    for index, p in enumerate(ordered + repeated):
        alternatives = sorted({q for q in ordered if q[-1] == p[-1]})
        yield p, alternatives, index >= len(ordered)


def labels_of(model):
    return [q[-1] for _, q in model]


def proposals(tree):
    ordered = sorted(tree)
    return {
        "flat": [p[-1] for p in ordered],
        "consecutive": [p[-1] for p in ordered for _ in range(len(p))],
        "subtrees": labels_of(render(tree)),
    }


def inspect(alias, item, key):
    name, kh, col, x, y = key
    labels, spans = item["positions"], item["spans_X"]
    require(spans == item["spans_Y"], "Disputed catalogue spans")
    n = spans[-1][1]
    starts = spine(labels, n)
    by_pendant = {i: j for j, (lo, hi) in enumerate(spans, 1) for i in range(lo, hi+1)}
    segments = []
    for j, (lo, hi) in enumerate(spans, 1):
        segments.append(dict(series=name, cluster=j, first_pendant=lo, last_pendant=hi,
                             first_row=starts[lo-1]+1, last_row=starts[hi],
                             docx_first_row=starts[lo-1]+6, docx_last_row=starts[hi]+5,
                             pendants=hi-lo+1, printed_rows=starts[hi]-starts[lo-1]))

    mapped, cords, exceptions, blocks = [], [], [], []
    counts = Counter()
    for pendant in range(1, n+1):
        lo, hi = starts[pendant-1:pendant+1]
        seq = labels[lo:hi]
        possible = invert(seq)
        require(len(possible) == 1, f"Nonunique tree {name} {pendant}: {len(possible)}")
        inferred, = possible
        left = sorted(p for p in x if p[0] == pendant)
        right = sorted(p for p in y if p[0] == pendant)
        require(tuple(left) == inferred, "Inferred shape not in X")
        same = left == right
        printed = render(inferred)
        require(labels_of(printed) == seq, "Round trip")
        require(len(left) == len(right), "Need separate alignment for unequal paths")
        alternative = labels_of(render(right))
        require(same == (seq == alternative), "Ambiguous edition")
        verified = "both" if same else "X_only"
        blocks.append(dict(series=name, pendant=pendant, cluster=by_pendant[pendant],
                           first_row=lo+1, last_row=hi, ordered_trees=len(possible),
                           paths=len(inferred), rows=len(seq), y_rows=len(alternative),
                           match=verified))
        if not same:
            first_diff = next(i for i, (a, b) in enumerate(zip_longest(seq, alternative), 1) if a != b)
            exceptions.append(dict(series=name, pendant=pendant, cluster=by_pendant[pendant],
                                   printed_start=lo+1, printed_end=hi,
                                   x_rows=len(seq), y_rows=len(alternative),
                                   first_different_row=lo+first_diff,
                                   x_paths=[path_name(p) for p in left],
                                   y_paths=[path_name(p) for p in right],
                                   printed_labels=seq, y_labels=alternative))
        challenge = list(sensitivity(inferred))
        require([p[-1] for p, _, _ in challenge] == seq, "Challenge incompatible")
        occurrences = defaultdict(list)
        for idx, (visit, target) in enumerate(printed, lo+1):
            path = path_name(target)
            occurrences[target].append(idx)
            counts[verified] += 1
            alt, possible_paths, is_repeat = challenge[idx-lo-1]
            candidates = " ".join(map(path_name, possible_paths))
            mapped.append(dict(series=name, kh=kh, row=idx, docx_row=idx+5,
                               docx_position_column=col+1, ordinal=labels[idx-1],
                               cluster=by_pendant[pendant], pendant=pendant,
                               visit=path_name(visit), path=path, level=len(target),
                               parent=path_name(target[:-1]) if len(target)>1 else "primary",
                               okr_cord_id=x[target], occurrence=len(occurrences[target]),
                               own_visit=int(visit == target), block_match=verified,
                               alternate_path=path_name(alt), changes_in_challenge=int(alt != target),
                               after_first_pass=int(is_repeat),
                               same_label_paths=candidates,
                               flexible_repeat=int(is_repeat and len(possible_paths)>1)))
        for path in inferred:
            positions = occurrences[path]
            require(len(positions) == len(path), "Lost occurrence")
            cords.append(dict(series=name, kh=kh, cluster=by_pendant[pendant],
                              path=path_name(path), level=len(path), okr_cord_id=x[path],
                              parent=path_name(path[:-1]) if len(path)>1 else "primary",
                              rows=" ".join(map(str, positions)), own_visit_row=positions[-1],
                              kfg_row_if_agreed=y[path] if same else "", block_match=verified))
    for g in segments:
        g["conflicted_pendants"] = " ".join(str(e["pendant"]) for e in exceptions if
                                             e["cluster"] == g["cluster"])
    # The complete alternative is kept, including every disputed branch.
    y_rows = [dict(series=name, workbook_row=y[p], path=path_name(p), level=len(p),
                   parent=path_name(p[:-1]) if len(p)>1 else "primary",
                   cluster=by_pendant[p[0]], block_match=blocks[p[0]-1]["match"]) for p in sorted(y)]
    require(len(cords) == len(x) and len(mapped) == len(labels), "Coverage")
    summary = dict(alias=alias, kh=kh, pendants=n, clusters=len(segments), printed=len(mapped),
                   paths=len(cords), deeper_paths=len(cords)-n, repeat_references=len(mapped)-len(cords),
                   levels_x=dict(Counter(map(len, x))), levels_y=dict(Counter(map(len, y))),
                   same_blocks=n-len(exceptions), same_block_rows=counts["both"],
                   disputed_rows=counts["X_only"], ordered_spines=1,
                   unique_conditional_trees=sum(b["ordered_trees"] == 1 for b in blocks),
                   changed_rows=[r["row"] for r in mapped if r["changes_in_challenge"]],
                   repeat_order_sensitive=sum(r["flexible_repeat"] for r in mapped),
                   label_collisions=sum(" " in r["same_label_paths"] for r in mapped),
                   disputed_clusters=sum(bool(g["conflicted_pendants"]) for g in segments),
                   comparisons={})
    for tag, tree in (("X", x), ("Y", y)):
        for rule, expected in proposals(tree).items():
            whole = list(zip_longest(labels, expected))
            summary["comparisons"][f"{tag}_{rule}"] = dict(
                length=len(expected), exact=labels == expected,
                first_difference=next((i for i,(a,b) in enumerate(whole,1) if a != b), None))
    return summary, (mapped, cords, y_rows, segments, blocks, exceptions)


def csv_data(rows):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def pretty(data):
    return (json.dumps(data, indent=2) + "\n").encode("utf-8")


def compile_outputs(from_catalogues=False):
    packet, keys = build(from_catalogues)
    check_inventory()
    details = {}
    tables = [[] for _ in range(6)]
    for alias, key in keys.items():
        record, tab = inspect(alias, packet[alias], key)
        details[key[0]] = record
        for dest, values in zip(tables, tab, strict=True):
            dest.extend(values)
    files = ("rows.csv", "cords.csv", "alternative.csv", "clusters.csv", "blocks.csv")
    outputs = {f: csv_data(data) for f, data in zip(files, tables[:-1], strict=True)}
    totals = {field: sum(d[field] for d in details.values()) for field in
              ("printed", "pendants", "deeper_paths", "paths", "repeat_references", "clusters",
               "same_blocks", "same_block_rows", "disputed_rows", "unique_conditional_trees")}
    totals["changed_in_challenge"] = sum(len(d["changed_rows"]) for d in details.values())
    for stat in ("repeat_order_sensitive", "label_collisions", "disputed_clusters"):
        totals[stat] = sum(d[stat] for d in details.values())
    outputs["summary.json"] = pretty(dict(totals=totals, series=details))
    outputs["differences.json"] = pretty(tables[-1])
    return outputs


def verify(outputs):
    digests = json.loads((BASE / "tables.json").read_text(encoding="utf8"))
    require({f: sha256(v).hexdigest() for f, v in outputs.items() if f.endswith(".csv")} == digests,
            "Derived structure changed")
    for name in ("summary.json", "differences.json"):
        require(outputs[name] == (BASE / name).read_bytes(), "Different " + name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalogues-only", action="store_true",
                        help="Compare a candidate layout against the archived input digest")
    parser.add_argument("--export", action="store_true", help="Write tables in dist/inkawasi-structure")
    args = parser.parse_args()
    outputs = compile_outputs(args.catalogues_only)
    verify(outputs)
    if args.export:
        destination = ROOT / "dist" / "inkawasi-structure"
        destination.mkdir(parents=True, exist_ok=False)
        for name, content in outputs.items():
            (destination / name).write_bytes(content)
    print("Checked archived layout digest" if args.catalogues_only else "Checked original supplement")
    print(json.loads(outputs["summary.json"])["totals"])


if __name__ == "__main__":
    main()
