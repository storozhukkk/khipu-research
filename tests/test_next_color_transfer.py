"""E19. Hold out related records across lengths and sites before estimating votes."""
from fractions import Fraction
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import next_color_transfer as study
import score_next_color_transfer as scoring


class Folds(unittest.TestCase):
    def setUp(self):
        self.records = {1: ("Ica", "KH0113"), 2: ("Ica", "KH0117"), 3: ("Ica", "KH0407"),
                        4: ("Ica", "KH0478"), 5: ("Pachacamac", "KH0479"),
                        6: ("Pachacamac", "KH0088")}
        self.sample = {(1, 3): {1: "AAA", 2: "AAA"}, (2, 3): {1: "AAA", 2: "AAA"},
                       (3, 3): {1: "AXY"}, (4, 4): {1: "ABBB"}, (5, 3): {1: "ABB", 2: "ABB"},
                       (6, 3): {1: "ACD"}}

    def votes(self, design="family", case="full"):
        active = study.assignment(self.records, self.sample, case)
        return {(k, g, slot): tuple(v) for k, g, slot, *v in study.forecast(self.sample, active, design)}

    def test_same_site_excludes_entire_family_and_requires_length(self):
        votes = self.votes()
        self.assertEqual(votes[1, 1, 2], ("X", "X", "A", "X", "X", False, False))
        self.assertEqual(votes[1, 1, 3], ("X", "Y", "A", "X", "Y", False, True))
        self.assertEqual(votes[4, 1, 2], (None, None, "A", None, None, False, False))
        # Neither the held-out answer nor other groups and relatives can change this forecast.
        self.sample[1, 3] = {1: "AXZ", 2: "QQQ"}
        self.sample[2, 3] = {1: "AAA", 2: "ABB"}
        self.assertEqual(self.votes()[1, 1, 2], votes[1, 1, 2])
        self.assertNotEqual(self.votes()[1, 1, 3], votes[1, 1, 3])

    def test_site_excludes_other_sites_linked_through_any_length(self):
        # A width-four VA record at Ica bars all Pachacamac VA width-three donors.
        self.assertEqual(self.votes("site")[1, 1, 2], ("C", "C", "A", "C", "C", False, False))
        self.assertEqual(self.votes("site")[4, 1, 2], (None, None, "A", None, None, False, False))

    def test_refits_remove_training_and_test_and_joining_can_remove_all_support(self):
        records = {1: ("L", "KH0237"), 2: ("L", "KH0258"), 3: ("L", "KH0242")}
        sample = {(1, 3): {1: "AAA", 2: "AAA"}, (2, 3): {1: "AAA"}, (3, 3): {1: "ABB"}}
        self.records, self.sample = records, sample
        self.assertEqual(self.votes()[2, 1, 2][4], "A")
        reduced = self.votes(case="without_kh0237")
        self.assertNotIn((1, 1, 2), reduced)
        self.assertEqual(reduced[2, 1, 2][4], "B")
        self.assertEqual(set(self.votes(case="without_L")), {(2, 1, 2), (2, 1, 3)})
        self.assertTrue(all(v[4] is None for v in self.votes(case="joined_L").values()))


class Scoring(unittest.TestCase):
    def test_abstentions_are_misses_and_do_not_trigger_fallbacks(self):
        records = {1: ("X", "A"), 2: ("X", "B"), 3: ("Y", "C")}
        answers = {(1, 1): "AAA", (2, 1): "AAAA", (3, 1): "ABB"}
        rows = [(1, 1, 2, None, None, "A", None, None, False, False),
                (1, 1, 3, None, None, "A", None, None, False, False),
                (2, 1, 2, "A", "A", "A", "A", "A", False, True),
                (2, 1, 3, "A", "A", "A", "A", "A", False, True),
                (2, 1, 4, "A", "A", "A", "A", "A", False, True),
                (3, 1, 2, "A", "B", "A", "A", "A", True, False),
                (3, 1, 3, "A", "B", "B", "A", "A", True, False)]
        result = scoring.evaluate(records, answers, {"full": rows})
        self.assertEqual(result["counts"]["supported"], 5)
        self.assertEqual(result["balanced"]["supported"], Fraction(3, 4))
        self.assertEqual(result["balanced"]["combined_fallback"], Fraction(1, 4))
        self.assertEqual(result["balanced"]["combined"], Fraction(1, 4))
        self.assertEqual(result["balanced"]["gain_pp"], -50)
        self.assertEqual(result["supported_only"]["records"], 2)
        self.assertEqual(result["supported_only"]["balanced"]["combined"], Fraction(1, 2))

    def test_diagnostic_counts_targets_not_predecessor_only_codes(self):
        records = {1: ("X", "A"), 2: ("X", "B")}
        sample = {(1, 3): {1: "AAB"}, (2, 3): {1: "ABC"}}
        ceiling = scoring.label_ceiling(records, sample, "family")
        self.assertEqual(ceiling, dict(positions=2, balanced=Fraction(1, 2)))
