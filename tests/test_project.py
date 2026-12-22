import csv
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build
import catalog_page
import find
import inputs
import progress
import puruchuco as experiment


class Offline(unittest.TestCase):
    def test_catalogue_links_and_fields(self):
        ids = set()
        for path in (ROOT / "catalog").glob("*.csv"):
            with path.open(encoding="utf-8-sig", newline="") as f:
                for row in csv.DictReader(f, strict=True):
                    self.assertNotIn(None, row)
                    self.assertNotIn(row["id"], ids)
                    ids.add(row["id"])
                    for name, value in row.items():
                        if name != "code_url":
                            self.assertTrue(value and value.strip(), (path, row["id"], name))
        self.assertTrue({"M01", "N25", "A20"} <= ids)
        self.assertEqual(catalog_page.build().encode(), (ROOT/"catalog/index.html").read_bytes())

    def test_markdown_paths(self):
        for md in ROOT.rglob("*.md"):
            if {"raw", "derived", ".git", "private", "dist", ".venv"}.intersection(md.relative_to(ROOT).parts):
                continue
            for href in re.findall(r"\]\(([^)]+)\)", md.read_text(encoding="utf8")):
                if href.startswith(("https://", "http://", "#", "mailto:")):
                    continue
                target = (md.parent / unquote(href.split("#")[0])).resolve()
                self.assertTrue(target.is_relative_to(ROOT) and target.exists(), (str(md), href))

    def test_progress_matches_readme_and_diagram(self):
        data = json.loads((ROOT / "assets/progress.json").read_text(encoding="utf8"))
        block, svg = progress.render(data)
        text = (ROOT / "README.md").read_text(encoding="utf8")
        self.assertEqual(progress.update(text, block), text)
        self.assertEqual((ROOT / "assets/progress.svg").read_text(encoding="utf8"), svg)
        labels = [node.text for node in ET.fromstring(svg).findall(".//{*}text")]
        self.assertEqual(labels[::2], [stage["title"] for stage in data["stages"]])

    def test_progress_preserves_prose_and_requires_markers(self):
        before = "Introduction\n" + progress.START + "\nold\n" + progress.END + "\nConclusion"
        self.assertEqual(progress.update(before, "new"), before.replace("old", "new"))
        for invalid in ("", before + before, progress.END + progress.START):
            with self.assertRaises(ValueError):
                progress.update(invalid, "new")

    def test_fail_closed_on_changed_data(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            path = base / "sample"
            expected = dict(source="S", name="sample", sha256=hashlib.sha256(b"expected").hexdigest())
            path.write_bytes(b"changed")
            with patch.object(inputs, "RAW", base), patch.object(inputs, "LOCK", [expected]):
                with self.assertRaisesRegex(ValueError, "expected"):
                    inputs.require(download=True)
                self.assertEqual(path.read_bytes(), b"changed")

    def test_break_on_each_side_even_if_matching(self):
        cord = experiment.Cord
        source = {p: cord(1, "K") for p in range(14, 74)}
        left = {p: cord(3, "K") for p in range(13, 33)}
        right = dict(left)
        left[14] = cord(3, "C")
        right[15] = cord(9, "K")
        source[54] = cord(1, "B")
        rows = experiment.align(source, left, right, "test")
        self.assertEqual(experiment.score(rows, "067", "all"), [20, 20])
        self.assertEqual(experiment.score(rows, "067", "intact"), [18, 18])
        self.assertEqual(experiment.score(rows, "066", "intact"), [18, 19])
        self.assertEqual([r["index"] for r in rows if r["broken_067"]], [1, 2])

    def test_positive_does_not_discard_wrong_zero_target(self):
        rows = [{"sum_068": 3, "ur067": 0, "zero_knot_067": 0, "broken_067": 0}]
        self.assertEqual(experiment.score(rows, "067", "positive"), [0, 1])
        rows[0]["zero_knot_067"] = 1
        self.assertEqual(experiment.score(rows, "067", "positive"), [0, 0])

    def test_exclude_subsidiary_detect_duplicate(self):
        with sqlite3.connect(":memory:") as c:
            c.execute("create table kfg(edition,book,name,value,termination,knots)")
            c.executemany("insert into kfg values('2024','A',?,?,'K',null)", [("p1", 2),("p1s1", 4)])
            self.assertEqual(experiment.series(c, "2024", "", "A", 1)[1].value, 2)
            c.execute("insert into kfg select * from kfg where name='p1'")
            with self.assertRaises(ValueError):
                experiment.series(c, "2024", "", "A", 1)

    def test_safe_source_links(self):
        for url in ("file:///secret", "javascript:alert(1)", "https://me:pass@host.com"):
            with self.assertRaises(ValueError):
                catalog_page.link(url, "source")


@unittest.skipUnless(build.DB.exists(), "Run scripts/build.py for integration checks")
class Snapshot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(build.DB.as_uri() + "?mode=ro", uri=True)
        cls.addClassCleanup(cls.db.close)

    def test_counts(self):
        expected = json.loads((ROOT / "reports/inventory.json").read_text(encoding="utf8"))
        self.assertEqual(build.counts(self.db), expected)
        self.assertEqual(expected["objects"], 619)
        self.assertEqual(expected["unmatched_knots"], 526)
        self.assertEqual(expected["summary"], 650)
        self.assertEqual(expected["literature"], 745)
        self.assertEqual(self.db.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_unknown_is_not_zero(self):
        rows = self.db.execute("""SELECT pos,raw_sum,zero_knots,termination FROM cords
             WHERE kh='KH0304' AND pos IN (13,28) AND level=1 ORDER BY pos""").fetchall()
        self.assertEqual(rows, [(13, 0, 2, "K"), (28, None, 0, "B")])

    def test_reports(self):
        rows, stats = experiment.analyze(self.db)
        self.assertEqual(stats["okr"]["067"]["mismatches"], [1, 16, 17, 19])
        self.assertEqual(stats["2024"]["067"]["positive"], [12, 14])
        self.assertEqual(stats["2026"]["067"]["positive"], [13, 15])
        self.assertEqual(stats["2026"]["067"]["intact"], [16, 18])
        self.assertEqual(stats["2026"]["066"]["intact"], [17, 18])
        self.assertEqual(stats, json.loads((ROOT/"reports/puruchuco.json").read_text()))
        with (ROOT/"reports/puruchuco.csv").open(newline="") as f:
            self.assertEqual(list(csv.DictReader(f)), [{k:str(v) for k,v in r.items()} for r in rows])

    def test_find_sources(self):
        self.assertEqual(len(list(find.search("G750", "prior"))), 1)
        self.assertEqual(len(list(find.search("g774", "prior"))), 2)
        self.assertTrue(any("URTN_2007" in r for r in find.search("KH0304", "kbcr")))
        self.assertTrue(any("N26" in r for r in find.search("puruchuco", "catalog")))
