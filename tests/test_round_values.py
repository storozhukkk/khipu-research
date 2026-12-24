"""Structural removal, record loss, local references and paired edition safeguards."""
from contextlib import closing
from fractions import Fraction
from pathlib import Path
import sqlite3
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from round_values import Cord, editions, excess, inventory, paired, peaks, placements, readings, series_contrasts


class RoundValues(unittest.TestCase):
    def test_screen_uses_the_unfiltered_group(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                CREATE TABLE cords(kh,cord_id,level,cluster_id,cluster_ordinal,pos,
                                   cord_classification,termination,raw_sum,zero_knots);
                INSERT INTO cords VALUES
                  ('A',1,1,1,1,1,'','K',0,1),
                  ('A',2,1,1,2,2,'','K',30,0),
                  ('A',3,1,1,3,3,'','K',NULL,0),
                  ('A',4,1,1,4,4,'','K',28,0),
                  ('A',5,1,2,1,5,'','K',35,0),
                  ('A',6,1,2,1,6,'','B',27,0),
                  ('A',7,1,2,3,7,'T','K',50,0),
                  ('A',8,1,3,1,8,'','K',40,0),
                  ('A',9,1,3,2,9,'','K',60,1),
                  ('A',10,2,3,3,10,'','K',120,0);
            """)
            totals, cords, layout, damaged = inventory(db, {"A": "unique"})
        self.assertEqual([c.role for c in cords], ["interior", "edge", "invalid", "top", "short"])
        self.assertEqual((len(layout["A"]), damaged["A"]), (9, 1))
        self.assertEqual(dict(totals["K"]), {"zero_sum": 1, "no_knot": 1, "mixed_in_range": 1, "in_range": 5})

    def test_filter_cords_before_deduplication_and_pair_survivors(self):
        rows = [Cord("a", 1, 1, 30, "edge"), Cord("a", 1, 2, 30, "interior"),
                Cord("a", 1, 3, 28, "edge"), Cord("b", 1, 1, 42, "short"),
                Cord("c", 1, 1, 80, "top")]
        kept = [c for c in rows if not c.flagged]
        report, change = paired(readings(rows), readings(kept))
        self.assertEqual(report["lost"]["readings"], 1)
        self.assertEqual(report["common"]["readings"], 3)
        self.assertEqual(report["after"]["readings"], 2)
        self.assertEqual(change, Fraction(-75, 2))
        self.assertEqual(paired(readings(rows, repeats=True), readings(kept, repeats=True))[1], -25)
        self.assertEqual(report["selection_pp"], 37.5)

    def test_disjoint_rounding_centers_and_local_denominator(self):
        data = {"a": {23, 25, 27, 30, 50, 60}, "b": {100}}
        checks = peaks(data)
        self.assertEqual(checks["5_only_vs_2"]["left_middle_right"], [1, 1, 1])
        self.assertEqual(checks["5_vs_2"]["left_middle_right"], [1, 5, 1])
        self.assertEqual(checks["100_vs_10"]["excess_pp"], 50)
        self.assertEqual(checks["50_vs_10"]["left_middle_right"], [0, 2, 1])
        self.assertEqual(checks["10_vs_2"]["excess_pp"], round(float(
            (excess(data["a"]) + excess(data["b"])) / 2), 8))

    def test_shuffles_respect_band_and_group(self):
        rows = [Cord("a", 1, 1, 30, "edge"), Cord("a", 1, 2, 50, "interior"),
                Cord("a", 1, 3, 101, "edge"), Cord("a", 2, 4, 32, "edge")]
        control = placements(rows, readings(rows), -200)
        self.assertEqual((control["movable_cords"], control["mixed_strata"]), (2, 1))
        self.assertEqual(control["min_pp"], control["max_pp"])
        self.assertEqual(control["at_least_observed"], 199)

    def test_series_match_size_damage_and_band(self):
        sample = {"a": {30, 132}, "b": {28}, "c": {40}, "d": set(range(30, 40))}
        records = {k: [1] * 4 for k in sample}
        names = dict(a="first", b="second", c="second", d="second")
        pair, = series_contrasts(sample, names, records, dict(a=0, b=0, c=1, d=0))
        self.assertEqual((pair["cells"], pair["weight"], pair["difference_pp"]), (1, 1, 150))

    def test_editions_exclude_top_and_ambiguous_or_changed_addresses(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                CREATE TABLE cords(kh,level);
                CREATE TABLE kfg(edition,book,name,attachment,termination,value);
                INSERT INTO kfg VALUES
                  ('2024','a','p1','R','K',30), ('2024','a','p2','V','K',120),
                  ('2024','b','p1','R','K',33), ('2024','b','p1','V','K',120),
                  ('2024','c','p1','R','K',30), ('2024','c','p2','T','K',32);
            """)
            books = {k: k for k in "abc"}
            sample = [Cord(k, 1, i, 31, "short") for k in books for i in (1, 2)]
            report = editions(db, books, {k: [(1, ""), (2, "")] for k in books}, sample, books)
        self.assertEqual(report["records"], {"aligned": 1, "top_or_negative": 1, "bad_positions": 1})
        self.assertEqual(report["positions"], {"unmatched_record": 4, "paired": 1, "changed_band": 1})
        self.assertEqual(report["from_s01_to_s02"]["gain_zero"], 1)
        self.assertEqual(report["by_series"]["a"]["positions"], 1)
