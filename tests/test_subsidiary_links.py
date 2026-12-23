"""E23. Artificial labels and invented cord groups."""
from contextlib import closing
from pathlib import Path
from random import Random
import sqlite3
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import subsidiary_links as study
import score_subsidiary_links as scoring


def row(i, block, y):
    return study.Row("R" + block, i, block, "Ica", "AS", "AS", 4, False, 2, 1,
                     "W" if i % 2 else "R", "S", "V", y)


class Source(unittest.TestCase):
    def test_positive_level_two_links_must_resolve_locally(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                CREATE TABLE cord(khipu_id,cord_id,cord_level,pendant_from);
                INSERT INTO cord VALUES (1,5,1,NULL),(1,7,2,5),(1,8,2,5),(1,9,3,7),
                    (2,10,2,5),(1,11,-2,5),(3,12,2,NULL),(4,13,2,13);
            """)
            counts, unknown = study.links(db)
            self.assertEqual(counts, {(1, 5): 2})
            self.assertEqual(unknown, {2: 1, 3: 1, 4: 1})

    def test_group_size_before_filters_and_unclear_record_exclusion(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                CREATE TABLE khipu_main(khipu_id,okr_num);
                INSERT INTO khipu_main VALUES (1,'X'),(2,'Y');
                CREATE TABLE cord(khipu_id,cord_id,cord_level,cluster_id,cluster_ordinal,
                                  twist,attachment_type,termination,pendant_from);
                INSERT INTO cord VALUES (1,3,1,7,1,'U','R','K',NULL),(1,4,1,7,2,'S','U','K',NULL),
                    (1,5,1,7,3,'Z','V','B',NULL),(1,6,2,7,1,'S','V','B',5),
                    (2,8,1,7,1,'S','V','K',NULL),(2,9,2,7,1,'S','V','K',5);
                CREATE TABLE ascher_cord_color(khipu_id,cord_id,pcord_flag,full_color);
                INSERT INTO ascher_cord_color VALUES (1,3,0,'Y'),(1,4,0,'Y'),(1,5,0,' W:R '),
                    (2,5,0,'R'),(1,5,1,'B'),(2,8,0,'Y');
            """)
            fixture = ({k: ("Ica", "AS", "AS") for k in "XY"}, {"X": "A", "Y": "B"}, {})
            with patch.object(study, "families", return_value=fixture):
                rows, coverage, _ = study.extract(db)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][6:], (3, True, 3, 3, "W:R", "Z", "V", 1))
        self.assertEqual(coverage["excluded"], {"missing_twist": 1, "missing_attachment": 1,
                                                "unclear_parent": 1})

    def test_color_and_collection_boundaries(self):
        self.assertEqual(study.color_error(2, "R"), "multiple_colors")
        self.assertEqual(study.color_error(1, "PK:W"), "unknown_color")
        self.assertIsNone(study.color_error(1, "PKR"))
        self.assertEqual(study.color_error(1, "-"), "disputed_color")
        self.assertEqual(study.collection("Valle de Ica Hacienda Callango Ocucaje"),
                         study.collection("Ica Museum"))


class Forecast(unittest.TestCase):
    def test_support_and_prevalence_ties(self):
        self.assertEqual(study.vote(9, 9, 9, 20), 0)
        self.assertEqual(study.vote(6, 10, 10, 20), 1)
        self.assertEqual(study.vote(5, 10, 10, 20), 0)
        self.assertEqual(study.vote(4, 10, 10, 20), -1)
        votes = study.decide(False, 1, -1, 1, -1, 1, -1)
        self.assertEqual(votes[-5:], (False, True, False, True, False))

    def test_block_and_cross_site_links_do_not_leak(self):
        rows = [row(i, b, i % 2) for b in "ABC" for i in range(20)]
        rows = [r._replace(site="Pachacamac") if i else r for i, r in enumerate(rows)]
        changed = [r._replace(child=1-r.child) if r.block != "C" else r for r in rows]
        banned = {"Ica": {"A", "B"}, "Pachacamac": {"A", "B", "C"}}
        before = study.forecast(rows, banned)
        self.assertEqual(before[0], study.forecast(changed, banned)[0])
        self.assertTrue(before[0][4] is False)
        self.assertTrue(all(p is None for p in before[-1]))
        self.assertEqual(scoring.refit(rows, list(map(study.features, rows))), study.forecast(rows))
        only_a = [r._replace(child=1-r.child) if r.block == "A" else r for r in rows]
        self.assertEqual(study.forecast(rows)[:20], study.forecast(only_a)[:20])
        self.assertNotEqual(study.forecast(rows)[20:], study.forecast(only_a)[20:])

    def test_shuffle_moves_joint_profiles_only_at_allowed_slots(self):
        rows = [row(1, "A", 1), row(2, "A", 0)._replace(twist="Z", attachment="R"),
                row(3, "A", 0)._replace(slot=2), row(4, "A", 1)._replace(damaged=True),
                row(5, "B", 0)]
        x = list(map(study.features, rows))
        changed = scoring.permute(x, scoring.matched(rows), Random(1))
        self.assertEqual(changed, [x[1], x[0], *x[2:]])
        self.assertEqual(x[0][-3:], ("W", "S", "V"))

    def test_abstentions_and_missing_class(self):
        rows = [row(1, "A", 1), row(2, "A", 0)]
        out = study.forecast(rows)
        stats, gain = scoring.assess(rows, out)
        self.assertEqual(stats["full"]["abstained"], 2)
        self.assertEqual(stats["full"]["balanced"], 0)
        self.assertEqual(gain, 0)
        self.assertIsNone(scoring.assess(rows[:1], out[:1])[1])
