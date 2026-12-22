"""Rebuild in a temporary directory without access to precomputed output files."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from scripts.ci.summary import render
from scripts.ci.validate import validate


def run(work, *args):
    print("+ python", *args, flush=True)
    subprocess.run([sys.executable, *args], cwd=work, check=True)


def compare_reports(submitted, work):
    def files(root):
        return {p.relative_to(root) for p in (root / "reports").rglob("*") if p.is_file()}

    before, after = files(submitted), files(work)
    if before != after:
        raise ValueError(f"Missing or unexpected reports: {sorted(str(p) for p in before ^ after)}")
    for path in sorted(before):
        if (submitted / path).read_bytes() != (work / path).read_bytes():
            raise ValueError(f"Reproduction differs from {path}")


def full_tests(work):
    suite = unittest.TestLoader().discover(str(work / "tests"))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful() or result.skipped or not result.testsRun:
        raise ValueError("Full reproduction requires passing tests with no skips")
    return result.testsRun


def replay(root, work, specs):
    # Never seed the replay with a submitted result. A no-op must fail.
    outputs = {"reports/inventory.json", *(name for s in specs for name in s["reports"])}
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=root).decode("utf8")
    for name in tracked.split("\0")[:-1]:
        if name not in outputs:
            target = work / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / name, target)
    manifest = json.loads((root / "data/manifest.json").read_text(encoding="utf8"))
    raw = work / "data/raw"
    raw.mkdir(parents=True, exist_ok=True)
    for entry in manifest:
        name = entry["name"]
        if not name or "/" in name or "\\" in name or ":" in name or name in (".", ".."):
            raise ValueError("Unsafe input filename")
        shutil.copyfile(root / "data/raw" / name, raw / name)
    (work / "reports").mkdir(exist_ok=True)
    run(work, "scripts/build.py")  # Verifies every input before parsing.
    rows = []
    for spec in specs:
        print(f"Reproducing {spec['id']}", flush=True)
        if spec["mode"] == "freeze-score":
            run(work, spec["implementation"], "freeze")
            run(work, spec["implementation"], "score")
        else:
            run(work, spec["implementation"])
        run(work, spec["verification"], *(["--compare"] if spec["id"] == "E01" else []))
        report = spec["reports"][0]
        before = json.loads((root / report).read_text(encoding="utf8"))
        after = json.loads((work / report).read_text(encoding="utf8"))
        if "forecast" in spec:
            path = spec["forecast"]
            if (work / path).read_bytes() != (root / path).read_bytes():
                raise ValueError(f"Reproduction changed {path}")
            if path.endswith(".sha256") and after.get("forecast_sha256") != (root / path).read_text().strip():
                raise ValueError(f"{report} does not match the forecast digest")
        rows.append((spec, {report: before}, {report: after}))
    compare_reports(root, work)
    count = full_tests(work)
    return render(rows, inputs=len(manifest), tests=count)


def main():
    root = Path.cwd()
    specs = validate(root)
    with tempfile.TemporaryDirectory(prefix="khipu-ci-") as directory:
        summary = replay(root, Path(directory), specs)
    print(summary)
    if "GITHUB_STEP_SUMMARY" in os.environ:
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf8") as stream:
            print(summary, file=stream)


if __name__ == "__main__":
    main()
