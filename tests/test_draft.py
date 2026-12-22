"""Test the entire draft lifecycle without contacting GitHub or creating a tag."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts.ci import draft

TAG = "v0.2.0"
SHA = "a" * 40
BOT = {"login": "github-actions[bot]"}


class GitHub:
    def __init__(self):
        self.main = SHA
        self.release = None
        self.tags = []
        self.writes = []
        self.corrupt = None

    def __call__(self, method, path, data=None):
        if method == "GET":
            if path == "git/ref/heads/main":
                return {"object": {"sha": self.main}}
            if path == "git/matching-refs/tags/" + TAG:
                return self.tags
            if path.startswith("releases?"):
                return [deepcopy(self.release)] if self.release else []
            if path == "releases/1":
                return deepcopy(self.release)
        self.writes.append((method, path))
        if (method, path) == ("POST", "releases"):
            if self.release or data.get("draft") is not True:
                raise AssertionError("Must create a unique draft")
            self.release = dict(data, id=1, author=BOT, assets=[], published_at=None)
            return deepcopy(self.release)
        if not self.release["draft"]:
            raise AssertionError("Published releases must never be edited")
        if (method, path) == ("PATCH", "releases/1"):
            if data.get("draft") is not True or "tag_name" in data:
                raise AssertionError("Refresh must keep the draft unpublished and leave tags alone")
            self.release.update(data)
            return deepcopy(self.release)
        assets = self.release["assets"]
        if path.startswith("releases/1/assets?name=") and method == "POST":
            name = path.split("=", 1)[1]
            digest = sha256(data).hexdigest() if name != self.corrupt else "invalid"
            record = dict(id=len(self.writes), name=name, size=len(data), state="uploaded",
                          uploader=BOT, digest="sha256:" + digest)
            assets.append(record)
            return deepcopy(record)
        if path.startswith("releases/assets/"):
            asset = next(a for a in assets if str(a["id"]) == path.split("/")[-1])
            if method == "DELETE":
                assets.remove(asset)
                return
            if method == "PATCH":
                asset.update(data)
                return deepcopy(asset)
        raise AssertionError(f"Unexpected request {method} {path}")


class Draft(unittest.TestCase):
    def setUp(self):
        self.api = GitHub()
        self.files = {"research.zip": b"first", "SHA256SUMS": b"checksums"}

    def refresh(self, notes="Summary"):
        _, current = draft.discover(self.api, TAG)
        return draft.update(self.api, TAG, self.api.main, current, notes, self.files)

    def test_citation_sets_version(self):
        self.assertRegex(draft.version(Path(__file__).resolve().parents[1]), "v" + draft.VERSION)

    def test_idempotent_draft_follows_main_and_preserves_manual_content(self):
        self.assertEqual(draft.discover(self.api, TAG), (None, None))
        original = self.refresh()
        self.assertIs(original["draft"], True)
        self.assertEqual(original["target_commitish"], SHA)
        self.api.writes.clear()
        self.assertEqual(self.refresh(), original)
        self.assertFalse(self.api.writes)
        self.api.release["body"] = "Introduction\n" + original["body"] + "\nCredits"
        self.api.release["name"] = "Custom title"
        self.api.release["assets"].append(dict(id=90, name="extra.pdf", uploader={"login": "owner"}))
        self.api.main = "b" * 40
        self.files["research.zip"] = b"revised results"
        updated = self.refresh("New evidence")
        self.assertEqual((updated["id"], updated["name"]), (1, "Custom title"))
        self.assertEqual(updated["target_commitish"], self.api.main)
        self.assertEqual(updated["body"], f"Introduction\n{draft.START}\nNew evidence\n{draft.END}\nCredits")
        self.assertEqual({a["name"] for a in updated["assets"]}, {*self.files, "extra.pdf"})
        self.assertTrue(updated["draft"])

    def test_github_untagged_draft_is_verified_and_reused_on_the_next_run(self):
        # GitHub can replace the tag field with its internal draft handle
        # when the target commit is updated. Preserve the user's title.
        archive = f"khipu-research-{TAG}.zip"
        self.files = {archive: b"research"}
        notes = f"Khipu Research {TAG} brings together **4 experiments**.\n\nunzip {archive}"
        original = self.refresh(notes)
        self.api.release.update(name="Custom title", tag_name="untagged-44bddfd12b249743202a")
        self.api.main = "b" * 40
        self.api.writes.clear()
        result = self.refresh(notes + "\nSee the new calculations.")
        self.assertEqual(result["id"], original["id"])
        self.assertEqual(result["name"], "Custom title")
        self.assertEqual(result["target_commitish"], self.api.main)
        self.assertTrue(result["draft"])
        self.assertEqual(self.api.writes, [("PATCH", "releases/1")])
        self.assertEqual(draft.discover(self.api, TAG), (None, result))
        self.assertEqual(draft.discover(self.api, "v0.3.0"), (None, None))
        for change in ({"author": {"login": "owner"}}, {"draft": False},
                       {"body": result["body"].replace("unzip", "manual")},
                       {"body": result["body"].replace(TAG, "v0.3.0", 1)}):
            with self.assertRaises(ValueError):
                draft.managed(result | change, TAG)

    def test_stale_sha_existing_tag_or_published_release_prevents_writes(self):
        with self.assertRaisesRegex(ValueError, "main changed"):
            draft.update(self.api, TAG, "b" * 40, None, "Outdated", self.files)
        self.api.tags = [{"ref": "refs/tags/" + TAG}]
        with self.assertRaisesRegex(ValueError, "existing Git tag"):
            self.refresh()
        self.api.tags = []
        self.api.release = {"tag_name": TAG, "draft": False, "prerelease": False}
        with patch("builtins.print"):
            self.assertIsNone(draft.discover(self.api, TAG))
        self.assertEqual(draft.discover(self.api, "v0.3.0"), (TAG, None))
        self.assertFalse(self.api.writes)

    def test_unmanaged_drafts_and_manual_file_collisions_are_preserved(self):
        original = self.refresh()
        self.api.writes.clear()
        for change in ({"body": "Manual release"}, {"author": {"login": "owner"}}):
            self.api.release = original | change
            with self.assertRaises(ValueError):
                self.refresh()
        self.api.release = original
        self.api.release["assets"][-1]["uploader"] = {"login": "owner"}
        with self.assertRaisesRegex(ValueError, "manually"):
            self.refresh()
        self.assertFalse(self.api.writes)

    def test_bad_second_upload_leaves_previous_files_and_retry_recovers(self):
        original = self.refresh()
        self.files = {k: b"updated" + v for k, v in self.files.items()}
        self.api.corrupt = "ci-pending-SHA256SUMS"
        with self.assertRaisesRegex(ValueError, "verification failed"):
            self.refresh("New evidence")
        self.assertEqual(self.api.release["body"], original["body"])
        for old in original["assets"]:
            self.assertIn(old, self.api.release["assets"])
        self.api.corrupt = None
        result = self.refresh("New evidence")
        self.assertIn("New evidence", result["body"])
        self.assertEqual({a["name"] for a in result["assets"]}, set(self.files))

    def test_main_moves_during_staging(self):
        original = self.refresh()
        self.files["research.zip"] = b"superseded"
        with patch.object(draft, "current", side_effect=[True, False]):
            with self.assertRaisesRegex(ValueError, "main changed"):
                self.refresh("Superseded")
        for old in original["assets"]:
            self.assertIn(old, self.api.release["assets"])
