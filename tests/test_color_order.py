"""E05. Tiny exact nulls and checks of selection, weighting and verification."""
from fractions import Fraction
from itertools import pairwise, permutations, product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import color_order as study
from experiments.check_color_order import compare


def observed(matrix):
    return sum(x == y for row in matrix for x, y in pairwise(row))


def expectation(matrices):
    outcomes = [observed(m) for m in matrices]
    return Fraction(sum(outcomes), len(outcomes))


class ColorOrder(unittest.TestCase):
    def test_exact_expectations_against_exhaustive_rearrangements(self):
        table = ["AAB", "BAC", "CBC"]
        group = expectation(product(*(permutations(row) for row in table)))
        columns = product(*(permutations(col) for col in zip(*table)))
        position = expectation(zip(*draw) for draw in columns)
        self.assertEqual(study.counts(table), (6, 1, group, position))
        self.assertEqual(study.counts(["AAA", "BBB"]), (4, 4, 4, 2))
        self.assertEqual(study.counts(["ABA", "ABA"]), (4, 0, Fraction(4, 3), 0))

    def test_no_bridging_or_collapsing_ambiguous_readings(self):
        good = [(i, "K", 1, "MB:W", "MB") for i in (1, 2, 3)]
        self.assertIsNone(study.exclusion(2, good))
        for middle, reason in [
            ((3, "K", 1, "W", "W"), "irregular_slots"),
            ((2, "C", 1, "W", "W"), "broken_or_cut"),
            ((2, "R", 2, "W", "W"), "missing_or_multiple"),
            ((2, "K", None, "", ""), "missing_or_multiple"),
            ((2, "K", 1, "W:PK", "W"), "blank_or_unknown"),
        ]:
            self.assertEqual(study.exclusion(2, [good[0], middle, good[2]]), reason)
        matrix = [[("W:MB", "W"), ("W:KB", "W"), ("W", "W")]] * 2
        self.assertEqual(study.score([matrix], 0)["same"], 0)
        self.assertEqual(study.score([matrix], 1)["same"], 4)

    def test_site_weights_threshold_and_abstention(self):
        a = dict(observed=Fraction(1, 4), group=Fraction(1, 5), position=Fraction(1, 10),
                 groups=2, pairs=4, same=1)
        b = dict(observed=0, group=0, position=0, groups=5, pairs=100, same=0)
        result = study.summarize({"X": [a] * 3, "Y": [b, b]}, {"X": (5, 5), "Y": (5, 5)})
        self.assertEqual(result["balanced"]["observed"], Fraction(1, 8))
        self.assertIs(result["sites"]["X"]["passes"], True)
        self.assertIsNone(result["sites"]["Y"]["passes"])
        self.assertEqual(study.rates([a, b])["observed"], Fraction(1, 8))

    def test_recount_rejects_tampered_totals_and_means(self):
        with self.assertRaisesRegex(ValueError, "E05.full.same"):
            compare({"full": {"same": 1}}, {"full": {"same": 0}})
        with self.assertRaisesRegex(ValueError, "E05.position"):
            compare({"position": 0.125}, {"position": 0.126})
