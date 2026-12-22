"""Compare submitted and reproduced metrics in a GitHub Actions job summary."""
from html import escape
from math import isfinite
import re


def _text(value):
    # Keep PR-supplied fields on one line and inside their Markdown table cell.
    text = escape(" ".join(str(value).split()), quote=False)
    return re.sub(r"[\\|`\[\]*_~@]", lambda m: f"&#{ord(m[0])};", text)


def _metric(value, path):
    if not isinstance(path, str) or not path.strip():
        raise ValueError("Expected a metric path")
    for key in path.split("."):
        if isinstance(value, dict) and key and key in value:
            value = value[key]
        elif isinstance(value, list) and key.isdecimal() and int(key) < len(value):
            value = value[int(key)]
        else:
            raise ValueError(f"Missing metric {path!r}")
    if (value is None or isinstance(value, (list, dict))
            or isinstance(value, float) and not isfinite(value)
            or isinstance(value, str) and not value.strip()):
        raise ValueError(f"Expected a scalar metric at {path!r}")
    return value


def render(rows, *, inputs, tests):
    """Render only after all reports, second calculations and tests have passed."""
    if not rows or inputs < 1 or tests < 1:
        raise ValueError("Missing experiments, inputs or tests")
    lines = [
        "## Research CI", "",
        f"**{inputs} input checksums verified** · **{tests} tests passed**", "",
        "Each experiment reproduced its reports and passed a second calculation "
        "on the same records. These checks supply no independent observations.", "",
    ]
    for spec, submitted, reproduced in rows:
        study = _text(spec["id"])
        report = spec["reports"][0]
        if report not in submitted or report not in reproduced or not spec["metrics"]:
            raise ValueError(f"{study} is missing a report or metrics")
        lines.extend([
            f"### {study} · {_text(spec['title'])}", "",
            f"**Reported outcome** · {_text(spec['outcome'])}", "",
            f"**Baseline** · {_text(spec['baseline'])}", "",
            "| Metric | Submitted | Reproduced |",
            "| --- | ---: | ---: |",
        ])
        for label, path in spec["metrics"].items():
            before = _metric(submitted[report], path)
            after = _metric(reproduced[report], path)
            if type(before) is not type(after) or before != after:
                raise ValueError(f"{study} differs at {path!r}")
            lines.append(f"| {_text(label)} | {_text(before)} | {_text(after)} |")
        lines.extend(["", f"**Limitation** · {_text(spec['limitation'])}", ""])
    return "\n".join(lines)
