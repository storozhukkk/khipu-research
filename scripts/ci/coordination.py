"""Serialize approved research claims. Only trusted main runs receive a write token."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import subprocess


REPO = "storozhukkk/khipu-research"
BOT = "github-actions[bot]"
BUSY = "in progress"
HOLD = {"proposal", "blocked", "needs data"}
LABELS = {
    "ready": ("16835b", "Approved for coordinated work. Check claims and open PRs first."),
    BUSY: ("f9d761", "Reserved for a contributor. See the issue thread."),
    "needs data": ("1d76db", "Waiting for specific observations or source access."),
    "needs replication": ("8957e5", "Seeking an independent check on new observations."),
    "blocked": ("b62324", "Resolve the documented obstacle before starting."),
    "proposal": ("d4d9df", "Awaiting a novelty and feasibility decision."),
}
SEEDS = {27: "E06", 40: "E22", 42: "E24", 47: "T01", 48: "T02", 49: "N28"}
MARKER = "<!-- khipu-claim "


def api(path, method="GET", *, pages=False, **data):
    command = ["gh", "api", f"repos/{REPO}/{path}", "--method", method]
    if pages:
        command += ["--paginate", "--slurp"]
    if data:
        command += ["--input", "-"]
    result = json.loads(subprocess.check_output(command, input=json.dumps(data).encode() if data else None))
    return [item for page in result for item in page] if pages else result


def labels(issue):
    return {label["name"].casefold() for label in issue["labels"]}


def available(issue):
    return (issue["state"] == "open" and "pull_request" not in issue and not issue["locked"]
            and not issue["assignees"] and not labels(issue) & HOLD)


def linked(events):
    # A connected event does not identify its target. Leave ambiguous links for review.
    for event in events:
        if event["event"] == "connected":
            return True
        if event["event"] == "cross-referenced":
            source = event["source"]["issue"]
            if "pull_request" in source and source.get("state") != "closed":
                return True
    return False


def setup(seed=False):
    existing = {label["name"].casefold() for label in api("labels?per_page=100", pages=True)}
    for name, (color, description) in LABELS.items():
        if name not in existing:
            api("labels", "POST", name=name, color=color, description=description)
    if seed:
        for number, code in SEEDS.items():
            path = f"issues/{number}"
            issue = api(path)
            if (available(issue) and issue["title"].startswith(f"[{code}]") and not issue["comments"]
                    and "help wanted" in labels(issue) and not labels(issue).intersection(LABELS)):
                events = api(f"{path}/timeline?per_page=100", pages=True)
                if (not linked(events) and not any(e.get("label", {}).get("name") in LABELS for e in events)
                        and api(path) == issue):
                    api(f"{path}/labels", "POST", labels=["ready"])


def coordinate(number, command=None):
    """No command means a scheduled check. Never edit assignments or replace a label list."""
    path = f"issues/{number}"
    issue = api(path)
    if not available(issue) or "ready" not in labels(issue):
        return
    claim = command is not None and command["body"] == "/claim"
    busy = BUSY in labels(issue)
    if (claim and busy) or (not claim and not busy):
        return

    comments = api(f"{path}/comments?per_page=100", pages=True)
    receipts = [c for c in comments if (c.get("user") or {}).get("login") == BOT and c["body"].startswith(MARKER)]
    if len(receipts) > 1:
        return
    receipt = receipts[0] if receipts else None
    owner = 0
    if receipt:
        match = re.match(r"<!-- khipu-claim (\d+) -->", receipt["body"])
        if not match:
            return
        owner = int(match[1])
        if command and command["created_at"] <= receipt["updated_at"]:
            return  # An old queued command or workflow retry cannot take a newly freed slot.
    if busy != bool(owner):
        return  # A mismatched label and receipt require manual review.
    if command:
        user = command["user"]
        if not any(c["id"] == command["id"] and c["user"]["id"] == user["id"]
                   and c["body"] == command["body"] for c in comments):
            return
        if not claim and user["id"] != owner:
            return
    else:
        # A progress comment already has an author and timestamp. No bot reply needed.
        activity = max([receipt["updated_at"]] + [
            c["created_at"] for c in comments if (c.get("user") or {}).get("id") == owner
        ])
        if datetime.now(timezone.utc) - datetime.fromisoformat(activity) < timedelta(days=7):
            return

    events = api(f"{path}/timeline?per_page=100", pages=True)
    if command:
        # A previous receipt may have been deleted during manual recovery.
        for event in events:
            name = (event.get("label") or {}).get("name", "").casefold()
            if (event["event"] == "reopened" or
                    (event["event"] in ("labeled", "unlabeled") and name in LABELS)):
                if event.get("created_at", "") >= command["created_at"]:
                    return
    if linked(events):
        print(f"Review links on #{number} before changing its claim.")
        return
    if busy:
        changes = [e for e in events if (e.get("label") or {}).get("name", "").casefold() == BUSY]
        if not changes or changes[-1]["event"] != "labeled" or (changes[-1].get("actor") or {}).get("login") != BOT:
            return
    # A maintainer or contributor may have intervened while we were reading the thread.
    live = api(path)
    if (not available(live) or labels(live) != labels(issue) or live["updated_at"] != issue["updated_at"]
            or live["comments"] != issue["comments"]):
        return
    if claim:
        api(f"{path}/labels", "POST", labels=[BUSY])
        body = (f"{MARKER}{user['id']} -->\nReserved by @{user['login']}. "
                "Post `/progress` with a brief update within seven days or `/release` to step aside.")
    else:
        body = f"{MARKER}0 -->\nReservation released. Check current labels and open PRs before starting."
    if receipt:
        api(f"issues/comments/{receipt['id']}", "PATCH", body=body)
    else:
        api(f"{path}/comments", "POST", body=body)
    if not claim:
        api(f"{path}/labels/in%20progress", "DELETE")


def run(event, payload):
    if event == "workflow_dispatch":
        setup(seed=payload["inputs"]["operation"] == "seed")
    elif event == "schedule":
        for issue in api("issues?state=open&labels=in%20progress&per_page=100", pages=True):
            if available(issue) and "ready" in labels(issue):
                coordinate(issue["number"])
    elif event == "issue_comment" and payload["action"] == "created":
        issue, comment = payload["issue"], payload["comment"]
        if (available(issue) and "ready" in labels(issue) and comment["user"]["type"] == "User"
                and comment["user"]["id"] == payload["sender"]["id"]
                and comment["body"] in ("/claim", "/release")
                and (BUSY in labels(issue)) == (comment["body"] == "/release")):
            coordinate(issue["number"], comment)


if __name__ == "__main__":
    if os.environ["GITHUB_REPOSITORY"] != REPO or os.environ["GITHUB_REF"] != "refs/heads/main":
        raise SystemExit("Run coordination only on the upstream main branch.")
    run(os.environ["GITHUB_EVENT_NAME"], json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes()))
