"""Offline checks for the public GitHub Pages artifact."""
import csv
from html.parser import HTMLParser
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from scripts import pages
from scripts.inkawasi_page import INKAWASI_INPUTS
from scripts.charts import study_data
from scripts.ci.validate import validate

ROOT = Path(__file__).resolve().parents[1]
ASSETS = {"index.html", "locale.js", "app.js", "style.css", "mark.svg",
          "cleveland.jpg", "dallas.jpg", "social-card.jpg", "inkawasi.js", "inkawasi.svg"}


class Pages(unittest.TestCase):
    def test_static_preview_and_photographs(self):
        meta, images = {}, {}

        class Page(HTMLParser):
            def handle_starttag(self, tag, attrs):
                values = dict(attrs)
                if tag == "meta" and "content" in values:
                    meta[values.get("property") or values.get("name")] = values["content"]
                if tag == "img" and "src" in values:
                    images[values["src"]] = values["alt"]

        Page().feed((ROOT / "site/index.html").read_text(encoding="utf8"))
        base = "https://storozhukkk.github.io/khipu-research/"
        self.assertEqual(meta["og:url"], base)
        self.assertEqual(meta["twitter:card"], "summary_large_image")
        self.assertEqual((meta["og:image:width"], meta["og:image:height"]), ("1200", "630"))
        for prefix in ("og", "twitter"):
            self.assertEqual(meta[f"{prefix}:image"], base + "social-card.jpg")
            for key in ("image:alt", "title", "description"):
                self.assertTrue(meta[f"{prefix}:{key}"])
        messages = pages.translations(ROOT)
        for name in ("cleveland.jpg", "dallas.jpg"):
            self.assertIn(images["./" + name], messages)
        for name in ("cleveland.jpg", "dallas.jpg", "social-card.jpg"):
            self.assertTrue((ROOT / "site" / name).read_bytes().startswith(b"\xff\xd8\xff"))

    def test_about_and_language_assets(self):
        messages = pages.translations(ROOT)
        self.assertEqual(messages["About the project"], ["О проекте", "Про проєкт", "Sobre el proyecto"])
        self.assertEqual(messages["Units"], ["Единицы", "Одиниці", "Unidades"])
        html = (ROOT / "site/index.html").read_text(encoding="utf8")
        self.assertIn('href="#about"', html)
        for lang in ("en", "ru", "uk", "es"):
            self.assertIn(f'lang="{lang}" value="{lang}"', html)
        for source in pages.read_json(ROOT, "site/i18n/about.json"):
            self.assertIn(source, html)

    def test_footer_links_to_translated_license_scopes(self):
        html = (ROOT / "site/index.html").read_text(encoding="utf8")
        footer = html.split("<footer", 1)[1].split("</footer>", 1)[0]
        messages = pages.translations(ROOT)
        base = "https://github.com/storozhukkk/khipu-research/blob/main/"
        for name, label, license_name in (
            ("LICENSE", "Project code (MIT)", "MIT"),
            ("LICENSE-CONTENT.md", "Original text, reports and diagrams (CC BY 4.0)", "CC BY 4.0"),
            ("THIRD_PARTY_NOTICES.md", "Separate terms for third-party materials", None),
        ):
            with self.subTest(name=name):
                self.assertIn(f'href="{base}{name}" data-i18n>{label}</a>', footer)
                self.assertTrue((ROOT / name).is_file())
                self.assertIn(label, messages)
                if license_name:
                    for translation in messages[label]:
                        self.assertIn(license_name, translation)

    def test_home_uses_the_published_correction_and_links_the_evidence_form(self):
        data = pages.dashboard(ROOT)
        readings = {row["edition"]: (row["sum_068"], row["ur067"])
                    for row in data["puruchuco"] if row["index"] == 1}
        self.assertEqual(readings["2024"], (6, 0))
        self.assertEqual(readings["2026"], (6, 6))
        html = (ROOT / "site/index.html").read_text(encoding="utf8")
        script = (ROOT / "site/app.js").read_text(encoding="utf8")
        for source in pages.read_json(ROOT, "site/i18n/welcome.json"):
            self.assertIn(source, html + script)
        for link in ("#home", "#overview", "#contribute", "#experiments/E01", "#roadmap"):
            self.assertIn(f'href="{link}"', html)
        self.assertIn("issues/new?template=evidence.yml", html)
        self.assertTrue((ROOT / ".github/ISSUE_TEMPLATE/evidence.yml").is_file())

    def test_inkawasi_links_reports_and_translates_the_interactive_sections(self):
        html = (ROOT / "site/index.html").read_text(encoding="utf8")
        script = (ROOT / "site/inkawasi.js").read_text(encoding="utf8")
        self.assertIn('href="#inkawasi"', html)
        for chapter in ("structure", "arithmetic", "alignment", "summaries"):
            self.assertIn(f'href="#inkawasi/{chapter}"', html)
            self.assertIn(f'id="ia-{chapter}"', html)
            self.assertTrue((ROOT / "docs" / "inkawasi" / chapter / "README.md").is_file())
        messages = pages.translations(ROOT)
        for source in pages.read_json(ROOT, "site/i18n/inkawasi.json"):
            self.assertIn(source, html + script)
            self.assertIn(source, messages)
        self.assertEqual(messages["Inkawasi"], ["Инкауаси", "Інкауасі", "Inkawasi"])

    def test_roadmap_is_curated_linked_and_translated(self):
        public = pages.dashboard(ROOT)["roadmap"]
        dictionary = pages.translations(ROOT)
        tasks = {task["number"] for task in public["tasks"]}
        self.assertEqual(tasks, {n for entry in public["directions"] for n in entry["issues"]})
        for task in public["tasks"]:
            self.assertIn(task["title"], dictionary)
        for entry in public["directions"]:
            for key in ("question", "finding", "next"):
                self.assertIn(entry[key], dictionary)
            for item in entry["evidence"]:
                self.assertTrue((ROOT / item["path"]).is_file())
        self.assertIn("Roadmap", dictionary)
        self.assertIn('href="#roadmap"', (ROOT / "site/index.html").read_text(encoding="utf8"))

    def test_roadmap_rejects_unreviewed_fields_and_dangling_links(self):
        task = {"number": 22, "type": "source", "title": "Audit a published claim"}
        evidence = {"path": "experiments/E01.md", "level": "exploratory"}
        entry = {"id": "T01", "status": "needs-data", "question": "How many?",
                 "finding": "Unknown", "next": "Check identities", "evidence": [evidence], "issues": [22]}
        register = {"directions": [entry], "tasks": [task]}
        with patch.object(pages, "read_json", return_value=register):
            self.assertEqual(pages.roadmap(ROOT), register)
        for invalid in (dict(entry, status="ready"), dict(entry, issues=[23]), dict(entry, issues=[]),
                        dict(entry, next=" "), dict(entry, private="secret"),
                        dict(entry, evidence=[dict(evidence, level="positive")]),
                        dict(entry, evidence=[dict(evidence, path="docs/../AGENTS.md")]),
                        dict(entry, evidence=[dict(evidence, path="docs/does-not-exist.md")])):
            with self.subTest(invalid=invalid), patch.object(pages, "read_json",
                    return_value=dict(register, directions=[invalid])), self.assertRaises(ValueError):
                pages.roadmap(ROOT)

    def test_invalid_translations_and_unlisted_files(self):
        root = self.public_checkout()
        folder = root / "site/i18n"
        (folder / "other.json").write_text('{"unpublished-sentinel":[]}', encoding="utf8")
        self.assertNotIn("unpublished-sentinel", pages.translations(root))
        for pair in (["a"], ["a", "b"], ["a", "b", ""], ["a", "b", "c {n}"], ["a", "b", 0], ["a", "b", "c"]):
            # A valid list with a different translation also fails on a conflicting key.
            (folder / "ai.json").write_text(json.dumps({"About the project": pair}), encoding="utf8")
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                pages.translations(root)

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

    def test_published_comparisons_preserve_units_and_denominators(self):
        data = pages.dashboard(ROOT)
        charts = {item["id"]: item["charts"] for item in data["studies"]}

        def values(chart):
            return [row["value"] for row in chart["rows"]]

        report = json.loads((ROOT / "reports/puruchuco.json").read_bytes())
        for chart, rule in zip(charts["E01"], ("intact", "all"), strict=True):
            editions = [report[edition]["067"][rule] for edition in ("okr", "2024", "2026")]
            self.assertEqual({total for _, total in editions}, {chart["total"]})
            self.assertEqual(values(chart), [hits for hits, _ in editions])

        weighted, pooled = charts["E02"]
        self.assertEqual(weighted["scale"], "fraction")
        self.assertAlmostEqual(values(weighted)[0], (27/52 + 23/46 + 7/10 + 11/21) / 4)
        self.assertEqual((values(pooled), pooled["total"]), ([68, 88, 45, 36, 30], 129))
        missing, controls = charts["E03"]
        self.assertEqual(values(missing), [330, 124, 0])
        self.assertEqual((values(controls), controls["total"]), ([0, 0, 0, 0], 324))
        strict, post_hoc = charts["E04"]
        self.assertEqual(strict["total"], len(data["ur006"]))
        self.assertEqual(post_hoc["total"], len(data["ur006"]))
        self.assertEqual((values(strict), values(post_hoc)), ([23, 22, 20], [24, 23, 21]))

    def public_checkout(self):
        """Copy only public inputs, without a Git checkout or local database."""
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        names = {*INKAWASI_INPUTS, "data/manifest.json", "LOG.md", "SOURCES.md", "DISCOVERY_REVIEWS.md",
                 "experiments/README.md", "reports/inventory.json", "assets/progress.json",
                 "catalog/ai.csv", "catalog/numbers.csv", "catalog/meaning.csv",
                 "research/directions.json", "theories/current/README.md"}
        for direction in pages.roadmap(ROOT)["directions"]:
            names.update(item["path"] for item in direction["evidence"])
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
        (root / "site/i18n").mkdir()
        for name in pages.DICTIONARIES:
            shutil.copyfile(ROOT / f"site/i18n/{name}.json", root / f"site/i18n/{name}.json")
        return root

    def test_build_publishes_only_dashboard_files_and_rejects_leftovers(self):
        root = self.public_checkout()
        output = root / "dist" / "pages"
        output.parent.mkdir()
        archive = output.parent / "private.zip"
        archive.write_bytes(b"unpublished-sentinel")
        # Clearing the process environment can drop empty Git settings on Windows.
        with patch.object(pages, "ROOT", root), patch.object(pages.os, "environ", {}):
            pages.main()
        self.assertEqual(json.loads((output / "data.json").read_bytes())["revision"], "local")
        for name in ("site/notes", "data/raw/file", "data/derived/corpus.db", "private/secrets"):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"unpublished-sentinel")
        sha = "a" * 40
        with (patch.object(pages, "ROOT", root),
              patch.object(pages.os, "environ", {"GITHUB_SHA": sha, "GITHUB_RUN_ID": "123"}),
              patch("subprocess.check_output", return_value=f"{sha} 1767225600\n") as git):
            pages.main()
            self.assertIn(sha, git.call_args.args[0])
        self.assertEqual({p.name for p in output.iterdir()}, ASSETS | {"data.json", "i18n.json"})
        self.assertEqual(json.loads((output / "i18n.json").read_bytes()), pages.translations(ROOT))
        self.assertEqual(archive.read_bytes(), b"unpublished-sentinel")
        for path in output.iterdir():
            self.assertNotIn(b"unpublished-sentinel", path.read_bytes())
        data = json.loads((output / "data.json").read_bytes())
        self.assertEqual((data["revision"], data["updated"], data["runId"]), (sha, "2026-01-01", "123"))
        self.assertEqual(data["inkawasi"], pages.dashboard(ROOT)["inkawasi"])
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
            spec.pop("charts", None)
            spec.update(id=study, plan=f"experiments/{study}-plan.md", forecast=f"experiments/{study}.csv",
                        reports=[f"reports/{study.lower()}.json"],
                        metrics={"New metric": "nested.0", "Passed": "ok", "Reason": "reason", "Ways": "ways"},
                        notes="unpublished-sentinel")
            (root / f"experiments/{study}.json").write_text(json.dumps(spec), encoding="utf8")
            for name in (f"experiments/{study}.md", spec["plan"], spec["forecast"]):
                (root / name).write_text("fixture", encoding="utf8")
            report = {"nested": [-1.25, "unpublished-sentinel"], "ok": False,
                      "reason": "Insufficient data", "ways": 9007199254740993}
            (root / spec["reports"][0]).write_text(json.dumps(report), encoding="utf8")
        data = pages.dashboard(root)
        self.assertEqual([item["id"] for item in data["studies"][-2:]], ["E900", "E1000"])
        self.assertEqual(data["roadmap"], pages.roadmap(ROOT))
        item = data["studies"][-1]
        self.assertEqual(item["metrics"], {"New metric": -1.25, "Passed": False,
                                           "Reason": "Insufficient data", "Ways": "9007199254740993"})
        self.assertEqual(len(item["charts"]), 1)
        chart = item["charts"][0]
        self.assertEqual(chart["scale"], "profile")
        self.assertEqual(chart["rows"], [{"label": "New metric", "value": -1.25},
                                         {"label": "Passed", "value": False},
                                         {"label": "Reason", "value": "Insufficient data"},
                                         {"label": "Ways", "value": "9007199254740993"}])
        self.assertIs(chart["rows"][1]["value"], False)
        self.assertNotIn("unpublished-sentinel", json.dumps(data))

    def test_build_resolves_charts_from_current_report(self):
        root = self.public_checkout()
        record = root / "experiments/E01.json"
        spec = json.loads(record.read_bytes())
        spec["charts"] = [
            {"title": "Matches", "note": "Same family", "scale": "count", "total": "okr.067.all.1",
             "values": {"OKR": "okr.067.all.0", "Revised": "2026.067.all.0"}},
            {"title": "Control", "note": "Fixed design", "scale": "count", "total": 20,
             "values": {"Offset": "okr.067.offset_checks.4.0"}},
        ]
        record.write_text(json.dumps(spec), encoding="utf8")

        def first_study():
            pages.build(root)
            return json.loads((root / "dist/pages/data.json").read_bytes())["studies"][0]

        charts = first_study()["charts"]
        self.assertEqual(charts[0], {"title": "Matches", "note": "Same family", "scale": "count",
                                     "total": 20, "rows": [{"label": "OKR", "value": 16},
                                                           {"label": "Revised", "value": 17}]})
        self.assertEqual(charts[1]["rows"], [{"label": "Offset", "value": 0}])
        report = root / spec["reports"][0]
        changed = json.loads(report.read_bytes())
        changed["okr"]["067"]["all"] = [18, 21]
        report.write_text(json.dumps(changed), encoding="utf8")
        updated = first_study()
        self.assertEqual(updated["metrics"]["OKR matches on UR067"], 18)
        self.assertEqual(updated["charts"][0]["rows"][0]["value"], 18)
        self.assertEqual(updated["charts"][0]["total"], 21)
        self.assertEqual(updated["charts"][1]["total"], 20)

    def test_explicit_charts_only_publish_selected_scalars(self):
        chart = {"title": "Change", "note": "Signed difference", "scale": "number",
                 "values": {"Method": "gain.0", "Control": "gain.1"}}
        spec = {"id": "E90", "metrics": {"Passed": "passed"}, "charts": [chart]}
        data = study_data(spec, {"passed": False, "gain": [-0.1, 0.5, "unpublished-sentinel"]})
        self.assertEqual(data["charts"][0]["rows"], [{"label": "Method", "value": -0.1},
                                                      {"label": "Control", "value": 0.5}])
        self.assertNotIn("unpublished-sentinel", json.dumps(data))
        self.assertNotIn("gain.0", json.dumps(data))

    def test_invalid_chart_definitions_and_values_fail_the_build(self):
        study = {"id": "E90", "metrics": {"Trials": "n"}}
        chart = {"title": "Results", "note": "Fixed rule", "scale": "count", "values": {"Hits": "hits"}}
        report = {"hits": 2, "n": 3}
        invalid = [None, [], {}, [None], [{}], [dict(chart, title=" ")], [dict(chart, note=False)],
                   [dict(chart, scale="profile")], [dict(chart, values={})], [dict(chart, values={"": "hits"})],
                   [dict(chart, values={"Hits": "missing"})], [dict(chart, values={"Hits": 1})],
                   [dict(chart, typo=True)], [dict(chart, total=1)], [dict(chart, total="unknown")],
                   [dict(chart, total=True)], [dict(chart, total=0)], [dict(chart, total=2**53)],
                   [dict(chart, scale="number", total="n")]]
        for charts in invalid:
            with self.subTest(charts=charts), self.assertRaisesRegex(ValueError, "E90"):
                study_data(dict(study, charts=charts), report)
        for scale, values in {
            "count": [-1, 2.5, "1e3", " 0", "3.0", "9007199254740992"],
            "fraction": [-0.1, 1.1, "0.5"],
            "number": [True, None, float("nan"), float("inf"), 2**53, [], {}, "0"],
        }.items():
            for value in values:
                with self.subTest(scale=scale, value=value), self.assertRaisesRegex(ValueError, "E90 chart 1"):
                    study_data(dict(study, charts=[dict(chart, scale=scale)]), dict(report, hits=value))
