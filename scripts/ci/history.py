"""Check the committed evidence for a study before merging its PR."""
import argparse
from collections import defaultdict
import json
import re
import subprocess
from urllib.parse import urlsplit


PREFLIGHT = (
    "Issue", "Claim", "Closest work", "Gap", "Alternatives", "New evidence or control",
    "Provenance and exposure", "Data use", "Independent units", "Minimum effect",
    "Feasibility", "Additional units", "If supported", "If rejected",
    "Stop when", "Reopen when",
)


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


def preflight(text, prior_files):
    """Validate the declared decision, leaving scientific merit to the reviewer."""
    sections = re.split(r"(?m)^## Research preflight[ \t]*$", text)
    if len(sections) != 2:
        raise ValueError("expected one '## Research preflight' section")
    section = re.split(r"(?m)^#{1,6} ", sections[1], maxsplit=1)[0]
    answers = {}
    for field in PREFLIGHT:
        values = re.findall(rf"(?m)^- \*\*{re.escape(field)}\*\*[ \t]*(.*)$", section)
        if len(values) != 1:
            raise ValueError(f"expected one answer for '{field}'")
        answer = values[0].strip()
        if (answer.casefold().strip(" .…") in {"", "-", "tbd", "todo", "n/a", "none"}
                or (answer.startswith("<") and answer.endswith(">"))):
            raise ValueError(f"complete '{field}' before freezing the plan")
        answers[field] = answer

    if not re.fullmatch(r"#[1-9][0-9]*", answers["Issue"]):
        raise ValueError("identify the approved issue with a number such as #49")
    if not re.fullmatch(r"assigned|[1-9][0-9]*", answers["Claim"]):
        raise ValueError("Claim must be the winning comment ID or assigned")
    if answers["Data use"] not in ("development", "validation", "holdout"):
        raise ValueError("Data use must be development, validation or holdout. Retire exhausted comparisons.")
    if not re.match(r"^[1-9][0-9]*\s+\S", answers["Independent units"]):
        raise ValueError("Independent units must begin with a positive count and identify the unit")
    if not re.match(r"^(?:0|[1-9][0-9]*|unknown)\s+\S", answers["Additional units"]):
        raise ValueError("Additional units must give a count or unknown followed by a reason")
    reference = answers["Closest work"]
    if reference not in prior_files:
        url = urlsplit(reference)
        if (url.scheme not in {"http", "https"} or not url.hostname or "." not in url.hostname
                or url.username is not None or re.search(r"\s", reference)):
            raise ValueError("cite a file in the target branch or an absolute HTTP(S) URL for 'Closest work'")
    if answers["If supported"].casefold() == answers["If rejected"].casefold():
        raise ValueError("state the distinct implications of support and rejection")
    return answers


def check(base, head):
    common = git("merge-base", base, head)
    previous, current = studies(common), studies(head)
    touched = changes(base, head)
    for study, original in previous.items():
        if study not in current:
            raise ValueError(f"{study}: keep the experiment record")
        for field in ("plan", "forecast"):
            path = original.get(field)
            if current[study].get(field) != path or (path and touched.get(path)):
                raise ValueError(f"{study}: preserve the original {field} at {path}")

    # Use the target branch, not the PR's editable files. Historical comparisons
    # against a base from before this policy retain their original order checks.
    plans = [path for path in touched if re.fullmatch(r"experiments/E[0-9]+-plan\.md", path)]
    if plans:
        prior_files = set(git("ls-tree", "-r", "--name-only", base).splitlines())
        if "docs/preflight.md" in prior_files:
            for path in plans:
                if len(touched[path]) != 1:
                    raise ValueError(f"{path}: commit once and keep frozen")
                try:
                    preflight(git("show", f"{touched[path][0]}:{path}"), prior_files)
                except ValueError as exc:
                    raise ValueError(f"{path}: {exc}. See docs/preflight.md") from exc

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
