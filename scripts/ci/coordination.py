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


def reservation(comments):
    """Return the bot receipt, owner ID and the ID of the winning /claim comment."""
    receipts = [c for c in comments if (c.get("user") or {}).get("login") == BOT and c["body"].startswith(MARKER)]
    if not receipts:
        return None, 0, 0
    if len(receipts) != 1:
        raise ValueError("Conflicting reservations require maintainer review")
    receipt = receipts[0]
    match = re.fullmatch(r"<!-- khipu-claim ([0-9]+) ([0-9]+) -->", receipt["body"].splitlines()[0])
    if not match:
        raise ValueError("Invalid claim receipt")
    owner, claim_id = map(int, match.groups())
    if bool(owner) != bool(claim_id) or (owner and not any(
        c["id"] == claim_id and (c.get("user") or {}).get("id") == owner
        and c["body"] == "/claim" and c["created_at"] <= receipt["updated_at"]
        and c["created_at"] == c["updated_at"] for c in comments
    )):
        raise ValueError("Missing or changed winning /claim")
    return receipt, owner, claim_id


def expired(comments, at):
    receipt, owner, claim_id = reservation(comments)
    deadline = datetime.fromisoformat(receipt["updated_at"]) + timedelta(days=7)
    updates = sorted(
        datetime.fromisoformat(c["created_at"]) for c in comments
        if (c.get("user") or {}).get("id") == owner and c["created_at"] == c["updated_at"]
        and c["body"].splitlines()[:1] == [f"/progress {claim_id}"]
    )
    for update in updates:
        if update > at or update >= deadline:
            break  # A late comment cannot revive an expired claim before the daily sweep.
        deadline = max(deadline, update + timedelta(days=7))
    return at >= deadline


def bot_label(events):
    changes = [e for e in events if (e.get("label") or {}).get("name", "").casefold() == BUSY]
    return bool(changes and changes[-1]["event"] == "labeled" and
                (changes[-1].get("actor") or {}).get("login") == BOT)


def manually_connected(events):
    # The timeline cannot identify the target, even after a later disconnect.
    return any(event["event"] == "connected" for event in events)


def linked(events):
    if manually_connected(events):
        return True
    for event in events:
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
                if (not linked(events)
                        and not any((e.get("label") or {}).get("name", "").casefold() in LABELS for e in events)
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
    try:
        receipt, owner, claim_id = reservation(comments)
    except ValueError:
        print(f"Review the claim receipt on #{number} before changing it.")
        return
    if receipt and command and command["created_at"] <= receipt["updated_at"]:
        return  # An old queued command or workflow retry cannot take a newly freed slot.
    if busy != bool(owner):
        return  # A mismatched label and receipt require manual review.
    if command:
        user = command["user"]
        if not any(c["id"] == command["id"] and (c.get("user") or {}).get("id") == user["id"]
                   and c["body"] == command["body"] and c["created_at"] == c["updated_at"] for c in comments):
            return
        if not claim and (user["id"] != owner or command["body"] != f"/release {claim_id}"):
            return
    elif not expired(comments, datetime.now(timezone.utc)):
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
    if busy and not bot_label(events):
        return
    # A maintainer or contributor may have intervened while we were reading the thread.
    live = api(path)
    if (not available(live) or labels(live) != labels(issue) or live["updated_at"] != issue["updated_at"]
            or live["comments"] != issue["comments"]):
        return
    if claim:
        api(f"{path}/labels", "POST", labels=[BUSY])
        claim_id = command["id"]
        body = (f"{MARKER}{user['id']} {claim_id} -->\nReserved by @{user['login']} through "
                f"[claim {claim_id}](https://github.com/{REPO}/issues/{number}#issuecomment-{claim_id}). "
                f"Only the linked request holds this reservation. Use `/progress {claim_id}` within seven days "
                f"or `/release {claim_id}` to step aside.")
    else:
        body = f"{MARKER}0 0 -->\nReservation released. Check current labels and open PRs before starting."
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
                and re.fullmatch(r"/claim|/release [1-9][0-9]*", comment["body"])
                and (BUSY in labels(issue)) == comment["body"].startswith("/release ")):
            coordinate(issue["number"], comment)


if __name__ == "__main__":
    if os.environ["GITHUB_REPOSITORY"] != REPO or os.environ["GITHUB_REF"] != "refs/heads/main":
        raise SystemExit("Run coordination only on the upstream main branch.")
    run(os.environ["GITHUB_EVENT_NAME"], json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes()))
