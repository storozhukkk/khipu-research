"""Exercise release assembly against an isolated Git history, including in CI replay."""
from hashlib import sha256
import json
from pathlib import Path
import posixpath
import re
import subprocess
import tempfile
import unittest
from urllib.parse import urlsplit
from zipfile import ZipFile

from scripts import pages
from scripts.ci import bundle
from scripts.ci.validate import validate

ROOT = Path(__file__).resolve().parents[1]
STEM = "khipu-research-v0.2.0"
INKAWASI_TOPICS = ("structure", "arithmetic", "alignment", "summaries")


class Bundle(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output([
            "git", "-c", "user.name=Test", "-c", "user.email=ci@example.org",
            "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *args,
        ], cwd=self.root).decode("utf8").strip()

    def write(self, name, content):
        target = self.root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.git("init", "-q", "-b", "main")
        names = {"scripts/build.py", "tests/test_project.py", "docs/numbers.md", "reports/inventory.json", *bundle.PUBLIC}
        names.add("docs/data-use.md")
        names.update(f"tests/test_inkawasi_{topic}.py" for topic in INKAWASI_TOPICS)
        for direction in pages.roadmap(ROOT)["directions"]:
            names.update(item["path"] for item in direction["evidence"])
        for spec in validate(ROOT):
            names.update(spec["reports"])
            names.update(spec[key] for key in ("implementation", "verification", "plan", "forecast") if key in spec)
            names.update([f"experiments/{spec['id']}.json", f"experiments/{spec['id']}.md"])
        for name in names - {"CITATION.cff"}:
            self.write(name, (ROOT / name).read_bytes())
        self.write("CITATION.cff", b'{"version":"0.2.0"}')
        excluded = {"private/notes.md", "data/raw/records.csv", "data/derived/corpus.sqlite",
                    "scripts/ci/private/extra.py", "catalog/extra.csv", "experiments/unlisted.csv",
                    "experiments/E26-draft.md",
                    "dist/previous.zip", "dist/pages/data.json", "site/local.js", "site/i18n/private.json",
                    "docs/inkawasi/summaries/unlisted.csv", "docs/inkawasi/structure/draft.md",
                    "docs/inkawasi/arithmetic/unlisted.json", "scripts/inkawasi/alignment/private.py"}
        for name in excluded:
            self.write(name, b"unpublished-sentinel")
        self.git("add", "-f", "--", *sorted(names | excluded))
        self.git("commit", "-qm", "Snapshot")
        self.sha = self.git("rev-parse", "HEAD")
        self.args = dict(tag="v0.2.0", sha=self.sha, run_id="123",
                         summary="## Research CI\r\n\r\nTest summary\r\n", notes="Test notes\r\n")
        self.output = self.root / "artifacts"

    def check_manifest(self, files):
        expected = sorted(f"{sha256(b).hexdigest()}  {p}" for p, b in files.items() if p != "SHA256SUMS")
        self.assertEqual(sorted(files["SHA256SUMS"].decode().splitlines()), expected)

    def check_report_links(self, files):
        for topic in INKAWASI_TOPICS:
            self.assertIn(f"docs/inkawasi/{topic}/README.md", files.keys())
        targets = set()
        for name, content in files.items():
            if not name.endswith(".md"):
                continue
            for href in re.findall(r"\]\(([^)]+)\)", content.decode()):
                link = urlsplit(href)
                if link.path and not (link.scheme or link.netloc):
                    target = posixpath.normpath(posixpath.join(posixpath.dirname(name), link.path))
                    if name.startswith("docs/inkawasi/") or target.startswith("experiments/"):
                        targets.add(target)
        missing = sorted(targets.difference(files))
        self.assertFalse(missing, f"Missing report link targets: {missing}")
        # The linked reconstruction imports both modules from its own directory.
        for module in ("extract", "inventory"):
            self.assertIn(f"scripts/inkawasi/structure/{module}.py", files.keys())

    def test_pinned_public_bundle_and_both_checksum_files(self):
        self.output.mkdir()
        bundle.build(self.root, self.output, **self.args)
        assets = {p.name: p.read_bytes() for p in self.output.iterdir()}
        self.assertEqual(set(assets), {"SHA256SUMS", "REPRODUCIBILITY.md", f"{STEM}.zip"})
        self.check_manifest(assets)
        with ZipFile(self.output / f"{STEM}.zip") as archive:
            self.assertTrue(all(n.startswith(f"{STEM}/") for n in archive.namelist()))
            files = {n.removeprefix(f"{STEM}/"): archive.read(n) for n in archive.namelist()}
        self.check_manifest(files)
        self.assertNotIn(b"unpublished-sentinel", b"".join(files.values()))
        self.check_report_links(files)
        for path in ("scripts/build.py", "tests/test_project.py", "docs/numbers.md", "CITATION.cff",
                     "reports/ur006.csv", "experiments/E04-forecast.csv",
                     "experiments/E05-deviation.md", "experiments/E14-inspection.md", "experiments/E26-map.md",
                     "LICENSE", "LICENSE-CONTENT.md", "THIRD_PARTY_NOTICES.md",
                     "data/manifest.json", "catalog/index.html", ".agents/skills/autoresearch/SKILL.md"):
            self.assertEqual(files[path], (self.root / path).read_bytes())
        data = json.loads(files["dashboard/data.json"])
        self.assertEqual(data["roadmap"], json.loads(files["research/directions.json"]))
        self.assertEqual(data["inkawasi"]["structure"]["printed"], 606)
        for direction in data["roadmap"]["directions"]:
            for item in direction["evidence"]:
                self.assertIn(item["path"], files)
        self.assertEqual((data["revision"], data["runId"]), (self.sha, "123"))
        for name in ("app.js", "locale.js", "inkawasi.js", "inkawasi.svg", "cleveland.jpg", "dallas.jpg", "social-card.jpg"):
            self.assertEqual(files[f"dashboard/{name}"], files[f"site/{name}"])
        self.assertNotIn("dashboard/social-card.html", files)
        translations = json.loads(files["dashboard/i18n.json"])
        self.assertEqual(translations["About the project"], ["О проекте", "Про проєкт", "Sobre el proyecto"])
        self.assertEqual(files["RELEASE_NOTES.md"], b"Test notes\n")
        report = files["REPRODUCIBILITY.md"]
        self.assertEqual(report, assets["REPRODUCIBILITY.md"])
        self.assertIn(self.sha.encode(), report)
        self.assertIn(b"/actions/runs/123", report)
        self.assertTrue(report.endswith(b"## Research CI\n\nTest summary\n"))

        # A newer commit, dirty index and working tree cannot change the pinned release.
        self.write("site/app.js", b"new revision")
        self.git("commit", "-qm", "New site", "--", "site/app.js")
        self.write("reports/inventory.json", b"invalid")
        self.git("add", "--", "reports/inventory.json")
        self.write("README.md", b"local edits")
        other = self.root / "rebuilt"
        bundle.build(self.root, other, **self.args)
        self.assertEqual({p.name: p.read_bytes() for p in other.iterdir()}, assets)

    def test_missing_license_blocks_release(self):
        for name in ("LICENSE", "LICENSE-CONTENT.md"):
            with self.subTest(name=name):
                self.git("rm", "--cached", "-q", "--", name)
                self.git("commit", "-qm", f"Omit {name}")
                revision = self.git("rev-parse", "HEAD")
                self.git("restore", "--source", self.sha, "--staged", "--", name)
                with self.assertRaisesRegex(ValueError, name):
                    bundle.build(self.root, self.output, **(self.args | {"sha": revision}))
                self.assertFalse(self.output.exists())

    def test_invalid_input_or_stale_output_fails_closed(self):
        for fields in (dict(tag="../invalid"), dict(tag="v0.2.1"), dict(sha="HEAD"), dict(run_id=""),
                       dict(summary=" "), dict(notes="")):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                bundle.build(self.root, self.output, **(self.args | fields))
        self.assertFalse(self.output.exists())
        self.write("artifacts/leftover.zip", b"preserve")
        with self.assertRaisesRegex(ValueError, "fresh output"):
            bundle.build(self.root, self.output, **self.args)
        self.assertEqual((self.output / "leftover.zip").read_bytes(), b"preserve")

    def test_reject_symlink_in_commit_without_following_it(self):
        oid = self.git("rev-parse", "HEAD:README.md")
        self.git("update-index", "--cacheinfo", f"120000,{oid},site/app.js")
        self.git("commit", "-qm", "Unsafe site asset")
        self.args["sha"] = self.git("rev-parse", "HEAD")
        with self.assertRaisesRegex(ValueError, "site/app.js"):
            bundle.build(self.root, self.output, **self.args)
        self.assertFalse(self.output.exists())
