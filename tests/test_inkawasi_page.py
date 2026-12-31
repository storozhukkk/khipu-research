"""Check the public Inkawasi dashboard without raw or replay inputs."""
from collections import Counter
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from scripts.inkawasi_page import INKAWASI_INPUTS, inkawasi

ROOT = Path(__file__).resolve().parents[1]


class InkawasiPage(unittest.TestCase):
    def test_catalogue_groups_keep_numeric_order_and_abstentions(self):
        data = inkawasi(ROOT)
        self.assertEqual(set(data), {"structure", "arithmetic", "repeated", "alignment", "summaries"})
        self.assertEqual(data["repeated"], dict(lines_only=12, distinct_only=4, neither=4))
        self.assertEqual(data["structure"], dict(printed=606, pendants=428, deeper_paths=85,
                                                 paths=513, repeat_references=93, disputed_clusters=2))
        series = data["arithmetic"]
        self.assertEqual([(s["id"], s["total"], s["scored"], s["balanced"], s["strict"]) for s in series],
                         [("UR267A", 29, 26, 15, 14), ("UR267B", 26, 25, 11, 10),
                          ("UR275", 26, 26, 11, 10), ("UR268", 33, 28, 1, 1)])
        self.assertEqual(Counter(g for s in series for g in s["groups"]),
                         dict(strict=35, balanced=3, mismatch=67, unscored=9))
        self.assertEqual(series[0]["groups"][:4], ["strict", "mismatch", "mismatch", "unscored"])
        self.assertEqual(series[0]["groups"][27], "balanced")
        self.assertEqual(series[1]["groups"][10], "unscored")
        self.assertEqual(series[3]["groups"][17], "unscored")

    def test_alignment_outside_printed_windows_and_joined_pairs(self):
        data = inkawasi(ROOT)
        self.assertEqual(data["alignment"], [
            dict(left="UR267A", right="UR255", stable=0,
                 forward=dict(maximum=11, alignments=4368, forced=0),
                 reverse=dict(maximum=11, alignments=4368, forced=0)),
            dict(left="UR267B", right="UR256", stable=0,
                 forward=dict(maximum=4, alignments=36, forced=2),
                 reverse=dict(maximum=3, alignments=3, forced=1)),
        ])
        self.assertEqual(data["summaries"], [
            dict(long="UR260", short="UR259", input=694, output=31, peak=116,
                 knownInput=424, knownOutput=18, unknownOutputs=6),
            dict(long="UR264", short="UR265", input=4677, output=30, peak=180,
                 knownInput=2142, knownOutput=27, unknownOutputs=3),
        ])

    def public_checkout(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        for name in INKAWASI_INPUTS:
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, root / name)
        return root

    def test_only_selected_fields_from_current_public_reports(self):
        root = self.public_checkout()
        docs = root / "docs/inkawasi"
        (docs / "summaries/notes.json").write_text("unpublished-sentinel", encoding="utf8")
        path = docs / "structure/summary.json"
        report = json.loads(path.read_bytes())
        report["totals"]["notes"] = "unpublished-sentinel"
        path.write_text(json.dumps(report), encoding="utf8")
        path = docs / "arithmetic/outcomes.csv"
        header, *lines = path.read_text(encoding="utf8").splitlines()
        path.write_text("\n".join([header, *reversed(lines)]), encoding="utf8")
        path = docs / "summaries/README.md"
        path.write_text(path.read_text(encoding="utf8").replace("4,677 / 30", "4,678 / 30"), encoding="utf8")
        expected = inkawasi(ROOT)
        expected["summaries"][1]["input"] = 4678
        self.assertEqual(inkawasi(root), expected)

    def test_invalid_or_inconsistent_evidence_stops_publication(self):
        for name, before, after in [
            ("structure/summary.json", '"printed": 606', '"printed": 607'),
            ("structure/summary.json", '"disputed_clusters": 2', '"disputed_clusters": "notes"'),
            ("arithmetic/outcomes.csv", "UR267B,primary,1,", "UR267B,primary,2,"),
            ("arithmetic/outcomes.csv", "scored,False,False,False", "scored,False,False,True"),
            ("arithmetic/results.json", '"strict": 10', '"strict": 11'),
            ("alignment/alignments.csv", "2,window,tree,reverse", "2,window,tree,forward"),
            ("alignment/stability.json", '"stable_reverse": []', '"stable_reverse": [[15, 12]]'),
            ("summaries/README.md", "UR260 → UR259", "UR259 → UR260"),
        ]:
            with self.subTest(name=name, before=before):
                root = self.public_checkout()
                path = root / "docs/inkawasi" / name
                source = path.read_text(encoding="utf8")
                self.assertIn(before, source)
                path.write_text(source.replace(before, after), encoding="utf8")
                with self.assertRaises(ValueError):
                    inkawasi(root)
