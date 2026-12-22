"""Use real Git graphs to check the ordering of research commits."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/ci/history.py"
PLAN = "experiments/E02-plan.md"
FORECAST = "reports/color_forecast.sha256"
REPORT = "reports/color_transfer.json"
MANIFEST = "experiments/E02.json"
STUDY = {"id": "E02", "plan": PLAN, "forecast": FORECAST, "reports": [REPORT]}
RESULTS = {MANIFEST: json.dumps(STUDY), "experiments/E02.md": "Study", REPORT: "{}"}


class History(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-q", "-b", "main")
        self.commit({"experiments/E01.json": '{"id":"E01"}'})
        self.git("switch", "-qc", "research")

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=ci@example.org",
                        "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *args],
                       check=True, cwd=self.root, capture_output=True)

    def commit(self, files):
        for name, value in files.items():
            path = self.root / name
            path.parent.mkdir(exist_ok=True)
            path.write_text(value, encoding="utf-8")
        self.git("add", "--", *files)
        self.git("commit", "-qm", "Record study files")

    def validate(self, error=None):
        result = subprocess.run([sys.executable, SCRIPT, "--base", "main", "--head", "HEAD"],
                                cwd=self.root, capture_output=True, text=True)
        if error:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stderr)
        else:
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_plan_then_digest_then_results_survive_base_merge(self):
        self.commit({PLAN: "Plan"})
        self.commit({FORECAST: "Digest"})
        self.commit(RESULTS)
        self.git("switch", "-q", "main")
        self.commit({"README.md": "Updated"})
        self.git("switch", "-q", "research")
        self.git("merge", "-q", "-m", "Bring in main", "main")
        self.validate()

    def test_joint_freeze_and_later_documentation(self):
        self.commit({PLAN: "Plan", FORECAST: "Digest"})
        self.commit(RESULTS)
        self.validate()
        self.git("branch", "-f", "main", "HEAD")
        self.commit({"experiments/E02.md": "Correction"})
        self.validate()
        self.commit({FORECAST: "Changed"})
        self.commit({FORECAST: "Digest"})
        self.validate("preserve the original forecast")

    def test_late_plan(self):
        self.commit({FORECAST: "Digest"})
        self.commit({PLAN: "Plan"})
        self.commit(RESULTS)
        self.validate("commit the plan")

    def test_results_in_forecast_commit(self):
        self.commit({PLAN: "Plan", FORECAST: "Digest", REPORT: "{}"})
        self.commit(RESULTS)
        self.validate("commit results after the forecast")

    def test_plan_changed_after_freeze(self):
        self.commit({PLAN: "Plan", FORECAST: "Digest"})
        self.commit({PLAN: "Revised", **RESULTS})
        self.validate("keep frozen")

    def test_result_on_parallel_branch_is_not_a_later_commit(self):
        self.commit({PLAN: "Plan"})
        self.git("branch", "separate")
        self.commit({FORECAST: "Digest"})
        self.git("switch", "-q", "separate")
        self.commit(RESULTS)
        self.git("merge", "-q", "-m", "Bring in forecast", "research")
        self.validate("commit results after the forecast")
