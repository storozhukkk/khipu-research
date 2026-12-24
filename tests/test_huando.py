"""E26 controls for missing observations, signs and source verification."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "experiments"))
from huando import grid, score, score_grid, split
from check_huando import verify, worksheet


class Huando(unittest.TestCase):
    def test_unknown_is_never_a_zero_even_if_a_subtotal_matches(self):
        scored = score_grid(grid(10, 2, 1), 8)
        self.assertEqual(scored["counts"], {"hit": 0, "miss": 4, "indeterminate": 2, "unscored": 3})
        self.assertEqual(scored["compatible"], [])
        cells = scored["grid"]
        self.assertEqual(cells["subtract"]["unavailable"],
                         {"prediction": None, "residual": None, "status": "indeterminate"})
        self.assertEqual(cells["subtract"]["subtract"]["residual"], -1)
        self.assertTrue(all(cell["prediction"] is None for cell in cells["separate"].values()))

    def test_all_compatible_signs_are_kept(self):
        result = score_grid(grid(50, 7, 7), 50)
        self.assertEqual(result["compatible"], [
            {"lower": "add", "subsidiary": "subtract"},
            {"lower": "subtract", "subsidiary": "add"},
        ])
        self.assertEqual(result["counts"]["hit"], 2)

    def test_absent_reading_cannot_replace_an_explicit_zero(self):
        cords = {p: [0] for p in range(2, 8)}
        self.assertEqual(split(cords, 8, set()), ([0] * 6, [0] * 6))
        cords[4] = []
        with self.assertRaisesRegex(ValueError, "Missing input"):
            split(cords, 8, set())

    def test_changed_predictions_fail_before_reading_any_top(self):
        with self.assertRaisesRegex(ValueError, "forecast"):
            score({"group8": {}}, {})

    @unittest.skipUnless((ROOT / "data/derived/corpus.sqlite").exists(), "Build corpus first")
    def test_recount_rejects_a_false_hit_or_a_completed_broken_top(self):
        uri = (ROOT / "data/derived/corpus.sqlite").as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            values = worksheet(db)
        report = json.loads((ROOT / "reports/huando.json").read_text())
        verify(values, report)
        report["group8"]["grid"]["add"]["add"]["status"] = "hit"
        with self.assertRaisesRegex(ValueError, "discrepancy"):
            verify(values, report)
        report["group7"]["max"] = report["group7"]["min"]
        with self.assertRaisesRegex(ValueError, "interval"):
            verify(values, report)
