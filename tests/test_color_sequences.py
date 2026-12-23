"""Exercise E21's held-out dictionaries and conditional controls."""
from collections import Counter
from contextlib import closing
from fractions import Fraction
from pathlib import Path
from random import Random
import sqlite3
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import color_sequences as study
import score_color_sequences as scoring


def batch(kh, family, *rows, site="Ica"):
    return study.Matrix(kh, family, site, tuple(map(tuple, rows)))


def transitions(rows):
    return [Counter((r[i], r[i + 1]) for r in rows) for i in range(len(rows[0]) - 1)]


class Sequences(unittest.TestCase):
    def test_overlaps_and_boundaries(self):
        rows = [batch("a", "F", "ABBA", "ZXYW"), batch("b", "F", "ABBA")]
        self.assertEqual(study.vocabulary(rows)["F"] & {tuple("BBA"), tuple("AZ"), tuple("ABBAZ")},
                         {tuple("BBA")})
        self.assertEqual(scoring.profile(rows)[3],
                         dict(families=1, windows=6, hits=0, distinct=4, rate=0))
        self.assertIsNone(scoring.profile(rows)[5]["rate"])
        self.assertEqual(list(study.windows(("W:R", "R:W"), 2)), [("W:R", "R:W")])

    def test_only_distinct_donors_and_test_family_stays_hidden(self):
        rows = [batch("x", "A", "ABC"), batch("y", "B", "ABC", "ABC"),
                batch("z", "B", "ABC")]
        self.assertEqual(study.forecasts(rows)["family"]["A"], [])
        rows.append(batch("q", "C", "ABC"))
        predictions = study.forecasts(rows)["family"]["A"]
        self.assertIn(tuple("ABC"), predictions)
        rows[0] = batch("x", "A", "XYZ")
        self.assertEqual(study.forecasts(rows)["family"]["A"], predictions)
        self.assertEqual(scoring.profile(rows)[3]["hits"], 0)

    def test_site_excludes_cross_site_relatives(self):
        rows = [batch("a", "VA", "XYZ"), batch("b", "VA", "ABC", site="Pachacamac"),
                batch("c", "P", "ABC", site="Pachacamac")]
        self.assertEqual(study.forecasts(rows)["site"]["Ica"], [])
        rows.append(batch("d", "D", "ABC", site="Incahuasi"))
        self.assertIn(tuple("ABC"), study.forecasts(rows)["site"]["Ica"])

    def test_equal_family_weights_and_separate_recoding(self):
        rows = [batch("a", "A", "AAA", "AAB", "XXY"), batch("b", "B", "AAA", "CCR"),
                batch("c", "C", "AAA", "AAA", "RRQ")]
        result = scoring.profile(rows)[3]
        self.assertEqual(result["hits"], 3)
        self.assertEqual(result["distinct"], 7)
        self.assertEqual(result["rate"], (Fraction(1, 3) + Fraction(1, 2) + Fraction(1, 2)) / 3)
        self.assertEqual(scoring.profile(rows, mode="mixed")[3]["hits"], 0)
        self.assertEqual(scoring.profile(rows, mode="shape")[3]["rate"], 1)
        self.assertNotEqual(scoring.shape("ABA"), scoring.shape("ABC"))

    def test_pool_constraints_and_nontrivial_recombination(self):
        rows = batch("a", "X", "AWB", "CWD").rows
        changed = scoring.shuffle(rows, "pair", Random(1))
        self.assertEqual(changed, (tuple("AWD"), tuple("CWB")))
        self.assertEqual(transitions(changed), transitions(rows))
        slots = scoring.shuffle(rows, "slot", Random(4))
        self.assertEqual(list(map(Counter, zip(*slots))), list(map(Counter, zip(*rows))))
        groups = scoring.shuffle(rows, "palette", Random(8))
        self.assertEqual(list(map(Counter, groups)), list(map(Counter, rows)))

    @unittest.skipUnless((study.RAW / "khipu.db").exists(), "S01 unavailable")
    def test_all_conditional_pair_histograms(self):
        with closing(sqlite3.connect((study.RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as db:
            matrices, _ = study.sample(db)
        rng = Random(2103)
        moved = 0
        for m in matrices:
            draw = scoring.shuffle(m.rows, "pair", rng)
            self.assertEqual(transitions(m.rows), transitions(draw), (m.kh, len(m.rows[0])))
            moved += int(draw != m.rows)
        self.assertGreater(moved, 0)

    def test_ties_multiplicity_and_all_controls_required(self):
        result = scoring.calibration([0] * 498 + [Fraction(1, 4)], Fraction(1, 4))
        self.assertEqual(result["adjusted"], Fraction(24, 500))
        result["changed_draws"] = 499
        controls = {name: {"lengths": {3: result.copy()}} for name in scoring.SEEDS}
        self.assertEqual(scoring.decision(controls, 3), "positive")
        controls["pair"]["lengths"][3]["gain_pp"] = 4
        self.assertEqual(scoring.decision(controls, 3), "negative")
        controls["slot"]["lengths"][3]["changed_draws"] = 0
        self.assertEqual(scoring.decision(controls, 3), "inconclusive")
