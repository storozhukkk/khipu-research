"""Global cutoff enumeration and independent control-cost check."""
from fractions import Fraction
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from score_cutoffs import Slot, best, observations, sweep
from experiments.check_score_cutoffs import cheapest_floor


def as_raw(slots):
    return [(s.block, s.score, s.control, s.hit, s.held_out) for s in slots]


class ScoreCutoffs(unittest.TestCase):
    def test_one_floor_across_blocks_no_split_ties(self):
        tied = (1, 0, 2.5)
        slots = [
            Slot((1, 1, 1), "A", False, True, False),
            Slot((1, 0, 3), "A", False, False, False),
            Slot(tied, "A", True, False, False),
            Slot(tied, "B", True, False, False),
            Slot(tied, "B", False, True, False),
            Slot((0, 0, 99), "B", False, False, False),
        ]
        points = list(sweep(slots, {"A": 4, "B": 1}))
        self.assertEqual(len(points), 5)
        self.assertEqual(points[0]["unused"], 15)
        self.assertEqual(points[-1]["unused"], 11)
        # A tied hit costs two alerts. Rejecting it leaves only A's 1/4.
        one = best(points, 1)
        self.assertEqual((one["alerts"], one["mean"], one["unused"]), (0, Fraction(1, 8), 14))
        two = best(points, 2)
        self.assertEqual((two["floor"], two["mean"], two["unused"]), (tied, Fraction(5, 8), 12))
        self.assertEqual(cheapest_floor(as_raw(slots), 2), tied)

    def test_every_small_tie_pattern_against_direct_thresholds(self):
        for scores in product(range(3), repeat=5):
            slots = [Slot((s,), "A", i < 2, i in (2, 3), False) for i, s in enumerate(scores)]
            policies = list(sweep(slots, {"A": 2}))
            for budget in range(3):
                valid = [v for v in range(4) if sum(s >= v for s in scores[:2]) <= budget]
                hits, threshold = max((sum(s >= v for s in scores[2:4]), v) for v in valid)
                expected = (threshold,) if hits else None
                chosen = best(policies, budget)
                self.assertEqual((chosen["hits"], chosen["floor"]), (hits, expected))
                self.assertEqual(cheapest_floor(as_raw(slots), budget), expected)

    def test_bad_rankings_rejected_before_accessing_labels(self):
        with self.assertRaisesRegex(ValueError, "sealed E11"):
            observations(b"changed")
