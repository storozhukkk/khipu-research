"""Offline controls for the E08 address search."""
from contextlib import closing
from pathlib import Path
import sqlite3
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from santa_alignment import assignments, evaluate, read_counts, within
from experiments.check_santa_alignment import Index


class SantaAlignment(unittest.TestCase):
    def test_every_start_and_direction_after_an_omission(self):
        maps = list(assignments(5))
        self.assertEqual(len(maps), 40)
        self.assertEqual(len(set(maps)), 40)
        self.assertIn((4, 5, 1, 3), maps)
        self.assertIn((1, 5, 4, 3), maps)

    def test_one_disagreement_counts_a_row_even_for_a_large_difference(self):
        self.assertTrue(within([0, 2], [8, 2], 1))
        self.assertFalse(within([0, 2], [1, 1], 1))

    def test_equal_counts_do_not_identify_their_pendants(self):
        candidates = [(m, (0, 0, 0)) for m in assignments(4)]
        result = evaluate([0, 0, 0], candidates, 0, (1, 2, 3))
        self.assertEqual(result, dict(maps=24, fixed=0, uncertain=[1, 2, 3], gaps=[1, 2, 3, 4]))
        with self.assertRaisesRegex(ValueError, "generating"):
            evaluate([1, 0, 0], candidates, 0, (1, 2, 3))

    def test_edit_can_rescue_a_map_with_two_original_disagreements(self):
        counts = [0, 1, 2, 3, 4]
        candidates = [(m, [counts[p - 1] for p in m]) for m in assignments(5)]
        clean = [0, 1, 2, 3]
        altered = [0, 1, 3, 3]
        truth = (1, 2, 3, 4)
        index = Index(counts)
        for sheet in (clean, altered):
            full = evaluate(sheet, candidates, 1, truth)
            near = [(m, c) for m, c in candidates if within(clean, c, 2)]
            self.assertEqual(evaluate(sheet, near, 1, truth), full)
            self.assertEqual(index.search(sheet, [0, 1, 2, 3], True), full)
        self.assertFalse(within(clean, [0, 1, 3, 4], 1))
        self.assertTrue(within(altered, [0, 1, 3, 4], 1))

    def test_missing_link_is_not_zero_children(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE TABLE cords(kh, investigator_cord_num, cord_id, level, pendant_from)")
            db.executemany("INSERT INTO cords VALUES ('KH0324', ?, ?, 1, NULL)",
                           [(i, 55 - i) for i in range(1, 55)])
            db.executemany("INSERT INTO cords VALUES ('KH0324', 1, ?, 2, ?)",
                           [(100 + i, i) for i in range(1, 49)])
            db.execute("INSERT INTO cords VALUES ('OTHER', 1, 200, 2, 54)")
            self.assertEqual(read_counts(db), (0,) * 6 + (1,) * 48)
            db.execute("UPDATE cords SET pendant_from=NULL WHERE cord_id=101")
            with self.assertRaisesRegex(ValueError, "parent"):
                read_counts(db)
