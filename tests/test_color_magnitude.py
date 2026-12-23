"""Exercise E20 on small invented palettes, labels and related records."""
from contextlib import closing
from fractions import Fraction
from pathlib import Path
from random import Random
import sqlite3
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import color_magnitude as study
import score_color_magnitude as scoring


def item(kh, block, total, code="W"):
    return study.Pendant(kh, 1, 1, block, "AS", "AS", "Ica", 1, code, total)


class Source(unittest.TestCase):
    def test_archive_and_transitive_bridges(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("""CREATE TABLE khipu_main(okr_num,provenance,archive_num,museum_name,
                          museum_num,investigator_num,orig_inv_num)""")
            for n in (110, 132, 242, 245, 456, 478, 479, 480, 481, 482, 491, 492, 502, 503, 504, 514):
                site = ("Incahuasi" if n >= 491 else "Ica" if n == 478 else
                        "Leymebamba" if n in (242, 245) else "Pachacamac")
                db.execute("INSERT INTO khipu_main VALUES(?,?,?,?,?,?,?)",
                           (f"KH{n:04}", site, 300 if n < 200 else 0, "Berlin", str(n), f"UR{n}", ""))
            families = study.families(db)
            self.assertEqual(families["KH0478"][-1], "KH0110")
            self.assertEqual(families["KH0514"][-1], "KH0491")
            db.execute("UPDATE khipu_main SET museum_num='110A' WHERE okr_num='KH0514'")
            with self.assertRaisesRegex(ValueError, "cross folds"):
                study.families(db)

    def test_readability_cannot_shrink_or_renumber_the_group(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                CREATE TABLE khipu_main(okr_num,khipu_id);
                INSERT INTO khipu_main VALUES('X',1);
                CREATE TABLE cord(khipu_id,cord_id,cluster_id,cluster_ordinal,termination,cord_level);
                INSERT INTO cord VALUES(1,10,1,1,'B',1),(1,20,1,2,'K',1),(1,30,1,3,'K',1),
                    (1,40,2,1,'K',1),(1,50,2,1,'K',1),(1,60,1,2,'K',2);
                CREATE TABLE ascher_cord_color(khipu_id,cord_id,full_color,pcord_flag);
                INSERT INTO ascher_cord_color VALUES(1,10,'-',0),(1,20,'W',0),(1,20,'W',0),
                    (1,30,' W:R ',0),(2,30,'Y',0),(1,30,'Z',1),(1,40,'W',0),(1,50,'W',0);
                CREATE TABLE knot(cord_id,knot_value_type);
                INSERT INTO knot VALUES(20,0),(30,10),(30,3),(40,4),(50,8);
            """)
            with patch.object(study, "families", return_value={"X": ("Ica", "AS", "AS", "B")}):
                rows, coverage = study.load(db)
        self.assertEqual(rows, [study.Pendant("X", 1, 3, "B", "AS", "AS", "Ica", 3, "W:R", 13)])
        self.assertEqual(coverage["excluded"], dict(disputed_color=1, multiple_colors=1, irregular_slots=2))
        self.assertEqual(coverage["marginal"]["zero_sum"], 1)
        self.assertEqual(coverage["marginal"]["broken"], 1)
        self.assertEqual(coverage["marginal"]["no_knot"], 1)

    def test_reading_states_and_tokens(self):
        self.assertEqual(list(study.exclusions(1, "R:PK", "C", 10, 0, 1)),
                         ["unknown_color", "cut", "mixed_zero"])
        self.assertEqual(list(study.exclusions(1, "?", None, None, 1, 0)),
                         ["unknown_color", "missing_end", "unknown_or_negative"])
        self.assertEqual(list(study.exclusions(1, "PKX", "K", 1, 0, 0)), [])


class Forecast(unittest.TestCase):
    def test_entire_held_family_is_invisible_even_in_ties(self):
        rows = [item("X", "A", 100), item("Y", "A", 100), item("Z", "B", 10), item("T", "C", 9, "R")]
        predictions = study.forecast(rows, [r.code for r in rows])
        self.assertEqual(predictions[0][4:], (0, 0, 1, False, False, False))
        changed = [r._replace(total=1) if r.block == "A" else r for r in rows]
        self.assertEqual(study.forecast(changed, [r.code for r in rows])[:2], predictions[:2])
        self.assertEqual(predictions[-1][4:], (2, 2, 2, False, False, True))

    def test_exact_order_and_fallback_chain(self):
        model = study.fit([(("Ica", 4, 1, "R:W"), 2), (("Ica", 4, 1, "W:R"), 0),
                           (("Ica", 4, 2, "Y"), 2)] + [(("Pachacamac", 2, 1, "G"), 1)] * 3)
        self.assertEqual(study.predict(model, ("Ica", 4, 1, "R:W")), (1, 0, 2, False, False, False))
        self.assertEqual(study.predict(model, ("Ica", 4, 1, "W:R"))[2], 0)
        self.assertEqual(study.predict(model, ("Ica", 4, 3, "G")), (1, 2, 2, False, True, True))
        self.assertEqual(study.predict(model, ("Leymebamba", 4, 3, "G")), (1, 1, 1, True, True, True))

    def test_recall_pools_classes_and_counts_abstentions_as_misses(self):
        rows = [item(str(i), str(i), t) for i, t in enumerate((1, 9, 99, 100))]
        guesses = [(0, 0, 0), (0, 0, None), (0, 1, 1), (0, 1, 2)]
        preds = [r[:4] + votes for r, votes in zip(rows, guesses)]
        report, gain = scoring.evaluate(rows, preds)
        self.assertEqual(gain, Fraction(100, 6))
        self.assertEqual(report["abstentions"]["color"], 1)
        self.assertEqual(report["support"], [2, 1, 1])
        self.assertIsNone(scoring.evaluate(rows[:3], preds[:3])[1])
        with self.assertRaisesRegex(ValueError, "key"):
            scoring.evaluate(rows, reversed(preds))

    def test_palette_changes_training_too(self):
        rows = [item("X", "A", 1), item("Y", "B", 100), item("Y", "B", 2, "R")._replace(slot=2)]
        codes = [r.code for r in rows]
        draw = scoring.shuffled(codes, [[0], [1, 2]], Random(1))
        self.assertEqual(draw, ["W", "R", "W"])
        self.assertEqual(codes, ["W", "W", "R"])
        self.assertFalse(study.forecast(rows, codes)[0][-1])
        self.assertTrue(study.forecast(rows, draw)[0][-1])
