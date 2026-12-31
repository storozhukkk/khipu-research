"""Replay a retrospective check of four published series. Read-only and offline."""

from collections import Counter, defaultdict
from itertools import groupby
import json
import re

from .boundaries import BASE, PAPER, SERIES, HELD, STRUCTURE, as_csv, inputs, need, readcsv, text


def number(raw):
    if re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)", raw.strip()):
        return int(raw.replace(",", ""))
    return None


def source():
    series, table, frozen = inputs()
    for s, rows in series.items():
        j, _ = SERIES[s]
        for row in rows:
            cells = table[int(row["docx_row"]) - 1]
            row.update(
                raw=text(cells[j + 1]), annotation=text(cells[j + 2]), held=(s, int(row["cluster"])) in HELD
            )
            need(bool(row["annotation"]) == row["mark"], "Marker drift")
    return series, frozen


def reconcile(rows, key="path"):
    groups = defaultdict(list)
    for r in rows:
        groups[r[key]].append(r)
    out = {}
    for p, copies in groups.items():
        raw = [r["raw"] for r in copies]
        vals = list(map(number, raw))
        known = {n for n in vals if n is not None}
        state = (
            "conflict"
            if len(known) > 1
            else "unreadable"
            if None in vals
            else "consistent"
            if len(vals) > 1
            else "single"
        )
        out[p] = dict(
            copies=len(raw),
            first=vals[0],
            last=vals[-1],
            state=state,
            value=vals[0] if state in ("single", "consistent") else None,
            subtotal_possible=False,
        )
    for p, part in out.items():
        if part["state"] != "conflict":
            continue
        kids = [d["value"] for q, d in out.items() if "s" in q and q.rsplit("s", 1)[0] == p]
        if kids and None not in kids:
            amounts = {number(r["raw"]) for r in groups[p]} - {None}
            part["subtotal_possible"] = any(a != b and a + sum(kids) == b for a in amounts for b in amounts)
    return out


def amounts(rows, ledger, key="path", reading="value", printed=False):
    if printed:
        return [number(r["raw"]) for r in rows]
    return [ledger[p][reading] for p in dict.fromkeys(r[key] for r in rows)]


def evaluate(values, fixed, *, held=False, marker=1, blocked=""):
    # Keep unscorable distinct from failures, including every partial window.
    state = (
        "disputed"
        if held
        else blocked or ("short" if len(values) < 3 else "unreadable" if None in values else "scored")
    )
    ok = state == "scored"
    if ok:
        need(0 < marker < len(values), "Invalid fixed index")
    first = values[0] if values else None
    b = values[marker] if 0 < marker < len(values) else None
    rhs = sum(values[1:]) if ok else None
    return dict(
        status=state,
        terms=len(values),
        opening=first,
        second_or_marked=b,
        rhs=rhs,
        difference=first - rhs if ok else None,
        fixed_ok=(b == fixed) if ok else None,
        balanced=(first == rhs) if ok else None,
        strict=(first == rhs and b == fixed) if ok else None,
    )


def identify(s, unit, rows, variant):
    return dict(
        series=s,
        unit=unit,
        rule=variant,
        start=int(rows[0]["row"]),
        end=int(rows[-1]["row"]),
        first_pendant=int(rows[0]["pendant"]),
        last_pendant=int(rows[-1]["pendant"]),
        any_dispute=any(r["held"] for r in rows),
    )


def clusters(s, rows, book, alt):
    _, fixed = SERIES[s]
    catalog = [c for c in readcsv("clusters.csv", STRUCTURE) if c["series"] == s]
    sets = [(int(g), list(rr)) for g, rr in groupby(rows, lambda r: r["cluster"])]
    for (unit, group), c in zip(sets, catalog, strict=True):
        need(
            unit == int(c["cluster"])
            and group[0]["row"] == c["first_row"]
            and group[-1]["row"] == c["last_row"],
            "Bad cluster span",
        )
        roots = [r for r in group if r["level"] == "1"]
        need(len(roots) == int(c["pendants"]), "Bad root count")
        main = amounts(group, book)
        variants = {
            "primary": main,
            "pendants": amounts(roots, book),
            "printed": amounts(group, book, printed=True),
            "first": amounts(group, book, reading="first"),
            "last": amounts(group, book, reading="last"),
            "no_zero": main,
            "inclusive": main,
            "inclusive_alternate": amounts(group, alt, "alternate_path"),
            "inclusive_alternate_first": amounts(group, alt, "alternate_path", "first"),
            "inclusive_alternate_last": amounts(group, alt, "alternate_path", "last"),
        }
        for rule, values in variants.items():
            info = identify(s, unit, group, rule)
            held = info["any_dispute"] and not rule.startswith("inclusive")
            flag = (
                "zero_set_aside"
                if rule == "no_zero" and len(main) >= 3 and None not in main and 0 in main
                else ""
            )
            yield dict(
                **info, branches=len(main) - len(roots), **evaluate(values, fixed, held=held, blocked=flag)
            )


def triples(s, rows, book):
    roots = [r for r in rows if r["level"] == "1"]
    need([int(r["pendant"]) for r in roots] == list(range(1, len(roots) + 1)), "Pendant order")
    for start in range(0, len(roots), 3):
        group = roots[start : start + 3]
        info = identify(s, start // 3 + 1, group, "triple")
        yield dict(**info, **evaluate(amounts(group, book), SERIES[s][1], held=info["any_dispute"]))


def author(s, rows, book, alt, spans, catalog):
    _, fixed = SERIES[s]
    by_start = {r["start"]: r["unit"] for r in catalog}
    by_end = {r["end"]: r["unit"] for r in catalog}
    for g in spans:
        window = rows[g["first"] - 1 : g["last"]]
        need(window[0]["role"] == "A", "Start drift")
        printed_sum = window[-1]["annotation"] if g["closed"] else ""
        annotated = number(printed_sum)
        match = by_start.get(g["first"])
        same = match is not None and match == by_end.get(g["last"])
        for method in ("marked", "printed", "keep_grey", "omit_grey", "inclusive", "inclusive_alternate"):
            info = identify(s, g["proposal"], window, method)
            use_alt = method == "inclusive_alternate"
            ledger, key = (alt, "alternate_path") if use_alt else (book, "path")
            part = [r for r in window if method != "omit_grey" or r["role"] != "g"]
            marked = [r for r in part if r["role"] == "F"]
            paths = [r[key] for r in part]
            distinct = list(dict.fromkeys(paths))
            flag = ""
            marker = -1
            if not g["closed"]:
                flag = "unclosed"
            elif "g" in g["roles"] and method not in ("keep_grey", "omit_grey"):
                flag = "unkeyed_grey"
            elif len(marked) != 1 or marked[0][key] == paths[0]:
                flag = "fixed_role_ambiguous"
            elif len(distinct) < 3:
                flag = "short"
            else:
                marker = part.index(marked[0]) if method == "printed" else distinct.index(marked[0][key])
            split = any(ledger[p]["copies"] > paths.count(p) for p in distinct)
            vals = amounts(part, ledger, key, printed=method == "printed")
            result = evaluate(
                vals,
                fixed,
                marker=marker,
                blocked=flag,
                held=info["any_dispute"] and not method.startswith("inclusive"),
            )
            verifiable = result["status"] == "scored" and annotated is not None
            yield dict(
                **info,
                **result,
                closed=bool(g["closed"]),
                roles=g["roles"],
                starts_cluster=g["first"] in by_start,
                ends_cluster=g["last"] in by_end,
                same_cluster=match if same else None,
                split_path=split,
                fixed_index=marker + 1 if marker > 0 else None,
                annotation=printed_sum,
                annotation_equals_opening=result["opening"] == annotated if verifiable else None,
                annotation_equals_rhs=result["rhs"] == annotated if verifiable else None,
            )


def scored(calls):
    return [r for r in calls if r["status"] == "scored"]


def summarize(calls):
    usable = scored(calls)
    worst = max((r for r in usable if not r["balanced"]), key=lambda r: abs(r["difference"]), default=None)
    return dict(
        total=len(calls),
        statuses=dict(Counter(c["status"] for c in calls)),
        scored=len(usable),
        balanced=sum(c["balanced"] for c in usable),
        fixed=sum(c["fixed_ok"] for c in usable),
        strict=sum(c["strict"] for c in usable),
        wrong_fixed_only=sum(c["balanced"] and not c["fixed_ok"] for c in usable),
        arithmetic_misses=sum(not c["balanced"] for c in usable),
        worst={k: worst[k] for k in ("series", "unit", "difference")} if worst else None,
    )


def compare(target, reference, keys=("first_pendant",)):
    def index(items):
        usable = scored(items)
        out = {tuple(a[k] for k in ("series", *keys)): a for a in usable}
        need(len(out) == len(usable), "Ambiguous paired comparison")
        return out

    a, b = index(target), index(reference)
    common = a.keys() & b.keys()

    def counts(field):
        pairs = Counter((a[k][field], b[k][field]) for k in common)
        return dict(
            both=pairs[True, True],
            primary_only=pairs[True, False],
            baseline_only=pairs[False, True],
            neither=pairs[False, False],
        )

    return dict(shared=len(common), balanced=counts("balanced"), strict=counts("strict"))


def compare_sums(marked, printed):
    # A diagnostic on the same closed spans. No selection of a preferred total.
    alternate = {(r["series"], r["unit"]): r for r in printed}
    for r in marked:
        if r["annotation_equals_rhs"] is None:
            continue
        other = alternate[r["series"], r["unit"]]
        need(
            other["annotation_equals_rhs"] is not None
            and all(r[k] == other[k] for k in ("start", "end", "annotation", "opening")),
            "Unpaired sum",
        )
        unique, lines = r["annotation_equals_rhs"], other["annotation_equals_rhs"]
        match = (
            "both"
            if unique and lines
            else "distinct_only"
            if unique
            else "lines_only"
            if lines
            else "neither"
        )
        yield dict(
            series=r["series"],
            proposal=r["unit"],
            start=r["start"],
            end=r["end"],
            different=r["rhs"] != other["rhs"],
            matches=match,
            equals_opening=r["annotation_equals_opening"],
        )


def rotations(calls):
    group = scored(calls)
    for offset in range(1, len(group)):
        same = [r["rhs"] == group[(i + offset) % len(group)]["opening"] for i, r in enumerate(group)]
        yield dict(
            series=group[0]["series"],
            offset=offset,
            usable=len(group),
            balanced=sum(same),
            strict=sum(hit and r["fixed_ok"] for hit, r in zip(same, group, strict=True)),
        )


def role_stats(calls):
    checked = [c for c in calls if c["annotation_equals_rhs"] is not None]
    return dict(
        start_matches=sum(c["starts_cluster"] for c in calls),
        closed_end_matches=sum(c["ends_cluster"] and c["closed"] for c in calls),
        same_spans=sum(c["same_cluster"] is not None and c["closed"] for c in calls),
        unclosed=sum(not c["closed"] for c in calls),
        split_paths=sum(c["split_path"] for c in calls),
        strict_in_second=sum(c["strict"] and c["fixed_index"] == 2 for c in scored(calls)),
        checked_sums=len(checked),
        matched_sums=sum(c["annotation_equals_rhs"] for c in checked),
        sums_equal_opening=sum(c["annotation_equals_opening"] for c in checked),
        fully_confirmed=sum(c["annotation_equals_rhs"] and c["strict"] for c in checked),
        question_marks=sum(c["annotation"] == "?" for c in calls),
    )


def make_results():
    series, spans = source()
    table, primary, props, trip, shifts = [], [], [], [], []
    all_rows, orphans = [], []
    summaries = {}
    for s in SERIES:
        rows = series[s]
        book = reconcile(rows)
        alt = reconcile(rows, "alternate_path")
        need(book.keys() == alt.keys(), "Traversal changed set of paths")
        for key, ledger in [("path", book), ("alternate_path", alt)]:
            for info in ledger.values():
                table.append(
                    dict(
                        series=s,
                        traversal=key,
                        state=info["state"],
                        subtotal_possible=info["subtotal_possible"],
                    )
                )
        groups = list(clusters(s, rows, book, alt))
        primary.extend(groups)
        main = [r for r in groups if r["rule"] == "primary"]
        windows = [g for g in spans if g["series"] == s]
        authors = list(author(s, rows, book, alt, windows, main))
        props.extend(authors)
        owned = {i for g in windows for i in range(g["first"], g["last"] + 1)}
        all_rows.extend(rows)
        orphans.extend(r for i, r in enumerate(rows, 1) if i not in owned)
        trip.extend(triples(s, rows, book))
        shifts.extend(rotations(main))
    need(
        len(primary) == 10 * 114
        and len(props) == 6 * 100
        and len(all_rows) == 606
        and len(table) == 2 * 513,
        "Incomplete audit",
    )
    checks = list(
        compare_sums(
            [r for r in props if r["rule"] == "marked"], [r for r in props if r["rule"] == "printed"]
        )
    )
    differences = [r for r in checks if r["different"]]
    for s in [*SERIES, "ALL"]:

        def pick(items, method=None):
            return [
                r
                for r in items
                if (r["series"] == s or s == "ALL") and (method is None or r["rule"] == method)
            ]

        main = pick(primary, "primary")
        roles = pick(props, "marked")
        triples_only = [t for t in pick(trip) if t["terms"] == 3]
        subs = [r for r in main if r["branches"]]
        sums = [r for r in pick(all_rows) if r["annotation"]]

        def by_rule(source_rows):
            return {
                method: summarize(pick(source_rows, method))
                for method in sorted({r["rule"] for r in source_rows})
            }

        rot = pick(shifts)
        path_states = {}
        for key in ("path", "alternate_path"):
            paths = [r for r in pick(table) if r["traversal"] == key]
            path_states[key] = dict(Counter(r["state"] for r in paths))
        summaries[s] = dict(
            path_states=path_states,
            possible_subtotals=sum(r["subtotal_possible"] for r in pick(table)),
            catalogue=by_rule(primary),
            authors=by_rule(props),
            marked=role_stats(roles),
            total_sum_marks=len(sums),
            questions=sum(r["annotation"] == "?" for r in sums),
            orphan_rows=len(pick(orphans)),
            orphan_sum_marks=sum(bool(r["annotation"]) for r in pick(orphans)),
            branches=summarize(subs),
            plain=summarize([r for r in main if not r["branches"]]),
            versus_pendants=compare(main, pick(primary, "pendants")),
            branches_versus_pendants=compare(subs, pick(primary, "pendants")),
            versus_printed=compare(main, pick(primary, "printed")),
            versus_author_start=compare(main, roles, ("start",)),
            versus_author_span=compare(main, roles, ("start", "end")),
            checked_annotation_matches=dict(Counter(r["matches"] for r in pick(checks))),
            different_rhs_matches=dict(Counter(r["matches"] for r in pick(differences))),
            triples=summarize(triples_only),
            leftovers=sum(t["terms"] for t in pick(trip) if t["terms"] < 3),
            versus_triples=compare(main, triples_only),
            alternatives={
                n: dict(
                    second_count=sum(c["second_or_marked"] == n for c in scored(main)),
                    balanced=sum(c["second_or_marked"] == n and c["balanced"] for c in scored(main)),
                )
                for n in (17, 30)
            },
            rotations=(
                {
                    k: dict(mean=sum(r[k] for r in rot) / len(rot), maximum=max(r[k] for r in rot))
                    for k in ("strict", "balanced")
                }
                if rot and s != "ALL"
                else None
            ),
        )
    # Use explicit public fields. Raw amounts and annotations stay in memory.
    fields = ("series", "rule", "unit", "start", "end", "status", "balanced", "fixed_ok", "strict")
    outcomes = [{k: r[k] for k in fields} for r in primary + props if r["rule"] in ("primary", "marked")]
    public_checks = [
        {k: r[k] for k in ("series", "proposal", "start", "end", "matches", "equals_opening")}
        for r in differences
    ]
    records = {"outcomes.csv": outcomes, "rotations.csv": shifts, "different_sums.csv": public_checks}
    files = {name: as_csv(rows) for name, rows in records.items()}
    files["results.json"] = (json.dumps(summaries, indent=2) + "\n").encode()
    return files, summaries


def main():
    if not PAPER.is_file() or not STRUCTURE.is_dir():
        raise SystemExit(
            f"See docs/inkawasi/arithmetic/README.md for data/raw/{PAPER.name} "
            "and the local dist/inkawasi-structure export."
        )
    outputs, results = make_results()
    for name, data in outputs.items():
        need((BASE / name).read_bytes() == data, "Changed output: " + name)
    for s, obj in results.items():
        cluster = obj["catalogue"]["primary"]
        marked = obj["authors"]["marked"]
        print(
            s,
            f"catalogue {cluster['strict']}/{cluster['scored']} of {cluster['total']},",
            f"marked {marked['strict']}/{marked['scored']} of {marked['total']} strict",
        )
    print("Exploratory checks with differing totals", results["ALL"]["different_rhs_matches"])


if __name__ == "__main__":
    main()
