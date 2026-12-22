"""Offline checks for the public GitHub Pages artifact."""
import csv
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from scripts import pages
from scripts.ci.validate import validate

ROOT = Path(__file__).resolve().parents[1]
ASSETS = {"index.html", "app.js", "style.css", "mark.svg"}


class Pages(unittest.TestCase):
    def test_live_reports_and_links(self):
        data = pages.dashboard(ROOT)
        for key, name in (("inventory", "reports/inventory.json"), ("progress", "assets/progress.json")):
            self.assertEqual(data[key], json.loads((ROOT / name).read_text(encoding="utf8")))
        studies = {item["id"]: item for item in data["studies"]}
        self.assertEqual(set(studies), {p.stem for p in (ROOT / "experiments").glob("E*.json")})
        self.assertNotIn("plan", studies["E01"])
        self.assertEqual(studies["E04"]["forecast"], "experiments/E04-forecast.csv")
        self.assertEqual(studies["E01"]["metrics"]["OKR matches on UR067"], 16)
        entries = {item["id"]: item for item in data["catalog"]}
        ids = set()
        for path in (ROOT / "catalog").glob("*.csv"):
            with path.open(encoding="utf-8-sig", newline="") as stream:
                for row in csv.DictReader(stream):
                    ids.add(row["id"])
                    item = entries[row["id"]]
                    self.assertEqual(item["topic"], path.stem)
                    self.assertEqual(item["status"], row.get("status", "work"))
                    self.assertEqual(item["title"], row.get("work") or row["claim"])
                    self.assertEqual(len(item["parts"]), 3)
                    self.assertTrue(item["links"])
                    for label, url in item["links"]:
                        self.assertTrue(label and url.startswith("https://"))
        self.assertEqual(len(data["catalog"]), len(ids))
        self.assertEqual({row["edition"] for row in data["puruchuco"]}, {"okr", "2024", "2026"})
        self.assertTrue(all(isinstance(row["index"], int) for row in data["puruchuco"]))
        pairs = data["ur006"]
        self.assertEqual([row["pair"] for row in pairs], list(range(1, 25)))
        self.assertTrue(all(isinstance(v, int) for row in pairs for v in row.values()))
        self.assertEqual((pairs[2]["loop"], pairs[2]["post_loop"]), (0, 9))
        self.assertEqual((pairs[7]["figure_loop"], pairs[7]["predicted_loop"]), (10, 9))

    def public_checkout(self):
        """Copy only public inputs, without a Git checkout or local database."""
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        names = {"data/manifest.json", "LOG.md", "SOURCES.md", "DISCOVERY_REVIEWS.md",
                 "experiments/README.md", "reports/inventory.json", "assets/progress.json",
                 "catalog/ai.csv", "catalog/numbers.csv", "catalog/meaning.csv"}
        for spec in validate(ROOT):
            names.update(spec["reports"])
            names.update(spec[k] for k in ("implementation", "verification", "plan", "forecast") if k in spec)
            names.update([f"experiments/{spec['id']}.json", f"experiments/{spec['id']}.md"])
        for name in names:
            (root / name).parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(ROOT / name, root / name)
        (root / "site").mkdir()
        for name in ASSETS:
            (root / "site" / name).write_text(name, encoding="utf8")
        return root

    def test_build_publishes_only_dashboard_files_and_rejects_leftovers(self):
        root = self.public_checkout()
        output = root / "dist" / "pages"
        output.parent.mkdir()
        archive = output.parent / "private.zip"
        archive.write_bytes(b"unpublished-sentinel")
        with patch.object(pages, "ROOT", root), patch.dict("os.environ", clear=True):
            pages.main()
        self.assertEqual(json.loads((output / "data.json").read_bytes())["revision"], "local")
        for name in ("site/notes", "data/raw/file", "data/derived/corpus.db", "private/secrets"):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"unpublished-sentinel")
        sha = "a" * 40
        with (patch.object(pages, "ROOT", root),
              patch.dict("os.environ", GITHUB_SHA=sha, GITHUB_RUN_ID="123"),
              patch("subprocess.check_output", return_value=f"{sha} 1767225600\n") as git):
            pages.main()
            self.assertIn(sha, git.call_args.args[0])
        self.assertEqual({p.name for p in output.iterdir()}, ASSETS | {"data.json"})
        self.assertEqual(archive.read_bytes(), b"unpublished-sentinel")
        for path in output.iterdir():
            self.assertNotIn(b"unpublished-sentinel", path.read_bytes())
        data = json.loads((output / "data.json").read_bytes())
        self.assertEqual((data["revision"], data["updated"], data["runId"]), (sha, "2026-01-01", "123"))
        (output / "leftover.txt").touch()
        with self.assertRaisesRegex(ValueError, "leftover"):
            pages.build(root)

    def test_new_registered_study_resolves_only_selected_metrics(self):
        root = self.public_checkout()
        for ledger in ("LOG.md", "SOURCES.md", "DISCOVERY_REVIEWS.md", "experiments/README.md"):
            with (root / ledger).open("a", encoding="utf8") as stream:
                stream.write("\nE900 E1000\n")
        for study in ("E900", "E1000"):
            spec = json.loads((root / "experiments/E04.json").read_bytes())
            spec.update(id=study, plan=f"experiments/{study}-plan.md", forecast=f"experiments/{study}.csv",
                        reports=[f"reports/{study.lower()}.json"], metrics={"New metric": "nested.0"},
                        notes="unpublished-sentinel")
            (root / f"experiments/{study}.json").write_text(json.dumps(spec), encoding="utf8")
            for name in (f"experiments/{study}.md", spec["plan"], spec["forecast"]):
                (root / name).write_text("fixture", encoding="utf8")
            (root / spec["reports"][0]).write_bytes(b'{"nested":[42,"unpublished-sentinel"]}')
        data = pages.dashboard(root)
        self.assertEqual([item["id"] for item in data["studies"][-2:]], ["E900", "E1000"])
        self.assertEqual(data["studies"][-1]["metrics"], {"New metric": 42})
        self.assertNotIn("unpublished-sentinel", json.dumps(data))
