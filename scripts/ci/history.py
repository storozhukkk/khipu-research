"""Check the committed evidence for a study before merging its PR."""
import argparse
from collections import defaultdict
import json
import re
import subprocess


def git(*args):
    return subprocess.check_output(["git", *args], encoding="utf-8").strip()


def studies(revision):
    files = git("ls-tree", "-r", "--name-only", revision, "--", "experiments").splitlines()
    return {
        path[:-5]: json.loads(git("show", f"{revision}:{path}"))
        for path in files if re.fullmatch(r"experiments/E[0-9]+\.json", path)
    }


def changes(base, head):
    # Combined diffs omit paths inherited from either parent of a merge.
    # Keep every side branch so editing a seal and reverting it still fails.
    log = git("log", "--full-history", "-c", "--no-renames", "--name-only", "--format=%H",
              f"{base}..{head}", "--", "experiments", "reports")
    touched = defaultdict(list)
    for line in log.splitlines():
        if re.fullmatch(r"[0-9a-f]{40,64}", line):
            commit = line
        elif line:
            touched[line].append(commit)
    return touched


def check(base, head):
    common = git("merge-base", base, head)
    previous, current = studies(common), studies(head)
    touched = changes(base, head)
    for study, original in previous.items():
        if study not in current:
            raise ValueError(f"{study}: keep the experiment record")
        for field in ("plan", "forecast"):
            path = original.get(field)
            if current[study].get(field) != path or (path and touched[path]):
                raise ValueError(f"{study}: preserve the original {field} at {path}")

    for study in sorted(current.keys() - previous.keys()):
        if study == "experiments/E01":  # Published before the registration workflow.
            continue
        record = current[study]
        plan, forecast = record["plan"], record["forecast"]
        for path in (plan, forecast):
            if len(touched[path]) != 1:
                raise ValueError(f"{path}: commit once and keep frozen")
        planned, sealed = touched[plan][0], touched[forecast][0]
        if git("merge-base", planned, sealed) != planned:
            raise ValueError(f"{study}: commit the plan before or with the forecast")
        for path in [f"{study}.md", *record["reports"]]:
            if not touched[path] or any(
                rev == sealed or git("merge-base", sealed, rev) != sealed for rev in touched[path]
            ):
                raise ValueError(f"{path}: commit results after the forecast")
        print(f"{study}: plan {planned[:12]}, forecast {sealed[:12]}, then results")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
    args = parser.parse_args()
    try:
        check(args.base, args.head)
    except (ValueError, KeyError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Experiment history check failed: {exc}") from exc
