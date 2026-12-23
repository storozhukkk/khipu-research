"""E18. The held-out group contributes a single known predecessor per call."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import previous_color as study


class Forecast(unittest.TestCase):
    def test_votes_ties_and_two_distinct_fallbacks(self):
        model = study.fit(["AXY", "BXA", "AYY"])
        # Training targets XY, XA, YY. A and Y tie after X at slot 3.
        self.assertEqual(study.predict(model, 3, "X"), ("Y", "Y", "X", "A", "A", False, False))
        # X occurred before slot 3 only, so the joint rule uses slot 2.
        self.assertEqual(study.predict(model, 2, "X"), ("Y", "X", "X", "A", "X", False, True))
        self.assertEqual(study.predict(model, 2, "Q"), ("Y", "X", "Q", "Y", "X", True, True))

    def test_targets_and_other_blocks_are_invisible(self):
        def held(codes):
            rows = study.forecast({(1, 4): {1: codes, 2: "BCDD"},
                                   (1, 3): {3: "AAA", 4: "AAA"},
                                   (2, 4): {1: "AAAA", 2: "AAAA"}})
            return {slot: tuple(votes) for rec, g, slot, *votes in rows if (rec, g) == (1, 1)}

        # Only the slot-3 forecast sees the changed second code.
        original, changed = held("AAAA"), held("ACAZ")
        self.assertEqual(original[2], ("D", "C", "A", "D", "C", True, True))
        self.assertEqual(original[2], changed[2])
        self.assertEqual(original[4], changed[4])
        self.assertEqual(changed[3], ("D", "D", "C", "D", "D", False, False))
        self.assertEqual(original[3][-2:], (True, True))

    def test_first_slot_is_never_a_target_and_compounds_are_ordered(self):
        model = study.fit([("A", "W:MB", "MB:W"), ("A", "W", "W")])
        self.assertEqual(study.predict(model, 3, "W:MB"),
                         ("W", "MB:W", "W:MB", "MB:W", "MB:W", False, False))
