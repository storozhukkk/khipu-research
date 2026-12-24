"""Finite controls for E25, independent of the workbook downloads."""
from fractions import Fraction
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from lluta import evaluate, scenario, seal, shares


def point(col, total=1):
    return tuple(total if c == col else 0 for c in range(10))


class Lluta(unittest.TestCase):
    def test_separate_support_and_sparse_row(self):
        x = [shares(point(i)) for i in range(7)]
        y = [point(i, i + 10) for i in range(6)] + [point(0)]
        score = scenario(x, y)
        self.assertEqual(score["mean"], {"paired": 0, "source": 1, "target": 1, "gain": 1})
        self.assertEqual(score["orders"]["tied"], 1)
        self.assertTrue(all(omission["gain"] == 1 for omission in score["omissions"]))
        self.assertEqual(score["row_seven"]["paired"], 1)

    def test_ties_are_inclusive_and_keep_row_weights(self):
        score = scenario([shares(point(0))] * 7, [point(0, i+1) for i in range(7)])
        self.assertEqual(score["orders"], {"count": 720, "better": 0, "tied": 720,
                                           "first_rank": 1, "last_rank": 720})
        self.assertEqual(score["mean"]["gain"], 0)

    def test_focal_row_and_omitted_row_cannot_enter_the_profile(self):
        # A large donor and a tiny donor get equal votes. A third omitted row
        # would change all errors if retained. The focal row has no weight.
        x = [shares(point(i)) for i in (0, 1, 2, 0)]
        y = [point(0, 30), point(1, 10000), point(0), point(0)]
        _, errors = evaluate(x, y, [0, 1, 2])
        self.assertEqual(errors[0], {"paired": 0, "source": 1, "target": Fraction(1, 2)})
        self.assertEqual(errors[1]["target"], 1)

    def test_invalid_rows_and_changed_forecast_fail(self):
        for row in ([1] * 9, [0] * 10, [-1] + [2] * 9):
            with self.assertRaises(ValueError):
                shares(row)
        with self.assertRaisesRegex(ValueError, "forecast"):
            seal([[shares(point(0))] * 7] * 2)
