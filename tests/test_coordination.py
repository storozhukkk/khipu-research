"""Exercise issue reservations against synthetic GitHub responses only."""
from datetime import datetime, timedelta, timezone
import unittest
from unittest.mock import call, patch

from scripts.ci import coordination as flow


def days_ago(days):
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


def comment(uid=7, body="/claim", days=0, number=31):
    timestamp = days_ago(days)
    return {"id": number, "body": body, "created_at": timestamp, "updated_at": timestamp,
            "user": {"id": uid, "login": f"person{uid}", "type": "User"}}


def task(*names):
    return {"number": 47, "title": "[T01] Records", "state": "open", "locked": False,
            "comments": 0, "labels": [{"name": name} for name in names], "assignees": [],
            "updated_at": days_ago(1)}


class Coordination(unittest.TestCase):
    def setUp(self):
        self.issue = task("ready", "help wanted")
        self.comments = []
        self.events = []
        self.writes = []
        self.api = self.enterContext(patch.object(flow, "api", side_effect=self.respond))

    def respond(self, path, method="GET", *, pages=False, **fields):
        if method != "GET":
            self.writes.append((path, method, fields))
        elif path == "issues/47":
            return self.issue
        else:
            self.assertTrue(pages)
            return {"issues/47/comments": self.comments, "issues/47/timeline": self.events,
                    "issues": [self.issue]}[path.split("?")[0]]

    def post(self, entry):
        self.comments.append(entry)
        flow.run("issue_comment", {"issue": self.issue, "action": "created",
                                   "comment": entry, "sender": entry["user"]})

    def reserved(self):
        self.issue = task("ready", "in progress")
        self.events.append({"event": "labeled", "label": {"name": "in progress"},
                            "actor": {"login": "github-actions[bot]"}})
        self.comments.extend([comment(days=9), {"id": 39, "user": {"id": 42, "login": "github-actions[bot]"},
                              "body": "<!-- khipu-claim 7 31 -->\nReserved by @person7.", "updated_at": days_ago(8)}])

    def test_first_claim_adds_only_busy_and_posts_confirmation(self):
        self.comments.append(comment(5, "<!-- khipu-claim 5 28 -->", number=28))
        self.post(comment())
        self.assertEqual(self.writes[0], ("issues/47/labels", "POST", {"labels": ["in progress"]}))
        self.assertEqual(self.writes[1][:2], ("issues/47/comments", "POST"))
        self.assertIn("@person7", self.writes[1][2]["body"])
        self.assertIn("https://github.com/storozhukkk/khipu-research/issues/47#issuecomment-31", self.writes[1][2]["body"])
        self.assertIn("/progress 31", self.writes[1][2]["body"])
        self.assertIn("/release 31", self.writes[1][2]["body"])
        self.assertEqual(len(self.writes), 2)

    def test_reject_unapproved_tasks_and_mutations(self):
        for issue in (task("help wanted"), task("ready", "blocked"), task("ready", "proposal"),
                      task("ready", "needs data"), dict(task("ready"), assignees=[{"id": 2}]),
                      dict(task("ready"), state="closed"), dict(task("ready"), locked=True),
                      dict(task("ready"), pull_request={"url": "example"})):
            self.issue = issue
            self.post(comment())
        self.issue = task("ready")
        self.post(comment(body="/claim @other"))
        self.post(comment(body="/ready"))
        self.post(comment(body="/progress\nStatus update"))
        self.api.assert_not_called()

    def test_race_and_stale_retries(self):
        self.reserved()
        self.post(comment(2, number=43))
        self.post(comment(2, "/release 31", number=44))
        self.post(comment(7, "/release 31", days=10, number=28))
        self.assertEqual(self.writes, [])
        self.post(comment(7, "/release 31", number=45))
        self.assertEqual(self.writes[0][:2], ("issues/comments/39", "PATCH"))
        self.assertEqual(self.writes[1], ("issues/47/labels/in%20progress", "DELETE", {}))
        self.assertEqual(len(self.writes), 2)

    def test_two_agents_using_the_same_account_get_one_claim(self):
        # Both events arrived while the issue appeared free. One bot run finishes first.
        first, second = comment(number=31, days=2), comment(number=32, days=2)
        self.comments.extend([first, second])
        self.api.side_effect = [self.issue, self.comments, [], self.issue, None, None]
        flow.coordinate(47, first)
        body = self.api.call_args.kwargs["body"]
        self.api.side_effect = self.respond
        self.comments.append(dict(comment(number=33, body=body, days=1), user={"login": flow.BOT}))
        self.issue = task("ready", "in progress")
        self.events.append({"event": "labeled", "label": {"name": flow.BUSY}, "actor": {"login": flow.BOT}})
        flow.coordinate(47, second)
        self.assertEqual(flow.reservation(self.comments)[1:], (7, 31))
        self.post(comment(body="/release 32", number=34))
        self.post(comment(body="/release", number=35))
        self.assertEqual(self.writes, [])
        self.post(comment(body="/release 31", number=36))
        self.assertEqual(self.writes[-1][1], "DELETE")

    def test_edited_or_deleted_winning_comment_needs_manual_review(self):
        self.reserved()
        self.comments[0]["updated_at"] = days_ago(1)
        flow.run("schedule", {})
        self.comments.pop(0)
        self.post(comment(body="/release 31", number=44))
        self.assertEqual(self.writes, [])

    def test_manual_ownership_and_links_survive(self):
        self.reserved()
        for event in ({"event": "connected"},
                      {"event": "cross-referenced", "source": {"issue": {"pull_request": {}, "state": "open"}}},
                      dict(self.events[0], actor={"login": "maintainer"})):
            self.events.append(event)
            flow.run("schedule", {})
            self.events.pop()
        self.comments.clear()  # Manual in progress label with no bot receipt.
        flow.run("schedule", {})
        self.assertEqual(self.writes, [])

    def test_claimant_progress_protects_reservation(self):
        self.reserved()
        self.comments.append(comment(body="/progress 31\nChecking a second source.", days=6, number=40))
        flow.run("schedule", {})
        self.assertEqual(self.writes, [])
        self.comments[-1] = comment(uid=6, body="/progress 31", number=40)
        self.comments.append(comment(body="/progress 32", number=41))
        flow.run("schedule", {})
        self.assertEqual(self.writes[-1][:2], ("issues/47/labels/in%20progress", "DELETE"))

    def test_late_or_edited_progress_cannot_revive_expired_reservation(self):
        self.reserved()
        self.comments.extend([comment(body="/progress 31", number=40),
                              dict(comment(body="/progress 31", days=6, number=41), updated_at=days_ago(2))])
        flow.run("schedule", {})
        self.assertEqual(self.writes[-1][:2], ("issues/47/labels/in%20progress", "DELETE"))

    def test_recheck_before_write(self):
        entry = comment()
        self.api.side_effect = [self.issue, [entry], [], task("ready", "blocked")]
        self.post(entry)
        self.assertEqual(self.api.call_count, 4)

    def test_progress_in_same_second_prevents_expiry(self):
        self.reserved()
        self.api.side_effect = [self.issue, self.comments, self.events, dict(self.issue, comments=2)]
        flow.coordinate(47)
        self.assertEqual(self.api.call_count, 4)

    def test_old_claim_cannot_reappear_after_manual_recovery(self):
        for event in ({"event": "labeled", "label": {"name": "Ready"}},
                      {"event": "unlabeled", "label": {"name": "in progress"}},
                      {"event": "reopened"}):
            self.events[:] = [dict(event, created_at=days_ago(1))]
            self.post(comment(days=4))
            self.assertEqual(self.writes, [])
        self.post(comment(number=37))
        self.assertEqual(len(self.writes), 2)

    def test_manual_label_or_old_receipt_cannot_be_overridden(self):
        self.reserved()
        self.issue = task("ready")
        self.post(comment(number=42))
        self.assertEqual(self.writes, [])
        self.comments[1]["body"] = "<!-- khipu-claim 0 0 -->\nReleased"
        self.post(comment(4, number=43))
        self.assertEqual(self.writes[1][:2], ("issues/comments/39", "PATCH"))
        self.assertIn("@person4", self.writes[1][2]["body"])

    def test_seed_respects_previous_coordination_labels_regardless_of_case(self):
        existing = [{"name": name.title()} for name in flow.LABELS]
        issue = task("help wanted")
        with patch.object(flow, "SEEDS", {47: "T01"}):
            for label in ("Ready", "IN PROGRESS", "Needs Data", "Blocked"):
                with self.subTest(label=label):
                    self.api.reset_mock()
                    history = [{"event": "unlabeled", "label": {"name": label}}]
                    self.api.side_effect = [existing, issue, history, issue, None]
                    flow.setup(seed=True)
                    self.assertFalse(any("POST" in c.args for c in self.api.call_args_list))

    def test_setup_preserves_labels_and_only_seeds_untouched_issues(self):
        existing = [{"name": name} for name in flow.LABELS]
        self.api.side_effect = [existing]
        flow.run("workflow_dispatch", {"inputs": {"operation": "setup"}})
        self.assertEqual(self.api.call_count, 1)
        issue = task("help wanted")
        with patch.object(flow, "SEEDS", {47: "T01", 48: "T02", 49: "N28"}):
            self.api.side_effect = [existing, issue, [], issue, None, dict(issue, title="[T02] other", comments=1),
                                    dict(issue, title="[N28] other"), [{"label": {"name": "ready"},
                                                                        "event": "unlabeled"}]]
            flow.run("workflow_dispatch", {"inputs": {"operation": "seed"}})
        self.assertIn(call("issues/47/labels", "POST", labels=["ready"]), self.api.call_args_list)
        self.assertEqual(sum("POST" in c.args for c in self.api.call_args_list), 1)
