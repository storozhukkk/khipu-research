"""Failure modes that must keep a research PR from passing."""
from contextlib import redirect_stderr
import io
import json
from pathlib import Path
import tempfile
import unittest

from scripts.ci.reproduce import compare_reports, full_tests
from scripts.ci.validate import needs_replay, validate


class Reproduction(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        for name in ("data", "scripts", "experiments", "reports"):
            (self.root / name).mkdir()
        for name in ("LOG.md", "DISCOVERY_REVIEWS.md", "SOURCES.md", "experiments/README.md"):
            self.write(name, "E01 S01")
        self.write("data/manifest.json", '[{"source":"S01"}]')
        self.write("experiments/E01.md", "Test")
        self.write("reports/inventory.json", "{}")
        self.write("reports/count.json", '{"hits":0}')
        self.write("scripts/count.py", "# Calculate")
        self.write("experiments/check_count.py", "# Verify")
        self.spec = dict(id="E01", title="Test", sources=["S01"], outcome="negative",
                         baseline="Position", limitation="One object", mode="run",
                         implementation="scripts/count.py", verification="experiments/check_count.py",
                         reports=["reports/count.json"], metrics={"Hits": "hits"})
        self.write("experiments/E01.json", json.dumps(self.spec))

    def write(self, name, value):
        (self.root / name).write_text(value, encoding="utf8")

    def test_scope_fails_closed(self):
        self.assertFalse(needs_replay(["README.md", "docs/ai.md"]))
        for names in ([], ["experiments/E01.md"], ["README.md", "scripts/build.py"],
                      ["data/manifest.json"], [".github/workflows/ci.yml"], ["reports/count.json"]):
            self.assertTrue(needs_replay(names))

    def test_unregistered_or_incomplete_research_is_rejected(self):
        self.assertEqual(validate(self.root), [self.spec])
        for fields in (dict(id="E02"), dict(sources=["S99"]), dict(baseline=" "),
                       dict(implementation="scripts/../bad.py"), dict(verification="experiments/missing.py"),
                       dict(reports=["reports/count.json"] * 2), dict(metrics={})):
            self.write("experiments/E01.json", json.dumps(self.spec | fields))
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                validate(self.root)
        self.write("experiments/E01.json", json.dumps(self.spec))
        self.write("experiments/E02.md", "Missing registration")
        with self.assertRaisesRegex(ValueError, "E02"):
            validate(self.root)

    def test_fresh_reports_must_match_every_byte_and_filename(self):
        work = self.root / "work"
        (work / "reports").mkdir(parents=True)
        self.write("work/reports/inventory.json", "{}")
        with self.assertRaisesRegex(ValueError, "count.json"):
            compare_reports(self.root, work)
        self.write("work/reports/count.json", '{"hits":1}')
        with self.assertRaisesRegex(ValueError, "differs"):
            compare_reports(self.root, work)
        self.write("work/reports/count.json", '{"hits":0}')
        compare_reports(self.root, work)
        self.write("work/reports/untracked.csv", "extra")
        with self.assertRaisesRegex(ValueError, "untracked"):
            compare_reports(self.root, work)

    def test_full_run_rejects_skips(self):
        (self.root / "tests").mkdir()
        self.write("tests/test_skip_fixture.py", "import unittest\n"
                   "class Example(unittest.TestCase):\n"
                   "    def test_example(self): self.skipTest('missing data')\n")
        with redirect_stderr(io.StringIO()), self.assertRaisesRegex(ValueError, "no skips"):
            full_tests(self.root)
