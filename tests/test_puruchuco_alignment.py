"""E12. Compare both reductions with individual assignments on small cycles."""
from itertools import product
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "experiments"))
from puruchuco_alignment import cycle
from check_puruchuco_alignment import check_example, lower_bound


class PairedMargins(unittest.TestCase):
    def test_shared_target_cannot_match_only_one_of_two_equal_sums(self):
        sources = [(2, False), (2, False)]
        targets = [(None, None), (2, 1)]
        self.assertEqual(cycle(sources, targets)[0], 0)
        # Distinct free sums can give all four shifted hits and no published ones.
        self.assertEqual(cycle([(0, True)] * 2, [(None, None)] * 2)[0], -4)

    def test_every_two_column_example_against_direct_assignments(self):
        # Two sums have at most two free addends in total. Targets can be
        # fixed to 0 or 1. Two fresh sums and a fresh target also fit in 0..5.
        for a, b, x, y, u, v in product((None, 0, 1), repeat=6):
            sources = [(a or 0, a is None), (1 + (b or 0), b is None)]
            targets = [(x, y), (u, v)]
            domains = [range(6) if z is None else (z,) for z in (a, b, x, y, u, v)]
            best = min((i == p) + (i == q) + (1 + j == r) + (1 + j == s)
                       - (1 + j == p) - (1 + j == q) - (i == r) - (i == s)
                       for i, j, p, q, r, s in product(*domains))
            self.assertEqual(cycle(sources, targets)[0], best)
            self.assertEqual(lower_bound((((a,), (x, y)), ((1, b), (u, v))), 1), best)

    def test_non_symmetric_rotation_has_a_direction(self):
        targets = [(3, 3), (1, 1), (2, 2)]
        sources = [(1, False), (2, False), (3, False)]
        self.assertEqual(cycle(sources, targets)[0], -6)
        self.assertEqual(cycle(sources[::-1], targets[::-1])[0], 0)

    def test_verifier_rejects_overwritten_fixed_cord_and_impossible_scores(self):
        table = {f"UR068 p{i}": 1 for i in range(14, 74)}
        table.update({f"{name} p{i}": 3 for name in ("UR066", "UR067") for i in range(13, 33)})
        table["UR066 p13"] = None
        example = dict(shift=4, released=[], assigned={"UR066 p13": 3}, published=40, shifted=40)
        check_example(table, example, (0, 4, ()))
        with self.assertRaisesRegex(ValueError, "assignments"):
            check_example(table, dict(example, assigned={"UR067 p13": 3}), (0, 4, ()))
        with self.assertRaisesRegex(ValueError, "scores"):
            check_example(table, dict(example, published=39, shifted=39), (0, 4, ()))
