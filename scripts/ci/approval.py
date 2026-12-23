"""Read the PR as Git data and verify a new study against the upstream issue."""
from datetime import datetime
import json
import os
from pathlib import Path
import re
import sys

if __name__ == "__main__":
    # CI runs this file from an isolated copy of the base revision with python -I.
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.ci import coordination as claims
from scripts.ci.history import git, preflight


def linked_at(events, pr_url):
    """A timely issue reference keeps the reservation while the PR is reviewed."""
    links = []
    for event in events:
        if event["event"] != "cross-referenced":
            continue
        source = event["source"]["issue"]
        if "pull_request" not in source or source.get("state") == "closed":
            continue
        if source["pull_request"]["url"] != pr_url:
            raise ValueError("Another open PR references this issue. Resolve the overlap first")
        links.append(datetime.fromisoformat(event["created_at"]))
    if not links:
        raise ValueError("Link the approved issue with 'Refs #N' in the PR body and rerun CI")
    return min(links)


def live_approval(pr, number, claim):
    path = f"issues/{number}"
    issue = claims.api(path)
    if (issue["number"] != number or "pull_request" in issue or issue["state"] != "open"
            or issue["locked"] or issue["html_url"] != f"https://github.com/{claims.REPO}/{path}"):
        raise ValueError("Expected an open, unlocked issue in the upstream repository")
    labels = claims.labels(issue)
    if "ready" not in labels or labels & claims.HOLD:
        raise ValueError("The issue needs ready with no proposal, blocked or needs data label")
    author = pr["user"]["id"]  # The event sender might be a maintainer or another contributor.
    comments = claims.api(f"{path}/comments?per_page=100", pages=True)
    receipt, owner, winner = claims.reservation(comments)
    events = claims.api(f"{path}/timeline?per_page=100", pages=True)
    at = linked_at(events, pr["url"])
    if claim == "assigned":
        if owner or claims.BUSY in labels or [a["id"] for a in issue["assignees"]] != [author]:
            raise ValueError("Expected the PR author as sole assignee with no conflicting reservation")
    elif claims.manually_connected(events):
        raise ValueError("A manual connection requires maintainer review and sole assignment")
    elif (issue["assignees"] or claims.BUSY not in labels or not claims.bot_label(events)
          or author != owner or claim != str(winner) or at < datetime.fromisoformat(receipt["updated_at"])
          or claims.expired(comments, at)):
        raise ValueError("Expected the PR author's current winning claim ID and a valid reservation")
    if claims.api(path) != issue:
        raise ValueError("Issue changed during verification. Recheck its state and rerun CI")
    # A timeline reference can come from an old comment. Reruns also retain the original event body.
    current = claims.api(f"pulls/{pr['number']}")
    if current["url"] != pr["url"] or current["state"] != "open" or current["head"]["sha"] != pr["head"]["sha"]:
        raise ValueError("The pull request changed. Check the latest open revision")
    if not re.search(rf"(?im)^[ \t]*(?:[-*+][ \t]+)?Refs[ \t]+#{number}\b", current["body"] or ""):
        raise ValueError(f"Include 'Refs #{number}' on its own line or as a list item in the current PR body")


def check(pr):
    base, head = pr["base"]["sha"], pr["head"]["sha"]
    added = git("diff", "--no-renames", "--name-only", "--diff-filter=A", f"{base}...{head}",
                "--", "experiments/E*.json").splitlines()
    if not added:
        return
    if len(added) != 1 or not re.fullmatch(r"experiments/E[0-9]+\.json", added[0]):
        raise ValueError("Register one new experiment per PR")
    record = added[0]
    study = Path(record).stem
    plan = f"experiments/{study}-plan.md"
    prior = set(git("ls-tree", "-r", "--name-only", base).splitlines())
    if record in prior or plan in prior:
        raise ValueError("This study ID is already in use on the target branch")
    spec = json.loads(git("show", f"{head}:{record}"))
    if spec["id"] != study or spec["plan"] != plan:
        raise ValueError("Use the experiment's own ID and plan")
    answers = preflight(git("show", f"{head}:{plan}"), prior)
    number = int(answers["Issue"][1:])
    tasks = json.loads(git("show", f"{base}:research/directions.json"))["tasks"]
    if any(task["number"] == number and task["type"] != "experiment" for task in tasks):
        raise ValueError("This task is approved for source work only")
    for key, code in claims.SEEDS.items():
        if code.startswith("E") and (code == study) != (key == number):
            raise ValueError("Use the study ID reserved for the approved issue")
    previous = [f"{base}:{p}" for p in prior if re.fullmatch(r"experiments/E[0-9]+-plan\.md", p)]
    if previous:
        text = git("show", *previous)
        if re.search(rf"(?m)^- \*\*Issue\*\*[ \t]*#{number}[ \t]*$", text):
            raise ValueError("A previous study used this issue. Request a separate decision")
        if answers["Claim"] != "assigned" and re.search(
                rf"(?m)^- \*\*Claim\*\*[ \t]*{answers['Claim']}[ \t]*$", text):
            raise ValueError("A previous study used this claim")
    live_approval(pr, number, answers["Claim"])
    print(f"{study} verified against upstream issue #{number}. Review the scientific scope separately.")


if __name__ == "__main__":
    if os.environ["GITHUB_REPOSITORY"] != claims.REPO or os.environ["GITHUB_EVENT_NAME"] != "pull_request":
        raise SystemExit("Expected an upstream pull request event")
    check(json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes())["pull_request"])
