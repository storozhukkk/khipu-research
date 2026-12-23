"""Compare both E16 calculations to literal assignments on small cycles."""
from itertools import product
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "experiments"))
from puruchuco_budgets import cycle, read_prediction
from check_puruchuco_budgets import recount, witness


def brute_force(columns, step):
    bounds = [term for parts, pair in columns for term in parts + pair]
    size = sum(a < b for a, b in bounds)
    leads = [2*len(columns)] * (size+1)
    for values in product(*(range(a, b+1) for a, b in bounds)):
        count = sum(value != a for value, (a, b) in zip(values, bounds))
        cursor = iter(values)
        sums, pairs = [], []
        for parts, pair in columns:
            sums.append(sum(next(cursor) for _ in parts))
            pairs.append(tuple(next(cursor) for _ in pair))
        margin = sum(pair.count(sums[i]) - pair.count(sums[(i-step) % len(columns)])
                     for i, pair in enumerate(pairs))
        for k in range(count, size+1):
            leads[k] = min(leads[k], margin)
    return leads


class Budgets(unittest.TestCase):
    def compare(self, columns, step=1):
        expected = brute_force(columns, step)
        self.assertEqual(recount(columns, step), expected)
        paths = cycle([columns[(i*step) % len(columns)] for i in range(len(columns))])
        observed = [min(lead for used, (lead, _) in paths.items() if used <= budget)
                    for budget in range(len(expected))]
        self.assertEqual(observed, expected)

    def test_two_columns_exhaustive(self):
        for x, a, b, y, c, d in product(((0, 0), (1, 1), (0, 1), (1, 2)), repeat=6):
            self.compare((((x,), (a, b)), ((y,), (c, d))))

    def test_several_addends_and_reversed_cycle(self):
        columns = ((((1, 1), (0, 2), (0, 2)), ((1, 3), (1, 1))),
                   (((1, 2), (2, 2)), ((3, 4), (5, 5))),
                   (((0, 3),), ((0, 1), (1, 3))))
        self.compare(columns)
        self.compare(columns, 2)

    def test_charge_per_changed_cord(self):
        # Both addends must rise to reach six and win two shifted matches.
        columns = ((((0, 3), (0, 3)), ((0, 0), (0, 0))),
                   (((6, 6),), ((6, 6), (6, 6))))
        self.assertEqual(brute_force(columns, 1), [4, 2, 0])
        self.compare(columns)

    def test_reject_bad_threshold_witness(self):
        bounds = {f"UR068 p{i}": (1, 1) for i in range(14, 74)}
        bounds.update({f"{obj} p{i}": (3, 3) for obj in ("UR066", "UR067") for i in range(13, 33)})
        key = "UR066 p13"
        bounds[key] = (0, 13)
        flags = {key: {"recorded": None}}
        event = dict(changed_to={key: 3}, fills=1, increases=0, shift=4, published=40,
                     shifted=40, margin=0)
        scores = [0] * 4
        witness(bounds, flags, scores, event, 1)
        for bad in (dict(fills=0), dict(shifted=39), dict(changed_to={key: 0}),
                    dict(changed_to={key: 14}), dict(changed_to={})):
            with self.assertRaises(ValueError):
                witness(bounds, flags, scores, event | bad, 1)

    def test_frozen_prediction(self):
        self.assertEqual(read_prediction(), dict(fixed_p13=6, cap=13, maximum_changed=14, minimum_lead=0))
