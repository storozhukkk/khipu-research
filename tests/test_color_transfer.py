"""E02 forecast, scoring and leakage checks."""
import hashlib
import sqlite3
import sys
import unittest
from contextlib import closing
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import color_transfer as ct
import score_colors as score


def cord(i, value, group=1, slot=1, end="K"):
    return ct.Cord(i, i, group, slot, end, value, "")


class Forecast(unittest.TestCase):
    def test_alignment_skips_unknowns_and_takes_first_peak(self):
        a = [cord(1, 3), cord(2, None), cord(3, 8)]
        b = [cord(4, 3), cord(5, None), cord(6, 8), cord(7, 8)]
        self.assertEqual(ct.align(a, b), [(a[0], b[0]), (a[2], b[2])])

    def test_split_respects_target_groups(self):
        def pairs(groups):
            return [(None, cord(i, 1, g)) for i, g in enumerate(groups)]

        self.assertEqual(ct.split(pairs([1, 1, 2, 2, 3, 3])), 2)
        self.assertEqual(ct.split(pairs([1, 1, 1])), 0)
        with self.assertRaisesRegex(ValueError, "straddles"):
            ct.split(pairs([1, 2, 1]))

    def test_cycle_advances_through_exclusions_and_position_backs_off(self):
        pairs = [(cord(i, 1), cord(i+10, 1, slot=k))
                 for i, k in enumerate([1, 2, 1, 2, 1, 2, 3, 1])]
        s = ct.Sample("test", "family", pairs, 4,
                      ["X", "Y", "X", "Y", None, "Z", "Z", "Y"], list("ABAB"), [])
        self.assertEqual(ct.predict(s, s.source), [
            ("", "", "", "", "", "abstain"),
            ("A", "B", "B", "Z", "B", "fallback"),
            ("A", "A", "A", "Z", "A", "fallback"),
            ("A", "A", "B", "Y", "B", "mapped"),
        ])
        s.train = [None] * 4
        self.assertEqual(score.totals(ct.predict(s, s.source), {1: "B"}),
                         dict.fromkeys(ct.METHODS, 0))

    def test_shuffle_preserves_phase_group_and_termination(self):
        pairs = [(cord(i, 1, group=g, end=e), None)
                 for i, (g, e) in enumerate([(1, "K"), (1, "K"), (1, "R"), (2, "K"),
                                             (1, "K"), (1, "K"), (1, "K")])]
        s = ct.Sample("test", "family", pairs, 4, list("ABCCABB"), [], [])
        self.assertEqual(score.cells(s), [[0, 1], [4, 5, 6]])

    def test_baseline_reselected_after_dropping_large_family(self):
        def hits(f, p, d):
            return dict(frequency=f, position=p, cyclic=0, identity=0, dictionary=d)

        blocks = score.aggregate([("a", 9, hits(8, 0, 3)), ("a", 1, hits(1, 0, 1)),
                                  ("b", 2, hits(0, 2, 1)), ("c", 0, hits(0, 0, 0))])
        self.assertEqual(score.compare(list(blocks.values()))[:2], (Fraction(-1, 20), "position"))
        self.assertEqual(score.compare([blocks["a"]])[:2], (Fraction(-1, 2), "frequency"))


@unittest.skipUnless(ct.DB.exists(), "Run scripts/build.py for E02 integration checks")
class Snapshot(unittest.TestCase):
    def test_seal_survives_removal_of_all_hidden_group_colors(self):
        expected = ct.DIGEST.read_text().strip()
        with closing(sqlite3.connect(ct.DB.as_uri() + "?mode=ro", uri=True)) as db:
            samples, _ = ct.prepare(db)
            self.assertEqual(hashlib.sha256(ct.forecast(samples)).hexdigest(), expected)
            # Shadow the input with a filtered view for this connection only.
            db.execute("CREATE TEMP TABLE hidden(kh, cluster_id, PRIMARY KEY(kh,cluster_id))")
            groups = {(s.name.split("-")[1], b.group)
                      for s in samples for _, b in s.pairs[s.cut:]}
            db.executemany("INSERT INTO hidden VALUES (?,?)", sorted(groups))
            db.execute("""CREATE TEMP VIEW colors AS
                       SELECT t.* FROM main.colors t WHERE NOT EXISTS (
                           SELECT 1 FROM main.cords c JOIN hidden h USING(kh,cluster_id)
                           WHERE c.cord_id=t.cord_id AND c.khipu_id=t.khipu_id AND c.level=1
                       )""")
            self.assertGreater(db.execute("SELECT count(*) FROM main.colors").fetchone(),
                               db.execute("SELECT count(*) FROM colors").fetchone())
            masked, _ = ct.prepare(db)
            self.assertEqual(hashlib.sha256(ct.forecast(masked)).hexdigest(), expected)
