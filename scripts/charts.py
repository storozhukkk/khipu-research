"""Resolve dashboard plots from selected scalars in the primary study report."""
import re

from scripts.ci.summary import _metric

# Consecutive integers beyond this range can collapse to one value in the browser.
MAX_SAFE_INTEGER = 2**53 - 1


def _integer(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _value(report, path, scale):
    value = _metric(report, path)
    if scale == "profile":
        if _integer(value) and abs(value) > MAX_SAFE_INTEGER:
            return str(value)
        return value

    # Exact counts in some reports are stored as decimal strings.
    if scale == "count" and isinstance(value, str) and re.fullmatch(r"0|[1-9][0-9]*", value):
        value = int(value)
    if not (isinstance(value, float) or _integer(value) and abs(value) <= MAX_SAFE_INTEGER):
        raise ValueError(f"Expected a browser-safe number at {path!r}")
    if scale == "count" and (not _integer(value) or value < 0):
        raise ValueError(f"Expected a nonnegative integer at {path!r}")
    if scale == "fraction" and not 0 <= value <= 1:
        raise ValueError(f"Expected a fraction between zero and one at {path!r}")
    return value


def _rows(report, paths, scale):
    if not isinstance(paths, dict) or not paths:
        raise ValueError("Expected a nonempty mapping of labels to report paths")
    for label, path in paths.items():
        if not isinstance(label, str) or not label.strip():
            raise ValueError("Expected a nonempty metric label")
        yield {"label": label, "value": _value(report, path, scale)}


def _chart(spec, report):
    if not isinstance(spec, dict) or spec.keys() - {"title", "note", "scale", "values", "total"}:
        raise ValueError("Expected a chart with only title, note, scale, values and optional total")
    for key in ("title", "note"):
        if not isinstance(spec.get(key), str) or not spec[key].strip():
            raise ValueError(f"Expected a nonempty {key}")
    scale = spec.get("scale")
    if scale not in ("count", "fraction", "number"):
        raise ValueError("Expected scale count, fraction or number")
    rows = list(_rows(report, spec.get("values"), scale))
    chart = {"title": spec["title"], "note": spec["note"], "scale": scale, "rows": rows}
    if "total" in spec:
        if scale != "count":
            raise ValueError("Only counts support a total")
        total = spec["total"]
        if isinstance(total, str):
            total = _metric(report, total)
        if not _integer(total) or not 0 < total <= MAX_SAFE_INTEGER:
            raise ValueError("Expected a positive integer total or a path to one")
        if any(row["value"] > total for row in rows):
            raise ValueError("A plotted count exceeds the total")
        chart["total"] = total
    return chart


def study_data(spec, report):
    """Use independent scales unless the contributor explicitly groups comparable values."""
    rows = list(_rows(report, spec["metrics"], "profile"))
    metrics = {row["label"]: row["value"] for row in rows}
    if "charts" not in spec:
        charts = [{
            "title": "Reported metrics", "scale": "profile", "rows": rows,
            "note": "Each numeric metric has its own scale. Compare values only when their units match.",
        }]
    else:
        if not isinstance(spec["charts"], list) or not spec["charts"]:
            raise ValueError(f"{spec['id']} needs a nonempty charts list or no charts field")
        charts = []
        for index, definition in enumerate(spec["charts"], 1):
            try:
                charts.append(_chart(definition, report))
            except ValueError as error:
                raise ValueError(f"{spec['id']} chart {index}: {error}") from error
    return {"metrics": metrics, "charts": charts}
