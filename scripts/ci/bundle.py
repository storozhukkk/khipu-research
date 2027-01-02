"""Build a reproducible research archive from a verified Git commit."""
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import tempfile
from zipfile import ZipFile, ZipInfo

from scripts import pages
from scripts.inkawasi_page import INKAWASI_INPUTS
from scripts.ci.check_files import check_file

REPO = "https://github.com/storozhukkk/khipu-research"
REQUIRED = {"CITATION.cff", "README.md", "LICENSE", "LICENSE-CONTENT.md", "THIRD_PARTY_NOTICES.md", "catalog/index.html"}
PUBLIC = {
    *INKAWASI_INPUTS,
    # Report links and replay dependencies beyond the dashboard inputs.
    *(f"docs/inkawasi/{path}" for path in (
        "structure/README.md", "structure/differences.json", "structure/method.md",
        "structure/plan.md", "structure/scope.md", "structure/sources.md", "structure/tables.json",
        "arithmetic/README.md", "arithmetic/different_sums.csv", "arithmetic/layout.lock.json",
        "arithmetic/protocol.lock.json", "arithmetic/protocol.md", "arithmetic/rotations.csv",
        "arithmetic/segments.md", "alignment/README.md", "alignment/fingerprints.json",
        "summaries/fingerprints.json", "summaries/method.md",
    )),
    *(f"scripts/inkawasi/{path}" for path in (
        "structure/extract.py", "structure/inventory.py", "structure/reconstruct.py",
        "arithmetic/balance.py", "arithmetic/boundaries.py",
        "alignment/align.py", "alignment/extract.py", "alignment/replay.py",
        "summaries/check.py", "summaries/extract.py", "summaries/structure.py",
    )),
    *REQUIRED, "AGENTS.md", "CONTRIBUTING.md", "DISCOVERY_REVIEWS.md",
    "LOG.md", "SOURCES.md", ".gitignore", ".gitattributes",
    ".agents/skills/autoresearch/SKILL.md", ".github/CODEOWNERS", ".github/pull_request_template.md",
    "assets/progress.json", "assets/progress.svg", "data/manifest.json", "data/README.md",
    "catalog/README.md", "catalog/ai.csv", "catalog/numbers.csv",
    "catalog/meaning.csv", "experiments/PLAN.md", "experiments/README.md",
    # Published supplements outside the standard study and plan filenames.
    "experiments/E05-deviation.md", "experiments/E14-inspection.md", "experiments/E26-map.md",
    "theories/current/README.md", "theories/failed/README.md",
    "site/social-card.html", "research/directions.json", ".github/ISSUE_TEMPLATE/research.yml",
    ".github/ISSUE_TEMPLATE/evidence.yml",
    *(f"site/{name}" for name in pages.ASSETS),
    *(f"site/i18n/{name}.json" for name in pages.DICTIONARIES),
}
# Match only direct children of each public directory. Forecast tables are
# restricted further to those referenced by the registered studies.
PUBLIC_PATH = re.compile(
    r"\.github/workflows/[a-z0-9_-]+\.yml|docs/[a-z0-9_-]+\.md|"
    r"scripts/(?:ci/)?[a-z0-9_]+\.py|tests/test_[a-z0-9_]+\.py|"
    r"experiments/(?:E[0-9]+(?:\.json|(?:-plan)?\.md)|check_[a-z0-9_]+\.py)|"
    r"experiments/[A-Za-z0-9_-]+\.(?:csv|sha256)|reports/[A-Za-z0-9_-]+\.(?:json|csv|sha256)"
)


def _snapshot(root, sha, work):
    """Read the requested blobs directly, ignoring the index and working tree."""
    tree = subprocess.check_output(["git", "ls-tree", "-rz", "--full-tree", sha], cwd=root)
    entries = {}
    for entry in tree.decode("utf8").split("\0")[:-1]:
        info, name = entry.split("\t", 1)
        if name not in PUBLIC and not PUBLIC_PATH.fullmatch(name):
            continue
        mode, kind, oid = info.split()
        if mode not in {"100644", "100755"} or kind != "blob":
            raise ValueError(f"Expected a regular Git blob at {name}")
        entries[name] = oid
    if len(entries) != len({path.casefold() for path in entries}):
        raise ValueError("Archive paths differ only in case")
    requests = "".join(f"{oid}\n" for oid in entries.values()).encode("ascii")
    stream = BytesIO(subprocess.check_output(["git", "cat-file", "--batch"], cwd=root, input=requests))
    files = {}
    for name, oid in entries.items():
        found, kind, size = stream.readline().decode("ascii").split()
        content = stream.read(int(size))
        if found != oid or kind != "blob" or len(content) != int(size) or stream.read(1) != b"\n":
            raise ValueError(f"Unexpected Git response for {name}")
        path = work / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(content)
        check_file(work, name, "100644")
        files[name] = content
    return files


def _checksums(files):
    return "".join(f"{sha256(files[name]).hexdigest()}  {name}\n" for name in sorted(files)).encode()


def _archive(folder, files):
    payload = BytesIO()
    # Fixed date, permissions, entry order and uncompressed bytes across platforms.
    with ZipFile(payload, "w") as archive:
        for name in sorted(files):
            info = ZipInfo(f"{folder}/{name}")
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, files[name])
    with ZipFile(payload) as archive:
        if archive.namelist() != [f"{folder}/{name}" for name in sorted(files)]:
            raise ValueError("Unexpected release archive contents")
        for name, content in files.items():
            if archive.read(f"{folder}/{name}") != content:
                raise ValueError(f"Archive verification failed for {name}")
    return payload.getvalue()


def _markdown(text):
    return (text.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n") + "\n").encode("utf8")


def build(root: Path, output: Path, *, tag: str, sha: str, run_id: str, summary: str, notes: str):
    """Write exactly three assets. Never reuse files from an earlier build."""
    if not (re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag) and re.fullmatch("[a-f0-9]{40}", sha)
            and re.fullmatch("[1-9][0-9]*", run_id) and summary.strip() and notes.strip()):
        raise ValueError("Expected a version, full commit SHA, run ID, CI summary and release notes")
    if output.resolve() != output.absolute() or output.exists() and any(output.iterdir()):
        raise ValueError("Use a fresh output directory for the release")
    timestamp = subprocess.check_output(["git", "show", "-s", "--format=%ct", sha], cwd=root)
    updated = datetime.fromtimestamp(int(timestamp), timezone.utc).date().isoformat()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        files = _snapshot(root, sha, work)
        missing = sorted(name for name in REQUIRED if not files.get(name, b"").strip())
        if missing:
            raise ValueError(f"Missing or empty release files: {', '.join(missing)}")
        if json.loads(files["CITATION.cff"]).get("version") != tag[1:]:
            raise ValueError("Citation version does not match the release tag")
        pages.build(work, sha, updated, run_id)
        for name in pages.OUTPUTS:
            files[f"dashboard/{name}"] = (work / "dist/pages" / name).read_bytes()
        forecasts = {study.get("forecast") for study in json.loads(files["dashboard/data.json"])["studies"]}
        for name in list(files):
            if name.startswith("experiments/") and name.endswith((".csv", ".sha256")) and name not in forecasts:
                del files[name]

    report = _markdown(f"""# Reproduction report · Khipu Research {tag}

[Commit `{sha}`]({REPO}/commit/{sha}) · [Research checks]({REPO}/actions/runs/{run_id})

## Inspect the snapshot

Inside the extracted directory, run `sha256sum -c SHA256SUMS` to verify each file.
Open `catalog/index.html` directly or start the dashboard with
`python -m http.server 8000 --bind 127.0.0.1 --directory dashboard`
and visit [localhost](http://127.0.0.1:8000/).

## Repeat the full check

The archive omits raw inputs, the local database and Git history.
Use Git, Python 3.11 and curl to replay the pinned checkout.

```sh
git clone {REPO}.git
cd khipu-research
git checkout --detach {sha}
python scripts/inputs.py --fetch
python -m scripts.ci.reproduce
```

{summary}""")
    files["REPRODUCIBILITY.md"] = report
    files["RELEASE_NOTES.md"] = _markdown(notes)
    files["SHA256SUMS"] = _checksums(files)
    folder = f"khipu-research-{tag}"
    assets = {f"{folder}.zip": _archive(folder, files), "REPRODUCIBILITY.md": report}
    assets["SHA256SUMS"] = _checksums(assets)
    output.mkdir(parents=True, exist_ok=True)
    for name, content in assets.items():
        with (output / name).open("xb") as stream:
            stream.write(content)
