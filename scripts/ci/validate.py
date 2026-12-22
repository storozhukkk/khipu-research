"""Validate registered experiments and decide whether to rebuild the corpus."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess


def require_file(root, name, pattern):
    if not isinstance(name, str) or not re.fullmatch(pattern, name):
        raise ValueError(f"Invalid experiment path {name!r}")
    path = root / name
    if not path.is_file() or path.is_symlink() or not path.stat().st_size:
        raise ValueError(f"Missing or empty file {name}")


def validate(root):
    manifest = json.loads((root / "data/manifest.json").read_text(encoding="utf8"))
    sources = {row["source"] for row in manifest}
    ledgers = {name: (root / name).read_text(encoding="utf8")
               for name in ("LOG.md", "DISCOVERY_REVIEWS.md", "SOURCES.md", "experiments/README.md")}
    directory = root / "experiments"
    records = []
    registered = {"reports/inventory.json"}
    forecasts = set()
    for file in sorted(directory.glob("E*.json")):
        spec = json.loads(file.read_text(encoding="utf8"))
        study = file.stem
        if not re.fullmatch(r"E(?:0[1-9]|[1-9][0-9]+)", study) or spec["id"] != study:
            raise ValueError(f"Expected a unique experiment ID matching {file.name}")
        for name, contents in ledgers.items():
            if not re.search(rf"\b{study}\b", contents):
                raise ValueError(f"{study} is missing from {name}")
        for key in ("title", "baseline", "limitation"):
            if not isinstance(spec[key], str) or not spec[key].strip():
                raise ValueError(f"{study} needs a {key}")
        if spec["outcome"] not in ("negative", "positive", "inconclusive", "reproduction"):
            raise ValueError(f"Invalid outcome for {study}")
        if not isinstance(spec["sources"], list) or not spec["sources"] or any(
            source not in sources or source not in ledgers["SOURCES.md"] for source in spec["sources"]
        ):
            raise ValueError(f"Unknown data source for {study}")
        if not isinstance(spec["metrics"], dict) or not spec["metrics"]:
            raise ValueError(f"Missing summary metrics for {study}")
        require_file(root, spec["implementation"], r"scripts/[a-z0-9_]+\.py")
        require_file(root, spec["verification"], r"experiments/check_[a-z0-9_]+\.py")
        if spec["mode"] not in ("run", "freeze-score"):
            raise ValueError(f"Unknown calculation mode for {study}")
        reports = spec["reports"]
        if not isinstance(reports, list) or not reports or not reports[0].endswith(".json"):
            raise ValueError(f"{study} needs a primary JSON report")
        for path in reports:
            require_file(root, path, r"reports/[a-z0-9_-]+\.(json|csv)")
            if path in registered:
                raise ValueError(f"Duplicate output {path}")
            registered.add(path)
        if study != "E01":  # The founding reproduction predates registration.
            require_file(root, spec["plan"], rf"experiments/{study}-plan\.md")
            forecast = spec["forecast"]
            require_file(root, forecast, r"(experiments|reports)/[A-Za-z0-9_-]+\.(csv|sha256)")
            if forecast in registered or forecast in forecasts:
                raise ValueError(f"Duplicate forecast for {study}")
            forecasts.add(forecast)
            if forecast.endswith(".sha256"):
                if not re.fullmatch("[0-9a-f]{64}", (root / forecast).read_text(encoding="ascii").strip()):
                    raise ValueError(f"Invalid forecast digest for {study}")
            elif spec["mode"] == "freeze-score":
                raise ValueError(f"{study} needs a forecast digest")
            if forecast.startswith("reports/"):
                registered.add(forecast)
        require_file(root, f"experiments/{study}.md", rf"experiments/{study}\.md")
        records.append(spec)
    studies = {spec["id"] for spec in records}
    pages = {p.stem for p in directory.glob("E*.md") if re.fullmatch(r"E\d+", p.stem)}
    if "E01" not in studies or studies != pages:
        raise ValueError(f"Check experiment records against study pages: {sorted(studies ^ pages)}")
    actual = {p.relative_to(root).as_posix() for p in (root / "reports").rglob("*") if p.is_file()}
    if actual != registered:
        raise ValueError(f"Unregistered or missing reports: {sorted(actual ^ registered)}")
    return records


def needs_replay(paths):
    # Default to a full run. Only prose outside the experiment directory is exempt.
    return not paths or any(not name.endswith(".md") or name.startswith("experiments/") for name in paths)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base")
    parser.add_argument("--head")
    args = parser.parse_args()
    if bool(args.base) != bool(args.head):
        parser.error("Pass --base and --head together")
    records = validate(Path.cwd())
    paths = []
    if args.base:
        diff = subprocess.check_output(["git", "diff", "--no-renames", "--name-only", "-z",
                                        f"{args.base}...{args.head}"])
        paths = diff.decode("utf8").split("\0")[:-1]
    full = needs_replay(paths)
    print("Verified", ", ".join(s["id"] for s in records), "·", "full run" if full else "prose only")
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf8") as output:
            print(f"full={str(full).lower()}", file=output)


if __name__ == "__main__":
    main()
