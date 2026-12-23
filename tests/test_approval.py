"""Exercise the upstream PR gate without a GitHub connection or token."""
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from scripts.ci import approval
from scripts.ci import coordination as claims


ROOT = Path(__file__).resolve().parents[1]
PLAN = (ROOT / "docs/preflight.md").read_text(encoding="utf-8").split("```md\n")[1].split("```")[0]
PR = {"url": f"https://api.github.com/repos/{claims.REPO}/pulls/72", "user": {"id": 7},
      "number": 72, "state": "open", "body": "Refs #49",
      "base": {"sha": "base"}, "head": {"sha": "fork"}}


def comment(number, body, day, author=7):
    timestamp = f"2026-01-{day:02d}T00:00:00Z"
    return {"id": number, "user": {"id": author}, "body": body,
            "created_at": timestamp, "updated_at": timestamp}


class Approval(unittest.TestCase):
    def setUp(self):
        self.live_pr = dict(PR)
        self.issue = {"number": 49, "state": "open", "locked": False, "assignees": [],
                      "html_url": f"https://github.com/{claims.REPO}/issues/49",
                      "labels": [{"name": "ready"}, {"name": claims.BUSY}]}
        self.comments = [comment(12345, "/claim", 1), comment(12346, "/claim", 1),
                         dict(comment(12347, "<!-- khipu-claim 7 12345 -->", 2), user={"login": claims.BOT})]
        self.events = [{"event": "labeled", "label": {"name": claims.BUSY}, "actor": {"login": claims.BOT}},
                       {"event": "cross-referenced", "created_at": "2026-01-04T00:00:00Z",
                        "source": {"issue": {"state": "open", "pull_request": {"url": PR["url"]}}}}]
        self.api = self.enterContext(patch.object(claims, "api", side_effect=self.github))
        self.added = "experiments/E25.json"
        self.prior = "catalog/numbers.csv\nexperiments/E03-plan.md"
        self.files = {
            "fork:experiments/E25.json": '{"id":"E25","plan":"experiments/E25-plan.md"}',
            "fork:experiments/E25-plan.md": PLAN,
            "base:experiments/E03-plan.md": "Legacy study",
            "base:research/directions.json": json.dumps({"tasks": [{"number": 47, "type": "source"}]}),
        }
        self.enterContext(patch.object(approval, "git", side_effect=self.git))

    def github(self, path, *, pages=False):
        if path == "pulls/72":
            return self.live_pr
        if path == "issues/49":
            return self.issue
        self.assertTrue(pages)
        return {"issues/49/comments?per_page=100": self.comments,
                "issues/49/timeline?per_page=100": self.events}[path]

    def git(self, command, *args):
        if command == "diff":
            self.assertIn("base...fork", args)
            self.assertIn("--no-renames", args)
            return self.added
        if command == "ls-tree":
            self.assertEqual(args[-1], "base")
            return self.prior
        self.assertEqual(command, "show")
        return self.files[args[0]]

    def test_fork_uses_committed_preflight_and_original_pr_author(self):
        approval.check(PR)  # A timely linked PR remains valid through a long review.
        self.api.assert_any_call("pulls/72")
        with patch.dict("os.environ", GITHUB_ACTOR_ID="7"):
            with self.assertRaisesRegex(ValueError, "author"):
                approval.check(dict(PR, user={"id": 8}))
        self.files["fork:experiments/E25-plan.md"] = PLAN.replace("12345", "12346")
        with self.assertRaisesRegex(ValueError, "winning"):
            approval.check(PR)

    def test_no_new_registration_needs_no_network(self):
        self.added = ""
        approval.check(PR)
        self.api.assert_not_called()

    def test_rerun_reads_current_body_even_when_timeline_and_event_still_reference_issue(self):
        for body in (None, "", "Refs #47", "Refs #490", "See #49", "Refs #49x"):
            self.live_pr["body"] = body
            with self.subTest(body), self.assertRaisesRegex(ValueError, "Refs #49"):
                approval.check(PR)
        self.live_pr["body"] = "## Research\r\n- Refs #49 (approved task)\r\n"
        approval.check(dict(PR, body="Refs #47"))

    def test_rerun_does_not_apply_a_new_pr_head_to_an_old_plan(self):
        self.live_pr["head"] = {"sha": "different"}
        with self.assertRaisesRegex(ValueError, "changed"):
            approval.check(PR)

    def test_no_issue_multiple_studies_reused_ids_and_source_tasks(self):
        for plan, previous, message in (
            (PLAN.replace("#49", ""), "", "Issue"),
            (PLAN.replace("#49", "#47"), "", "source"),
            (PLAN.replace("#49", "#42"), "", "reserved"),
            (PLAN, "- **Issue** #49", "previous study"),
            (PLAN, "- **Claim** 12345", "previous study"),
        ):
            self.files["fork:experiments/E25-plan.md"] = plan
            self.files["base:experiments/E03-plan.md"] = previous
            with self.subTest(message), self.assertRaisesRegex(ValueError, message):
                approval.check(PR)
        self.prior += "\nexperiments/E25.json"
        with self.assertRaisesRegex(ValueError, "already in use"):
            approval.check(PR)
        self.added += "\nexperiments/E26.json"
        with self.assertRaisesRegex(ValueError, "one new experiment"):
            approval.check(PR)
        self.api.assert_not_called()

    def test_missing_issue_or_failed_api_cannot_pass(self):
        self.api.side_effect = subprocess.CalledProcessError(1, "gh api")
        with self.assertRaises(subprocess.CalledProcessError):
            approval.check(PR)

    def test_reject_pr_transferred_locked_closed_or_unapproved_issue(self):
        for changes in ({"pull_request": {}}, {"number": 48}, {"html_url": "https://example.org/49"},
                        {"locked": True}, {"state": "closed"}, {"labels": []},
                        *({"labels": self.issue["labels"] + [{"name": hold}]} for hold in claims.HOLD)):
            with self.subTest(changes), patch.dict(self.issue, changes), self.assertRaises(ValueError):
                approval.check(PR)

    def test_manual_connection_requires_assignment_even_with_valid_claim(self):
        self.events.append({"event": "connected"})
        with self.assertRaisesRegex(ValueError, "manual connection"):
            approval.check(PR)
        self.events.append({"event": "disconnected"})
        with self.assertRaisesRegex(ValueError, "manual connection"):
            approval.check(PR)

    def test_manual_assignment_is_sole_and_ready_without_conflicting_claim(self):
        self.events.append({"event": "connected"})
        self.files["fork:experiments/E25-plan.md"] = PLAN.replace("12345", "assigned")
        self.issue.update(assignees=[{"id": 7}], labels=[{"name": "ready"}])
        with self.assertRaisesRegex(ValueError, "assignee"):
            approval.check(PR)
        self.comments.clear()
        approval.check(PR)
        for assignees in ([], [{"id": 8}], [{"id": 7}, {"id": 8}]):
            self.issue["assignees"] = assignees
            with self.assertRaisesRegex(ValueError, "assignee"):
                approval.check(PR)

    def test_unlinked_late_or_competing_pr(self):
        link = self.events.pop()
        with self.assertRaisesRegex(ValueError, "Refs"):
            approval.check(PR)
        self.events.append(dict(link, created_at="2026-01-09T00:00:00Z"))
        self.comments.extend([comment(12348, "/progress 12346", 6), comment(12349, "/progress 12345", 10)])
        with self.assertRaisesRegex(ValueError, "valid reservation"):
            approval.check(PR)
        self.comments.append(comment(12350, "/progress 12345\nFound two controls.", 6))
        approval.check(PR)
        self.events.append(dict(link, source={"issue": {"state": "open", "pull_request": {"url": "other"}}}))
        with self.assertRaisesRegex(ValueError, "Another open PR"):
            approval.check(PR)

    def test_changed_issue_or_missing_duplicate_released_or_forged_receipt(self):
        with patch.object(claims, "api", side_effect=[self.issue, self.comments, self.events,
                                                     dict(self.issue, state="closed")]):
            with self.assertRaisesRegex(ValueError, "changed"):
                approval.check(PR)
        receipt = self.comments.pop()
        for receipts in ([], [receipt, receipt], [dict(receipt, body="<!-- khipu-claim 0 0 -->")],
                         [dict(receipt, user={"login": "other"})]):
            self.comments[2:] = receipts
            with self.subTest(receipts), self.assertRaises(ValueError):
                approval.check(PR)
        self.comments[2:] = [receipt]
        self.events[0]["actor"]["login"] = "someone"
        with self.assertRaisesRegex(ValueError, "valid reservation"):
            approval.check(PR)
