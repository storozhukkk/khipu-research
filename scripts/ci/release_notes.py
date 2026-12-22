"""Generate release notes from the checked-out studies, replay evidence and Git history."""
from pathlib import Path
import re
import subprocess
from textwrap import shorten

from scripts import pages
from scripts.ci.summary import _text

REPO = "https://github.com/storozhukkk/khipu-research"
VERSION = r"v[0-9]+\.[0-9]+\.[0-9]+"


def _plain(value, width=160):
    """Keep contributed labels and subjects on one line, outside Markdown links."""
    text = shorten(str(value), width=width, placeholder="…")
    text = re.sub(r":(?=//)|(?<=www)\.|(?<!&)#(?=[0-9])", lambda m: f"&#{ord(m[0])};",
                  _text(text), flags=re.I)
    return shorten(text, width=width * 2, placeholder="…")


def _changes(root, sha, previous):
    rev = f"refs/tags/{previous}..{sha}" if previous else sha
    log = subprocess.check_output(
        ["git", "log", "--first-parent", "--no-show-signature", "-n", "8",
         "-z", "--format=%H%x00%s%x00%b", rev, "--"], cwd=root,
    ).decode("utf8", errors="replace")
    fields = iter(log.split("\0")[:-1])
    for commit, subject, body in zip(fields, fields, fields, strict=True):
        merge = re.match(r"Merge pull request #([0-9]+) from ", subject)
        if merge:
            number = merge[1]
            link = f"[PR #{number}]({REPO}/pull/{number})"
            subject = body.strip().split("\n", 1)[0] or "Merge research changes"
        else:
            link = f"[`{commit[:7]}`]({REPO}/commit/{commit})"
        title = re.sub(r"^\[(?:TOOLS|DOCS|[A-Z][0-9]+)\]\s+", "", subject)
        yield f"- {link} · {_plain(title, 110)}"


def _highlight(study, source):
    chart = study["charts"][0]
    values = []
    for row in chart["rows"][:5]:
        value = row["value"]
        if chart["scale"] == "fraction":
            if 0 < value < 0.0001:
                value = "<0.01%"
            elif 0.9999 < value < 1:
                value = ">99.99%"
            else:
                value = f"{value:.2%}"
        elif "total" in chart:
            value = f"{value}/{chart['total']}"
        values.append(f"{_plain(row['label'], 48)} **{_plain(value, 32)}**")
    study_id = study["id"]
    link = f"[{study_id} · {_plain(study['title'], 100)}]({source}/experiments/{study_id}.md)"
    note = study["limitation"]
    if study["outcome"] == "reproduction" and chart["scale"] != "profile":
        note = chart["note"]
    return (f"| {link} · {study['outcome'].capitalize()} | "
            f"{_plain(chart['title'], 80)} · {', '.join(values)} | {_plain(note, 210)} |")


def render(root: Path, *, tag: str, sha: str, run_id: str, summary: str, previous: str | None) -> str:
    """Describe the same revision that supplied the successful full replay."""
    if not re.fullmatch(VERSION, tag) or previous is not None and not re.fullmatch(VERSION, previous):
        raise ValueError("Expected vMAJOR.MINOR.PATCH release tags")
    if not re.fullmatch("[0-9a-f]{40}", sha) or not re.fullmatch("[0-9]+", run_id):
        raise ValueError("Expected a commit SHA and run ID")
    root = root.resolve()
    data = pages.dashboard(root)
    studies = data["studies"]
    counts = re.search(r"^\*\*([1-9][0-9]*) input checksums verified\*\* · "
                       r"\*\*([1-9][0-9]*) tests passed\*\*$", summary, re.M)
    ids = re.findall(r"^### (E[0-9]+) · ", summary, re.M)
    if (not counts or int(counts[1]) != len(pages.read_json(root, "data/manifest.json"))
            or sorted(ids) != sorted(study["id"] for study in studies)):
        raise ValueError("Research CI summary does not cover this release")

    source = f"{REPO}/blob/{sha}"
    history = f"{REPO}/compare/{previous}...{sha}" if previous else f"{REPO}/commits/{sha}"
    lines = [
        f"Khipu Research {tag} brings together **{len(studies)} experiments** and "
        f"**{len(data['catalog'])} catalogue entries** on Andean knotted cords. "
        "The archive includes the methods, code, derived reports and an interactive dashboard.",
        "",
        f"[Source `{sha[:7]}`]({REPO}/tree/{sha}) · "
        f"[Research CI]({REPO}/actions/runs/{run_id}) · "
        f"[Data sources and credits]({source}/SOURCES.md)",
        "",
        counts[0],
        "",
        "All reports matched byte for byte. A second calculation checked each result on the "
        "same records. Independent observations are still needed to test generalization.",
        "",
        "## Selected results", "",
        "| Study | Comparison | Interpretation |",
        "| --- | --- | --- |",
        *(_highlight(study, source) for study in studies[-8:]),
        "",
        f"[All studies and verification scripts]({source}/experiments/README.md)",
        "",
        "## Recent changes" + (f" since {previous}" if previous else ""), "",
        *_changes(root, sha, previous),
        "",
        f"[Full history]({history})",
        "",
        "## Verify and explore", "",
        "Save the research ZIP, `REPRODUCIBILITY.md` and `SHA256SUMS` together. The ZIP includes its own file "
        "checksums and `CITATION.cff`. Use Python 3.11 or later to serve the dashboard locally.",
        "",
        "```sh",
        "sha256sum -c SHA256SUMS",
        f"unzip khipu-research-{tag}.zip",
        f"cd khipu-research-{tag}",
        "sha256sum -c SHA256SUMS",
        "python -m http.server 8000 --bind 127.0.0.1 --directory dashboard",
        "```", "",
        "Open [the dashboard](http://127.0.0.1:8000/). "
        "See `REPRODUCIBILITY.md` for the submitted and reproduced metrics.",
        "",
        "## Repeat the calculations", "",
        "Raw inputs and the local database are excluded. To run the full replay with Git, "
        "curl and Python, start in a fresh directory and fetch the inputs separately.",
        "",
        "```sh",
        f"git clone {REPO}.git",
        "cd khipu-research",
        f"git checkout --detach {sha}",
        "python scripts/inputs.py --fetch",
        "python -m scripts.ci.reproduce",
        "```", "",
    ]
    return "\n".join(lines)
