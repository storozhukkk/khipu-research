"""Use real Git graphs to check the ordering of research commits."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.ci.history import preflight


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/ci/history.py"
PLAN = "experiments/E02-plan.md"
POLICY = "docs/preflight.md"
DECISION = """## Research preflight

- **Issue** #42
- **Claim** 12345
- **Closest work** experiments/E01.json
- **Gap** Can a warning identify incorrect matches?
- **Alternatives** Reliability varies with ambiguity or only with the number of rows.
- **New evidence or control** Compare a warning with rejecting every case.
- **Provenance and exposure** Reuse known examples as development data.
- **Data use** development
- **Independent units** 1 physical khipu with simulated changes.
- **Minimum effect** One fewer wrong address without losing a correct address on the fixed cases.
- **Feasibility** A finite synthetic test can distinguish the rules on one record.
- **Additional units** 0 for this exhaustive comparison on a single known record.
- **If supported** Evaluate the rule on a separate archive.
- **If rejected** Retire the warning.
- **Stop when** All specified cases have been tested.
- **Reopen when** New recording methods change the observed inputs.
"""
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
        self.commit({"experiments/E01.json": '{"id":"E01"}', POLICY: "Current policy"})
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
        self.commit({PLAN: DECISION})
        self.commit({FORECAST: "Digest"})
        self.commit(RESULTS)
        self.git("switch", "-q", "main")
        self.commit({"README.md": "Updated"})
        self.git("switch", "-q", "research")
        self.git("merge", "-q", "-m", "Bring in main", "main")
        self.validate()

    def test_joint_freeze_and_later_documentation(self):
        self.commit({PLAN: DECISION, FORECAST: "Digest"})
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
        self.commit({PLAN: DECISION})
        self.commit(RESULTS)
        self.validate("commit the plan")

    def test_results_in_forecast_commit(self):
        self.commit({PLAN: DECISION, FORECAST: "Digest", REPORT: "{}"})
        self.commit(RESULTS)
        self.validate("commit results after the forecast")

    def test_plan_changed_after_freeze(self):
        self.commit({PLAN: DECISION, FORECAST: "Digest"})
        self.commit({PLAN: "Revised", **RESULTS})
        self.validate("keep frozen")

    def test_result_on_parallel_branch_is_not_a_later_commit(self):
        self.commit({PLAN: DECISION})
        self.git("branch", "separate")
        self.commit({FORECAST: "Digest"})
        self.git("switch", "-q", "separate")
        self.commit(RESULTS)
        self.git("merge", "-q", "-m", "Bring in forecast", "research")
        self.validate("commit results after the forecast")

    def test_preflight_uses_committed_plan_before_scoring(self):
        self.commit({PLAN: "Plan"})
        (self.root / PLAN).write_text(DECISION, encoding="utf-8")
        self.validate("Research preflight")

    def test_prior_work_must_exist_on_base_even_if_pr_deletes_policy(self):
        self.git("rm", "-q", POLICY)
        self.commit({PLAN: DECISION.replace("experiments/E01.json", "new.md"), "new.md": "Later"})
        self.validate("Closest work")

    def test_historical_base_without_preflight_still_checks_order(self):
        self.git("rm", "-q", POLICY)
        self.git("commit", "-qm", "Historical baseline")
        self.git("branch", "-f", "main", "HEAD")
        self.commit({PLAN: "Original plan", FORECAST: "Digest"})
        self.commit(RESULTS)
        self.validate()
        self.commit({PLAN: "Changed plan"})
        self.validate("keep frozen")

    def test_source_review_needs_no_experiment(self):
        self.commit({"docs/source-review.md": "Reviewed archival references."})
        self.validate()


class Preflight(unittest.TestCase):
    def test_published_example_and_blank_template(self):
        example = (ROOT / POLICY).read_text(encoding="utf-8").split("```md\n")[1].split("```")[0]
        preflight(example, {"catalog/numbers.csv"})
        template = (ROOT / "experiments/PLAN.md").read_text(encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "complete 'Issue'"):
            preflight(template, set())

    def test_external_reference(self):
        preflight(DECISION.replace("experiments/E01.json", "https://doi.org/10.1086/691682"), set())

    def test_direct_assignment_can_report_unknown_sample_shortfall(self):
        plan = DECISION.replace("12345", "assigned").replace("0 for this exhaustive comparison on a single known record.",
                                                              "unknown until identity overlap is resolved.")
        self.assertEqual(preflight(plan, {"experiments/E01.json"})["Claim"], "assigned")

    def test_invalid_fields(self):
        for original, change, error in (
            ("#42", "#0", "approved issue"),
            ("12345", "pending", "Claim"),
            ("**Data use** development", "**Data use** exhausted", "Data use"),
            ("1 physical", "0 physical", "Independent units"),
            ("0 for this", "-2 for this", "Additional units"),
            ("experiments/E01.json", "https:///missing", "Closest work"),
            ("experiments/E01.json", "file:///private", "Closest work"),
            ("- **Issue** #42", "- **Issue** #42\n- **Issue** #43", "'Issue'"),
            ("- **Gap**", "## Another section\n- **Gap**", "'Gap'"),
            ("Can a warning identify incorrect matches?", "TBD", "'Gap'"),
            ("- **Feasibility**", "- **Unrelated**", "'Feasibility'"),
            ("Retire the warning.", "Evaluate the rule on a separate archive.", "distinct implications"),
        ):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, error):
                preflight(DECISION.replace(original, change), {"experiments/E01.json"})
