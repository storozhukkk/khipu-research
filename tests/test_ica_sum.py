"""Small controls for E06. No source database required."""
import sqlite3
from contextlib import closing
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from ica_sum import Group, read_groups, scan


class IcaSum(unittest.TestCase):
    key = ("T", 1, "A", 1, 2)

    def test_width_missing_nonpositive_damage_and_numbering(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE TABLE cords(kh, cluster_id, pos, raw_sum, termination, n_knots, zero_knots, level)")
            for i, values in enumerate(((2,), (None, 1, 2, 3, 4), (1, 0, 2, 3, 4), (2, 3, 4, 5, 6))):
                for j, value in enumerate(values):
                    db.execute("INSERT INTO cords VALUES ('A',?,?,?,?,?,?,1)",
                               (7 - i, 5*i + j + 1, value, "B" if j == 3 else "K",
                                int(value is not None), int(value == 0)))
            db.execute("INSERT INTO cords VALUES ('A',4,9,1,'K',1,0,2)")
            groups, counts = read_groups(db)
        self.assertEqual(groups, [Group("A", 4, 16, (2, 3, 4, 5, 6), True)])
        self.assertEqual(counts["missing_sum"], 1)
        self.assertEqual(counts["nonpositive"], 1)
        self.assertEqual(counts["pendants_without_knots"], 1)
        self.assertEqual(counts["pendants_with_zero_knot"], 1)

    def test_two_distinct_groups_one_donor_and_one_order(self):
        groups = [Group("T", 1, 1, (10, 11, 12, 13, 14), False),
                  Group("A", 1, 1, (5, 6, 7, 8, 9), False),
                  Group("A", 2, 6, (5, 5, 5, 5, 5), False),
                  Group("B", 1, 1, (5, 5, 5, 5, 5), False),
                  Group("T", 2, 6, (5, 5, 5, 5, 5), False)]
        observed = scan(groups, self.key)
        self.assertEqual(observed["comparisons"], 1)
        self.assertEqual(observed["ordered_keys"], [self.key])
        self.assertEqual(observed["alignment_histogram"], {0: 119, 1: 1})
        self.assertEqual(observed["at_least_observed"], 1)

    def test_rank_and_total_can_match_after_order_is_lost(self):
        groups = [Group("T", 1, 1, (14, 13, 12, 11, 10), False),
                  Group("A", 1, 1, (5, 5, 5, 5, 5), False),
                  Group("A", 2, 6, (5, 6, 7, 8, 9), False)]
        result = scan(groups, self.key)
        self.assertEqual((result["ordered"], result["sorted"], result["total_hits"]), (0, 1, 1))
        self.assertEqual(result["at_least_observed"], 120)

    def test_permutation_ties_preserve_donor_pairing(self):
        groups = [Group("T", 1, 1, (10,) * 5, False),
                  Group("A", 1, 1, (1, 2, 3, 4, 5), False),
                  Group("A", 2, 6, (9, 8, 7, 6, 5), False)]
        result = scan(groups, self.key)
        self.assertEqual((result["ordered"], result["sorted"]), (1, 0))
        self.assertEqual(result["alignment_histogram"], {1: 120})
