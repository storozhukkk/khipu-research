"""Check E17's two searches against literal enumeration and the worst example."""
from collections import Counter
from contextlib import closing
from itertools import permutations, product
from pathlib import Path
import sqlite3
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from santa_errors import DB, Search, analyze, classify, read_counts, record
from experiments.check_santa_errors import Index, survivors, votes


class SantaErrors(unittest.TestCase):
    def test_both_searches_against_every_three_row_sheet(self):
        # With four pendants, rotations in both directions give all 24 ordered triples.
        counts = (0, 0, 1, 2)
        engine, index = Search(counts), Index(counts)
        for sheet in product(range(4), repeat=3):
            found = engine.find(sheet)
            masks = survivors(index, sheet)
            for budget, (fits, mask) in enumerate(zip(found, masks), 1):
                expected = {m for m in permutations(range(4), 3)
                            if sum(sheet[r] != counts[p] for r, p in enumerate(m)) <= budget}
                self.assertEqual(len(fits), len(expected))
                self.assertEqual({tuple(p - 1 for p in m) for m in fits}, expected)
                self.assertEqual({tuple(m) for i, m in enumerate(index.maps) if mask & 1 << i}, expected)
                consensus = [col[0] if len(set(col)) == 1 else None for col in zip(*expected)]
                self.assertEqual(votes(index, mask), consensus or None)

    def test_empty_lists_have_no_row_votes_and_duplicate_inputs_still_count(self):
        report, rows = analyze((0, 0, 0, 0))
        self.assertEqual(len(rows), 8)
        self.assertIsNone(report["worst"])
        self.assertEqual(report["one"]["empty"], 12)
        self.assertEqual(report["one"]["ambiguous_rows"], 0)
        self.assertEqual(report["two"]["cases"], 12)
        self.assertEqual(report["two"]["ambiguous_rows"], 36)
        self.assertEqual(report["two"]["wrong_rows"], 0)
        with self.assertRaises(ValueError):
            classify([], (1, 2, 3))

    def test_single_map_is_unanimous_but_multiple_maps_can_also_be_wrong(self):
        truth = tuple(range(1, 54))
        shifted = tuple(range(2, 55))
        total = Counter()
        record(total, [shifted], truth)
        self.assertEqual(total["wrong_multiple_maps"], 0)
        record(total, [shifted, shifted[1:] + shifted[:1]], truth)
        self.assertEqual(total["ambiguous_rows"], 53)
        record(total, [shifted, shifted[:-1] + (1,)], truth)
        self.assertEqual(total["wrong_lists"], 2)
        self.assertEqual(total["wrong_rows"], 105)
        self.assertEqual(total["wrong_with_50"], 2)
        self.assertEqual(total["wrong_multiple_maps"], 1)

    @unittest.skipUnless(DB.is_file(), "Build the local index for the Santa Valley example")
    def test_two_survivors_agree_on_seven_wrong_rows(self):
        with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as db:
            counts = read_counts(db)
        truth = tuple(p for p in range(1, 55) if p != 5)
        sheet = [counts[p - 1] for p in truth]
        sheet[9] += 1
        sheet[10] += 1
        one, two = Search(counts).find(sheet)
        self.assertEqual({tuple(p for p in range(1, 55) if p != gap) for gap in (12, 13)}, set(one))
        self.assertEqual(classify(one, truth), ([12], [
            dict(row=r, actual=r + 1, assigned=r) for r in range(5, 12)]))
        self.assertEqual(len(two), 8)
        self.assertIn(truth, two)
        self.assertEqual(classify(two, truth), (list(range(5, 14)), []))
