"""Contracts for E13's calibration, slot filters and accounting."""
import csv
from io import StringIO
from itertools import product
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from abstention import accepted, calibrate, cutoff, forecast, METHODS
from score_abstention import count, summary
from experiments.check_abstention import eligible


class Abstention(unittest.TestCase):
    def test_strict_ties_and_no_promotions(self):
        pools = {"A": [10, 8, 7], "B": [8, 8, 5], "C": [1, 1, 1]}
        boundary = cutoff(pools, "C")
        self.assertEqual(boundary, 8)
        self.assertEqual(accepted([10, 8, 8], boundary), 1)
        self.assertEqual(accepted([], boundary), 0)
        self.assertEqual(accepted([8, 7], None), 2)
        self.assertIsNone(cutoff({"A": [1], "B": []}, "B"))
        with self.assertRaises(ValueError):
            cutoff({"A": [9, 8, 7]}, "A")

    def test_rank_definition_matches_count_even_with_ties(self):
        for pool in product(range(3), repeat=6):
            boundary = cutoff({"x": pool[:3], "y": pool[3:]}, "z")
            for score in range(4):
                self.assertEqual(bool(accepted([score], boundary)), eligible(score, pool, 2))

    def test_no_held_out_sham_or_variants_in_training(self):
        def choices(v):
            return {m: [((), (0, 0, v))]*3 for m in METHODS}
        displays = {("Huacho", 0): choices(20), ("Pachacamac", 0): choices(9),
                    ("Ica", 0): choices(3), ("Ica", 1): choices(999)}
        initial = calibrate(displays)
        displays["Huacho", 0] = choices(-10)
        displays["Ica", 1] = choices(-20)
        after = calibrate(displays)
        for m in METHODS:
            key = ("Huacho", m)
            self.assertEqual(initial[key], after[key])
            self.assertEqual(initial["Pachacamac", m][1], after["Pachacamac", m][1])
            self.assertNotEqual(initial["Pachacamac", m][0], after["Pachacamac", m][0])

    def test_match_smaller_prefix_for_each_display(self):
        data = ["block,trial,method,slot,kh,pos,displayed,proposal,first,second,ratio"]
        for name in ("A", "B"):
            for m in METHODS:
                scores = [3, 2, 1] if name == "B" else ([6, 5, 4] if m == "paired" else [4, 2, 1])
                for slot, value in enumerate(scores, 1):
                    data.append(f"{name},0,{m},{slot},1,{slot},2,3,0,0,{value}")
        output, _ = forecast("\n".join(data).encode())
        rows = [r for r in csv.DictReader(StringIO(output.decode())) if r["block"] == "A"]
        self.assertEqual([r["filtered"] for r in rows], list("100111"))
        self.assertEqual([r["matched"] for r in rows], list("100100"))

    def test_weighting_denominators_and_decision_boundary(self):
        def block(n, correct, kept, sham):
            return {"trials": n, "paired": {"original": {"exact": correct}, "filtered": dict(
                exact=kept, issued=n, covered=n, alerts=sham)}}
        rows = {i: block(10, 10, 9, 3 if i < 4 else 0) for i in range(8)}
        result = summary(rows, "paired", "filtered")
        self.assertTrue(result["passed"])
        self.assertEqual(result["retention"], 0.9)
        self.assertEqual(result["lost"], 8)
        self.assertEqual(result["abstentions"], 160)
        rows[7] = block(100, 100, 90, 1)
        self.assertFalse(summary(rows, "paired", "filtered")["passed"])
        rows[7] = block(100, 100, 100, 0)
        rows[0] = block(10, 10, 0, 0)
        # 154 of 170 pooled hits survive, while the eight-block fraction is 80%.
        result = summary(rows, "paired", "filtered")
        self.assertFalse(result["passed"])
        self.assertEqual(result["retention"], 0.8)

    def test_reject_misordered_forecasts(self):
        bad = b"block,trial,method,slot\nB,0,paired,1\n"
        with self.assertRaisesRegex(ValueError, "order"):
            count({"A": ({1: (2,)}, {})}, bad)
