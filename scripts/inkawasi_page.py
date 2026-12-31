"""Project the four published Inkawasi reports onto the dashboard."""
from scripts.public_data import public_file, read_json, rows

STRUCTURE = "docs/inkawasi/structure/summary.json"
RESULTS = "docs/inkawasi/arithmetic/results.json"
OUTCOMES = "docs/inkawasi/arithmetic/outcomes.csv"
ALIGNMENTS = "docs/inkawasi/alignment/alignments.csv"
STABILITY = "docs/inkawasi/alignment/stability.json"
SUMMARIES = "docs/inkawasi/summaries/README.md"
INKAWASI_INPUTS = (STRUCTURE, RESULTS, OUTCOMES, ALIGNMENTS, STABILITY, SUMMARIES)

SERIES = ("UR267A", "UR267B", "UR275", "UR268")
PAIRS = {"1": ("UR267A", "UR255"), "2": ("UR267B", "UR256")}


def _count(value):
    if type(value) is not int or not 0 <= value < 2**53:
        raise ValueError("Invalid Inkawasi count")
    return value


def _arithmetic(root, series, report):
    groups = {name: {} for name in SERIES}
    statuses = {
        ("scored", "True", "True", "True"): "strict",
        ("scored", "True", "False", "False"): "balanced",
        ("scored", "False", "True", "False"): "mismatch",
        ("scored", "False", "False", "False"): "mismatch",
        ("short", "", "", ""): "unscored",
        ("disputed", "", "", ""): "unscored",
        ("unreadable", "", "", ""): "unscored",
    }
    for row in rows(root, OUTCOMES):
        if row["rule"] != "primary":
            continue
        name, unit = row["series"], int(row["unit"])
        status = tuple(row[key] for key in ("status", "balanced", "fixed_ok", "strict"))
        if name not in groups or unit in groups[name] or status not in statuses:
            raise ValueError("Invalid or duplicate primary Inkawasi group")
        groups[name][unit] = statuses[status]

    for name, units in groups.items():
        total = _count(series[name]["clusters"])
        if len(units) != total or any(i not in units for i in range(1, total + 1)):
            raise ValueError(f"Missing or unexpected catalogue group for {name}")
        ordered = [units[i] for i in range(1, total + 1)]
        strict = ordered.count("strict")
        counts = dict(total=total, scored=total - ordered.count("unscored"),
                      balanced=strict + ordered.count("balanced"), strict=strict)
        primary = report[name]["catalogue"]["primary"]
        if any(_count(primary[key]) != value for key, value in counts.items()):
            raise ValueError(f"Primary outcomes disagree with totals for {name}")
        yield dict(id=name, groups=ordered, **counts)


def _alignment(root):
    stability = read_json(root, STABILITY)
    selected = {pair: {} for pair in PAIRS}
    for row in rows(root, ALIGNMENTS):
        if (row["mask"], row["model"]) != ("window", "tree"):
            continue
        pair, direction = row["pair"], row["direction"]
        if pair not in PAIRS or direction not in ("forward", "reverse") or direction in selected[pair]:
            raise ValueError("Invalid or duplicate Inkawasi alignment")
        counts = {key: _count(int(row[key])) for key in ("maximum", "alignments", "forced")}
        if (not counts["alignments"] or counts["forced"] > counts["maximum"]
                or counts["forced"] != len(stability[pair][f"outside_{direction}"])):
            raise ValueError(f"Inconsistent Inkawasi alignment for pair {pair}")
        selected[pair][direction] = counts

    for pair, (left, right) in PAIRS.items():
        links = stability[pair]
        # A single count can describe both directions only while their stable links agree.
        if (not isinstance(links["stable_both"], list)
                or not links["stable_forward"] == links["stable_both"] == links["stable_reverse"]):
            raise ValueError(f"Report stable links separately by direction for pair {pair}")
        if len(selected[pair]) != 2:
            raise ValueError(f"Missing alignment direction for pair {pair}")
        yield dict(left=left, right=right, stable=len(links["stable_both"]), **selected[pair])


def _summaries(root):
    # Only the report tables are public. The replay's detailed records stay local.
    lines = public_file(root, SUMMARIES).read_text(encoding="utf8").splitlines()

    def table(header):
        matches = [i for i, line in enumerate(lines) if line.strip() == header]
        if len(matches) != 1:
            raise ValueError(f"Expected one Inkawasi summary table with header {header}")
        values = {}
        for line in lines[matches[0] + 2:]:
            if not line.startswith("|"):
                break
            key, corridor, hall = (cell.strip() for cell in line.strip("|").split("|"))
            if key in values:
                raise ValueError(f"Duplicate summary row {key}")
            values[key] = (corridor, hall)
        return values

    def number(cell):
        value = _count(int(cell.replace(",", "")))
        if cell not in (str(value), f"{value:,}"):
            raise ValueError("Invalid summary number")
        return value

    recorded = table("| Check | Corridor · UR260 → UR259 | Hall · UR264 → UR265 |")
    retained = table("| Check | Corridor | Hall |")
    for i, (long, short) in enumerate((("UR260", "UR259"), ("UR264", "UR265"))):
        inputs, outputs = map(number, recorded["Input sum / output sum"][i].split(" / "))
        peak, _ = map(number, recorded["Largest input / output"][i].split(" / "))
        yield dict(long=long, short=short, input=inputs, output=outputs, peak=peak,
                   knownInput=number(retained["Retained inputs and subtotal"][i].split(" · ")[1]),
                   knownOutput=number(retained["Retained outputs and subtotal"][i].split(" · ")[1]),
                   unknownOutputs=number(retained["Unknown outputs"][i]))


def inkawasi(root):
    report = read_json(root, STRUCTURE)
    fields = ("printed", "pendants", "deeper_paths", "paths", "repeat_references", "disputed_clusters")
    structure = {key: _count(report["totals"][key]) for key in fields}
    if (structure["pendants"] + structure["deeper_paths"] != structure["paths"]
            or structure["paths"] + structure["repeat_references"] != structure["printed"]):
        raise ValueError("Inconsistent Inkawasi path totals")
    results = read_json(root, RESULTS)
    repeats = results["ALL"]["different_rhs_matches"]
    return dict(structure=structure, arithmetic=list(_arithmetic(root, report["series"], results)),
                repeated={key: _count(repeats[key]) for key in ("lines_only", "distinct_only", "neither")},
                alignment=list(_alignment(root)), summaries=list(_summaries(root)))
