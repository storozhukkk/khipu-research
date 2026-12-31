"""Apply the locked necessary conditions, without constructing a partition."""

import argparse
import csv
from io import StringIO
import json

from . import structure
from .extract import ROSTER, extract
from .structure import PAIRS, require


def summary(series):
    """Series maps each eligible ordinal to an integer or an explicit unknown."""
    require(series and all(x is None or (type(x) is int and x >= 0) for x in series.values()),
            "Expected nonnegative readings or missing")
    known = {p: v for p, v in series.items() if v is not None}
    peak = max(known.values(), default=None)
    return dict(n=len(series), known=len(known), subtotal=sum(known.values()),
                total=sum(known.values()) if len(known) == len(series) else None,
                unknown=[p for p, v in series.items() if v is None],
                zeros=[p for p, v in known.items() if v == 0],
                max_known=peak, first_peak=min((p for p, v in known.items() if v == peak),
                                              default=None))


def excesses(inputs, limit):
    return [p for p, v in inputs.items() if v is not None and v > limit]


def actual(inputs, outputs):
    x, y = summary(inputs), summary(outputs)
    reasons = []
    over = None
    if y["total"] is not None:
        over = excesses(inputs, y["max_known"])
        if over:
            reasons.append("input_larger_than_any_output")
        if x["subtotal"] > y["total"]:
            reasons.append("known_inputs_exceed_total")
        if x["total"] is not None and x["total"] != y["total"]:
            reasons.append("unequal_totals")
    if reasons:
        status = "incompatible"
    elif x["unknown"] or y["unknown"]:
        status = "unresolved"
    else:
        status = "necessary_checks_pass"
    return dict(status=status, reasons=reasons, inputs=x, outputs=y, above_observed_max=over,
                minimum_required_in_unknown_outputs=(
                    max(0, x["subtotal"] - y["subtotal"]) if y["unknown"] else None))


def field_check(outputs, alternates, limit):
    breach = excesses(outputs, limit)
    alt_breach = excesses(alternates, limit)
    return dict(recorded="breach" if breach else
                "incomplete" if None in outputs.values() else "within",
                recorded_breach=breach, alternate_breach=alt_breach,
                suspended=bool(breach or alt_breach))


def bound(inputs, width, limit, drop_one=False):
    # Drop the largest known contribution only for the worst-case bound.
    # All unselected positions still belong to the roster.
    kept = dict(inputs)
    if drop_one:
        pos = summary(inputs)["first_peak"]
        if pos is not None:
            del kept[pos]
    x = summary(kept)
    over = excesses(kept, limit)
    higher = x["subtotal"] > width * limit
    return dict(known=x["known"], subtotal=x["subtotal"], max_known=x["max_known"],
                first_peak=x["first_peak"], above_cap=over, n_above=len(over),
                over_capacity=higher, status="incompatible_if_capped" if over or higher
                else "no_bound_violation")


def analyze(data, context, long, short, limit):
    def values(ur, key="value", strict=False, exclude_notes=False):
        return {r["p"]: r[key] if (not strict or r["core"]) and
                (not exclude_notes or not r["noted"]) else None
                for r in data if r["record"] == ur and r["kind"] == "ordinary"}

    x, y = values(long), values(short)
    xs, ys = values(long, strict=True), values(short, strict=True)
    require(len(x) == ROSTER[long][1] - int(long == "UR264") and len(y) == ROSTER[short][1],
            "Population drift")
    field = field_check(y, values(short, key="alt"), limit)
    result = dict(long=long, short=short, H=limit, mH=len(y) * limit,
                  field=field, recorded=actual(x, y), conservative=actual(xs, ys))
    if field["suspended"]:
        return result
    result["conditional"] = {}
    for label, sample in [("recorded", x), ("core", xs),
                          ("core_no_notes", values(long, strict=True, exclude_notes=True))]:
        layer = {"all": bound(sample, len(y), limit)}
        if context == "hall":
            layer["allow_one_connector"] = bound(sample, len(y), limit, True)
        result["conditional"][label] = layer
    return result


def build():
    files, records, groups = structure.build()
    data = extract(records, groups)
    report = {ctx: analyze(data, ctx, left, right, cap) for ctx, left, right, cap in PAIRS}
    out = StringIO()
    writer = csv.DictWriter(out, fieldnames=list(data[0]) + ["above_field_ceiling"],
                            lineterminator="\n")
    writer.writeheader()
    ceilings = {ur: cap for _, left, right, cap in PAIRS for ur in (left, right)}
    for row in data:
        value = row["value"]
        writer.writerow(dict(row, above_field_ceiling=None if value is None else
                             value > ceilings[row["record"]]))
    arithmetic = {"positions.csv": out.getvalue(),
                  "results.json": json.dumps(report, indent=2) + "\n"}
    structure.verify(arithmetic, structure.HISTORY["replay_sha256"])
    return files | arithmetic, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--details", action="store_true",
                        help="Save the four verified files under data/derived/inkawasi-summaries")
    args = parser.parse_args()
    files, report = build()
    if args.details:
        dest = structure.ROOT / "data/derived/inkawasi-summaries"
        dest.mkdir(parents=True, exist_ok=False)
        for name, body in files.items():
            (dest / name).write_bytes(body.encode())
    print("Verified both inputs and all four derived files.")
    for context, result in report.items():
        recorded = result["recorded"]
        x, y = recorded["inputs"], recorded["outputs"]
        over = recorded["above_observed_max"]
        count = "unknown" if over is None else f"{len(over)}/{x['n']}"
        status = ("suspended" if result["field"]["suspended"]
                  else result["conditional"]["core"]["all"]["status"])

        def show(side, key):
            return "unknown" if side["unknown"] else side[key]

        print(f"{context}: totals {show(x, 'total')} vs {show(y, 'total')}, "
              f"maxima {show(x, 'max_known')} vs {show(y, 'max_known')}, "
              f"{count} above output maximum")
        print(f"  recorded: {recorded['status']}, conservative: {result['conservative']['status']}, "
              f"core with ceiling {result['H']}: {status}")


if __name__ == "__main__":
    main()
