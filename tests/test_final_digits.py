"""Offline controls for E07, including a small synthetic cord inventory."""
from contextlib import closing
from fractions import Fraction
from pathlib import Path
import sqlite3
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from final_digits import analyze, category, profile, screen

LIMITS = {9: Fraction("0.85"), 0: Fraction("0.02")}


class FinalDigits(unittest.TestCase):
    def test_accessions_are_screened_before_scoring(self):
        codes = {"A": "va-24", "B": "VA 24", "C": "s/n", "D": None, "E": "VA24a"}
        self.assertEqual(screen(codes), dict(A="shared", B="shared", C="no_digit", D="no_digit",
                                             E="unique"))

    def test_values_are_not_imputed(self):
        self.assertEqual([category(total, 0) for total in (None, 22, 23, 992, 993)],
                         ["no_knot", "outside", "in_range", "in_range", "outside"])
        self.assertEqual([category(total, 1) for total in (0, 20, 30)],
                         ["zero_sum", "mixed_outside", "mixed_in_range"])

    def test_object_weights_and_undefined_ratio(self):
        groups = {"a": [30], "b": [28, 29, 32]}
        equal = profile(groups, detail=True)
        self.assertEqual(equal["shares"][0], 0.5)
        self.assertEqual(equal["excess"], 0.33333333)
        self.assertEqual(profile(groups, pooled=True)["excess"], 0)
        self.assertIsNone(equal["cw"])
        with self.assertRaisesRegex(ValueError, "Abstain"):
            profile(groups, forecast=LIMITS)

    def test_endings_are_separate_from_zero_values_and_damage(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE TABLE objects(kh, museum_num, alias, archive_num)")
            db.execute("CREATE TABLE cords(kh, termination, raw_sum, zero_knots, level)")
            for i in range(50):
                db.execute("INSERT INTO objects VALUES (?, ?, 'AS', 100)", (i, str(i)))
                db.executemany("INSERT INTO cords VALUES (?, 'K', ?, 0, 1)",
                               [(i, v) for v in [*range(23, 33), 30]])
                db.execute("""
                    INSERT INTO cords VALUES (?1, 'K', 0, 1, 1), (?1, 'K', NULL, 0, 1),
                        (?1, 'K', 40, 1, 1), (?1, 'B', 50, 0, 1), (?1, 'C', 50, 0, 1),
                        (?1, 'K', 60, 0, -1), (?1, 'K', 70, 0, 2)
                """, (i,))
            result = analyze(db, LIMITS)
        p = result["primary"]
        self.assertEqual(p["counts"], [50] * 10)
        self.assertEqual((p["cw"], p["excess"]), (1, 0))
        self.assertFalse(p["nine_pass"] or p["zero_pass"])
        self.assertEqual(result["pooled_cords"]["counts"][0], 100)
        self.assertEqual(result["including_damage"]["readings"], 550)
        self.assertEqual(result["including_mixed"]["readings"], 550)
        self.assertEqual(result["broken_or_cut"]["readings"], 50)
