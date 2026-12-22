"""Exercise the release page with public study metadata and isolated Git history."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import pages
from scripts.ci import release_notes, summary

ROOT = Path(__file__).resolve().parents[1]


class ReleaseNotes(unittest.TestCase):
    def test_studies_measurements_and_replay_instructions(self):
        rows = []
        for study in pages.validate(ROOT):
            primary = study["reports"][0]
            report = {primary: pages.read_json(ROOT, primary)}
            rows.append((study, report, report))
        inputs = len(pages.read_json(ROOT, "data/manifest.json"))
        evidence = summary.render(rows, inputs=inputs, tests=123)
        args = dict(sha="b" * 40, tag="v0.2.0", previous=None, run_id="345")
        with patch.object(release_notes, "_changes", return_value=[]):
            notes = release_notes.render(ROOT, **args, summary=evidence)
            for stale in ("", evidence.replace("### E01", "### E99"),
                          evidence.replace(f"**{inputs} input", "**0 input")):
                with self.assertRaises(ValueError):
                    release_notes.render(ROOT, **args, summary=stale)
        self.assertIn(f"**{len(rows)} experiments**", notes)
        self.assertIn("**123 tests passed**", notes)
        self.assertIn("/actions/runs/345", notes)
        self.assertIn("git checkout --detach " + args["sha"], notes)
        self.assertIn("unzip khipu-research-v0.2.0.zip", notes)
        self.assertIn("python -m scripts.ci.reproduce", notes)
        self.assertIn("REPRODUCIBILITY.md", notes)
        self.assertIn("--directory dashboard", notes)
        for study, _, _ in sorted(rows, key=lambda row: int(row[0]["id"][1:]))[-8:]:
            self.assertIn(f"/blob/{args['sha']}/experiments/{study['id']}.md", notes)
        self.assertNotIn("/blob/main/", notes)

    def test_selected_results_keep_distinct_units_and_limitations(self):
        studies = {study["id"]: study for study in pages.studies(ROOT)}
        first = release_notes._highlight(studies["E01"], "source")
        self.assertIn("**16/18**", first)
        self.assertIn("broken or cut", first)
        second = release_notes._highlight(studies["E02"], "source")
        self.assertIn("56.08%", second)
        self.assertIn("67.71%", second)
        self.assertIn(studies["E02"]["limitation"], second)
        self.assertIn("Shared IDs **0**", release_notes._highlight(studies["E03"], "source"))
        fourth = release_notes._highlight(studies["E04"], "source")
        self.assertIn("**23/24**", fourth)
        self.assertNotIn("**24/24**", fourth)

    def test_untrusted_text_stays_inside_table(self):
        study = dict(id="E99", title="](https://example.org) | <b>Danger</b>", outcome="negative",
                     limitation="@ghost\n## Unexpected heading",
                     charts=[dict(scale="profile", title="New study",
                                  rows=[dict(label="X", value="<!-- marker -->")])])
        row = release_notes._highlight(study, "source")
        self.assertEqual(row.count("|"), 4)
        for pattern in ("https://", "<b>", "<!--", "\n", "@ghost"):
            self.assertNotIn(pattern, row)

    def test_first_parent_changelog_stops_at_previous_tag(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)

            def git(*args):
                return subprocess.check_output(
                    ["git", "-c", "user.name=Test", "-c", "user.email=ci@example.org",
                     "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *args],
                    cwd=root, encoding="utf8",
                ).strip()

            git("init", "-q", "-b", "main")
            git("commit", "-q", "--allow-empty", "-m", "Earlier release")
            git("tag", "v0.1.0")
            git("switch", "-qc", "study")
            git("commit", "-q", "--allow-empty", "-m", "Study internals")
            git("switch", "-q", "main")
            git("merge", "--no-ff", "-q", "study", "-m", "Merge pull request #7 from example/study",
                "-m", "[T02] Test group position\n\n<!-- untrusted body -->")
            git("commit", "-q", "--allow-empty", "-m", "[TOOLS] Add charts for @ghost")
            sha = git("rev-parse", "HEAD")
            git("commit", "-q", "--allow-empty", "-m", "Later revision")
            changes = "\n".join(release_notes._changes(root, sha, "v0.1.0"))
            self.assertIn("/pull/7)", changes)
            self.assertIn("Test group position", changes)
            self.assertIn(f"/commit/{sha})", changes)
            self.assertIn("Add charts", changes)
            for excluded in ("Study internals", "untrusted body", "@ghost", "Earlier release", "Later revision"):
                self.assertNotIn(excluded, changes)
            self.assertIn("Earlier release", "\n".join(release_notes._changes(root, sha, None)))
