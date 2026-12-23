"""E09. Tiny completion spaces with explicit assignments to each free cord."""
from contextlib import closing
from itertools import product
from pathlib import Path
import sqlite3
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from puruchuco_bounds import bounds, read, reading
from experiments.check_puruchuco_bounds import completions


class PuruchucoBounds(unittest.TestCase):
    def test_shared_source_cannot_take_two_values(self):
        row = bounds([None, 0, 1], [1, 4])
        self.assertEqual((row["ur067_max"], row["ur066_max"]), (1, 1))
        self.assertEqual((row["joint_min"], row["joint_max"]), (0, 1))
        self.assertEqual(bounds([None, 3, 2], [4, 4])["joint_max"], 0)
        self.assertEqual(bounds([None, 3, 2], [6, 6])["joint_max"], 2)

    def test_compare_every_small_assignment_with_both_algorithms(self):
        for source in product([0, 1, None], repeat=3):
            for targets in product([0, 2, 4, None], repeat=2):
                # Any fixed target is <=4 and the fixed subtotal <=3.
                # Values up to 5 suffice for both a tie and a deliberate miss.
                choices = [range(6) if v is None else [v] for v in source + targets]
                scores = []
                for a, b, c, x, y in product(*choices):
                    total = a + b + c
                    scores.append((total == x, total == y, (total == x) + (total == y)))
                row = bounds(source, targets)
                for name, values in zip(("ur067", "ur066", "joint"), zip(*scores), strict=True):
                    self.assertEqual(row[name + "_min"], min(values))
                    self.assertEqual(row[name + "_max"], max(values))
                self.assertEqual(row, completions(source, targets))

    def test_whole_cord_uncertainty_is_not_a_zero_digit(self):
        self.assertEqual(reading("unknown", "R", 100, 0), 100)
        self.assertIsNone(reading("unknown", "K", None, 0))
        self.assertIsNone(reading("unknown", "K", 100, 1))
        self.assertIsNone(reading("unknown", "C", 100, 0))
        self.assertIsNone(reading("knotted_end", "R", 100, 0))
        self.assertEqual(reading("empty_zero", "K", None, 0), 0)
        self.assertIsNone(reading("empty_zero", "B", None, 0))
        self.assertEqual(reading("recorded", "B", 2, 0), 2)

    def test_reject_ambiguous_positions_and_exclude_subsidiaries(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE TABLE cords(kh, pos, level, termination, n_knots, raw_sum, zero_knots)")
            for kh in ("KH0303", "KH0304", "KH0305"):
                db.executemany("INSERT INTO cords VALUES (?, ?, 1, 'K', 1, 1, 0)",
                               [(kh, p) for p in range(1, 74)])
            db.execute("INSERT INTO cords VALUES ('KH0305', 14, 2, 'K', 1, 9, 0)")
            self.assertEqual(len(read(db)), 100)
            db.execute("UPDATE cords SET pos=15 WHERE kh='KH0305' AND pos=14 AND level=1")
            with self.assertRaisesRegex(ValueError, "positions"):
                read(db)
