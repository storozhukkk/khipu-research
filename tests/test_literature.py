"""Exercise the two monitor jobs without network access or GitHub writes."""
from contextlib import redirect_stdout
from dataclasses import replace
from datetime import date
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from scripts.ci import literature as monitor

TODAY = date(2026, 12, 22)
PAPER = monitor.Work("Inka khipu cords", "A. Researcher", TODAY, "Crossref", "article", "10.1234/example")


class LiteratureMonitor(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.output = Path(directory) / "output"
        self.event = Path(directory) / "event.json"
        self.env = {
            "GITHUB_OUTPUT": str(self.output), "GITHUB_EVENT_PATH": str(self.event),
            "GITHUB_REPOSITORY": monitor.REPO, "GITHUB_REF": "refs/heads/main",
            "GITHUB_SHA": "current", "GITHUB_EVENT_NAME": "schedule",
        }
        self.enterContext(patch.object(monitor.os, "environ", self.env))
        self.enterContext(patch.object(monitor, "SOURCES", {"Crossref": Mock(return_value=[PAPER])}))
        self.github = self.enterContext(patch.object(monitor, "github"))
        self.github.return_value = {"object": {"sha": "current"}, "number": 4, "html_url": "issue-url"}
        self.records = self.enterContext(patch.object(monitor, "records", return_value=[]))
        self.log = self.enterContext(redirect_stdout(io.StringIO()))

    def preview(self):
        monitor.scan(TODAY)
        self.github.assert_not_called()
        self.records.assert_called_with("issues?state=all&per_page=100")
        line, = self.output.read_text(encoding="utf8").splitlines()
        self.assertTrue(line.startswith("candidates="))
        self.env["CANDIDATES"] = line.removeprefix("candidates=")
        return json.loads(self.env["CANDIDATES"])

    def test_multilingual_titles_and_unrelated_names(self):
        for title in ("Quipus y contabilidad andina", "O sistema numérico Inca e o Quipu",
                      "Open Khipu Repository", "Incan quipus", "The Andean khipus of Ica",
                      "Itinerario de un khipu: tejiendo los hilos de su historia"):
            self.assertTrue(monitor.relevant(title), title)
        for title in ("Quipu Buffers: Knotted-Encoded Trajectory Records for Robotics",
                      "Quipus de María Wiesse", "Quipu superstructure in the Universe", "Inca textiles"):
            self.assertFalse(monitor.relevant(title), title)

    def test_history_cross_index_overlap_and_partial_outage(self):
        monitor.SOURCES.update({
            "arXiv": Mock(side_effect=OSError("private detail")),
            "OpenAlex": Mock(return_value=[
                replace(PAPER, title="An alternate title for Inka khipu cords"),
                replace(PAPER, identifier="https://openalex.org/W789"),
                replace(PAPER, identifier="10.48550/arxiv.2607.00185", title="Andean quipus"),
                replace(PAPER, identifier="10.1234/two", title="The Quipu superstructure"),
                replace(PAPER, identifier="10.1234/x--y", title="Another Andean quipu"),
            ]),
        })
        candidates = self.preview()
        self.assertEqual([c["source"] for c in candidates], ["Crossref"])
        self.assertIn("::warning::arXiv unavailable", self.log.getvalue())
        self.assertNotIn("private detail", self.log.getvalue())
        self.assertIn("Ambiguous titles", self.log.getvalue())
        self.assertIn("OpenAlex skipped an unsupported", self.log.getvalue())
        self.assertNotIn("OpenAlex unavailable", self.log.getvalue())

    def test_late_alias_connects_different_titles_and_identifiers(self):
        preprint = replace(PAPER, title="Andean quipus", identifier="10.48550/arxiv.2612.12345")
        alias = replace(PAPER, title=preprint.title, source="OpenAlex")
        records = [PAPER, preprint, alias]
        self.assertEqual(monitor.select(records, set(), TODAY), [PAPER])
        already_reviewed = monitor.keys("", preprint.identifier)
        self.assertEqual(monitor.select(records, already_reviewed, TODAY), [])

    def test_total_outage_stops_before_creating_output(self):
        monitor.SOURCES["Crossref"].side_effect = ValueError("bad feed")
        with self.assertRaisesRegex(SystemExit, "All literature sources failed"):
            monitor.scan(TODAY)
        self.assertFalse(self.output.exists())
        self.records.assert_not_called()
        self.github.assert_not_called()

    def test_rolling_window_and_oldest_first_limits(self):
        self.assertEqual(monitor.window(TODAY), (date(2026, 12, 1), TODAY))
        self.assertEqual(monitor.window(date(2027, 1, 5))[0], date(2026, 12, 7))
        monitor.SOURCES["Crossref"].return_value = [
            replace(PAPER, date=day, title=f"Andean khipus {day}", identifier=f"10.1234/{day}")
            for day in [date(2026, 11, 30), date(2026, 12, 23)] + [date(2026, 12, i) for i in range(8, 0, -1)]
        ]
        self.assertEqual([c["date"] for c in self.preview()], [f"2026-12-0{i}" for i in range(1, 7)])
        self.assertIn("New candidates · 8", self.log.getvalue())
        self.env["CANDIDATES"] = json.dumps([{}] * 7)
        with self.assertRaisesRegex(ValueError, "batch size"):
            monitor.open_reviews(TODAY)

    def test_scheduled_write_and_retry_after_closure(self):
        monitor.SOURCES["Crossref"].return_value = [replace(
            PAPER, title="Inka <i>khipu</i> cords [click](https://evil.example)\n@user #123",
            authors="A. Example\n::warning::@user")]
        self.preview()
        monitor.open_reviews(TODAY)
        calls = [c.args for c in self.github.call_args_list if len(c.args) > 1]
        self.assertEqual([path for path, data in calls], ["labels", "issues"])
        self.assertEqual(calls[0][1]["name"], "literature")
        created = calls[1][1]
        self.assertEqual(created["labels"], ["literature"])
        self.assertIn("<!-- khipu-literature:10.1234/example -->", created["body"])
        self.assertIn("https://doi.org/10.1234/example", created["body"])
        for unsafe in ("@user", "evil.example", "#123", "<i>", "\n::warning::"):
            self.assertNotIn(unsafe, created["title"] + created["body"])
        self.records.return_value = [created | {"state": "closed", "title": "Already reviewed"}]
        self.github.reset_mock()
        monitor.open_reviews(TODAY)
        self.github.assert_called_once_with("git/ref/heads/main")

    def test_explicit_dispatch_only_on_current_upstream_main(self):
        self.preview()
        for name, value in (("GITHUB_REPOSITORY", "user/fork"), ("GITHUB_REF", "refs/heads/test"),
                            ("GITHUB_EVENT_NAME", "pull_request")):
            with patch.dict(self.env, {name: value}), self.assertRaises(ValueError):
                monitor.open_reviews(TODAY)
        self.env["GITHUB_EVENT_NAME"] = "workflow_dispatch"
        self.event.write_text('{"inputs":{"create_issues":"false"}}', encoding="utf8")
        with self.assertRaisesRegex(ValueError, "preview"):
            monitor.open_reviews(TODAY)
        self.github.assert_not_called()
        self.event.write_text('{"inputs":{"create_issues":"true"}}', encoding="utf8")
        with patch.dict(self.env, {"GITHUB_SHA": "old"}), self.assertRaisesRegex(SystemExit, "newer"):
            monitor.open_reviews(TODAY)
        self.records.side_effect = [[], [{"name": "literature"}]]
        monitor.open_reviews(TODAY)
        self.assertEqual([c.args[0] for c in self.github.call_args_list if len(c.args) > 1], ["issues"])

    def test_only_publication_links_are_accepted(self):
        for identifier in ("https://evil.example", "10.1234/x-->bad", "10.1234/x\nextra"):
            with self.assertRaises(ValueError):
                monitor.link(identifier)
        self.assertEqual(monitor.link("10.48550/arxiv.2612.12345"), "https://arxiv.org/abs/2612.12345")
        self.assertEqual(monitor.link("10.1234/a(b)"), "https://doi.org/10.1234/a%28b%29")
