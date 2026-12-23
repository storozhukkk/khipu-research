"""E11. Check the challenge, three-slot limit and independent source recount."""
from contextlib import closing
from itertools import product
from pathlib import Path
import sqlite3
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from reading_repair import METHODS, balances, candidates, challenges, forecast, predict, read
from score_repair import summarize
from experiments.check_reading_repair import solve, neighbors


class ReadingRepair(unittest.TestCase):
    def test_gaps_and_doubtful_readings_block_adjacency(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE TABLE cords(kh,pos,level,termination,n_knots,zero_knots,raw_sum)")
            db.executemany("INSERT INTO cords VALUES ('KH0001',?,?,?,?,?,?)", [
                (1, 1, "K", 1, 0, 3), (2, 2, "K", 1, 0, 3), (3, 1, "U", 1, 0, 2),
                (4, 1, "R", 1, 0, 1), (5, 1, "K", 0, 0, None), (6, 1, "K", 2, 1, 1),
                (7, 1, "C", 1, 0, 3), (8, 1, "B", 0, 0, None),
            ])
            seq, counts = read(db, 1)
            self.assertEqual(seq, (3, None, 2, 1, None, None, None, None))
            self.assertEqual(counts, dict(eligible=3, gap=1, eligible_U=1, eligible_R=1,
                                          no_knots=1, zero_knot=1, broken_cut=2))
            self.assertFalse(balances(seq))
            db.execute("INSERT INTO cords VALUES ('KH0001',1,1,'K',1,0,3)")
            with self.assertRaises(ValueError):
                read(db, 1)

    def test_ambiguity_and_positive_values_only(self):
        a = list(challenges({9: (1, None, 2)}))
        self.assertEqual(a, [{9: v} for v in [(1, None, 2), (2, None, 2),
                                              (1, None, 1), (1, None, 3)]])
        # The very same display can be a sham or a change to either position.
        other = list(challenges({9: (2, None, 1)}))
        self.assertEqual(a[1], other[-1])
        self.assertEqual(a[1], next(challenges({9: (2, None, 2)})))
        partners = {9: (1, None, 3)}
        self.assertEqual(list(predict(a[1], partners)), list(predict(other[-1], partners)))

    def test_net_change_by_literal_recount(self):
        def count(seq):
            return sum(x[0] == sum(x[1:]) for s in (seq, seq[::-1]) for i in range(len(s))
                       for j in range(i+3, min(len(s), i+13)+1) if all(x := s[i:j]))

        for seq in product([None, 1, 2, 3], repeat=4):
            changes = balances(seq)
            for i, v in enumerate(seq):
                if v:
                    for d in (-1, 1):
                        if v+d > 0:
                            edited = seq[:i] + (v+d,) + seq[i+1:]
                            self.assertEqual(changes[i, d], count(edited) - count(seq))
        self.assertEqual(balances((13,) + (1,)*13)[0, -1], 1)
        self.assertEqual(balances((14,) + (1,)*13)[0, -1], 0)

    def test_directed_partner_and_control(self):
        rows = {(p, y): scores for p, _, y, scores in candidates((2, 3, 8), (2, 4, 8))}
        self.assertEqual(rows[2, 4]["paired"], (1, 2, 1))
        self.assertEqual(rows[2, 4]["reversed"], (0, 0, 1))
        self.assertEqual(rows[2, 4]["local"], (0, 0, 1))
        self.assertTrue(all(row[2] == "" for row in predict({1: (1,)}, {1: (2,)})))

    def test_rank_once_per_address_across_targets(self):
        display = {k: (2, 2, 3, 4, 4) for k in (3, 2, 4, 1)}
        partners = {k: (4, 2, 2, 4) for k in display}
        chosen = [row[2:6] for row in predict(display, partners) if row[0] == "frequency"]
        self.assertEqual(chosen, [(1, 3, 3, 2), (2, 3, 3, 2), (3, 3, 3, 2)])

    def test_independent_ranker_on_small_sequences(self):
        for seq in product([None, 1, 2, 3], repeat=4):
            partner = (1, 1, 2, None, 2, 3)
            expected = solve({7: [v or 0 for v in seq]}, {7: neighbors([v or 0 for v in partner])})
            actual = {method: [] for method in METHODS}
            for m, slot, *choice in predict({7: seq}, {7: partner}):
                if choice[0]:
                    actual[m].append(tuple(choice))
                    self.assertEqual(slot, len(actual[m]))
            self.assertEqual(actual, expected)

    def test_score_keeps_empty_slots_and_shams_separate(self):
        blocks = {k: ({8: (1,)}, {8: (2,)}) for k in ("Huacho", "Pachacamac", "Third")}
        report = summarize(blocks, forecast(blocks))
        self.assertEqual(report["pooled"]["trials"], 3)
        self.assertEqual(report["shams"], 3)
        self.assertEqual(report["pooled"]["methods"]["paired"],
                         dict(exact=0, located=0, issued=0, abstentions=9, sham_alerts=0))
        self.assertFalse(report["passed"])
