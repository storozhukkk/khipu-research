"""Check both E14 algorithms against direct assignments and malformed witnesses."""
from itertools import product
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "experiments"))
from puruchuco_additions import minimum, paired
from check_puruchuco_additions import enumerate_hits, example


def literal(cols, step):
    n = len(cols)
    bounds = [term for parts, pair in cols for term in parts + pair]
    result = 2*n
    for values in product(*(range(a, b+1) for a, b in bounds)):
        cursor = iter(values)
        sums, targets = [], []
        for parts, pair in cols:
            sums.append(sum(next(cursor) for _ in parts))
            targets.append([next(cursor) for _ in pair])
        score = sum(t.count(sums[i]) - t.count(sums[(i-step) % n]) for i, t in enumerate(targets))
        result = min(result, score)
    return result


class Additions(unittest.TestCase):
    def compare(self, cols, step=1):
        order = [(i*step) % len(cols) for i in range(len(cols))]
        sums = tuple(tuple(map(sum, zip(*cols[i][0]))) for i in order)
        pairs = tuple(cols[i][1] for i in order)
        expected = literal(cols, step)
        self.assertEqual(minimum(sums, pairs)[0], expected)
        self.assertEqual(enumerate_hits(cols, step), expected)

    def test_all_small_two_column_intervals(self):
        options = ((0, 0), (1, 1), (0, 1), (1, 2))
        for x, a, b, y, c, d in product(options, repeat=6):
            self.compare((((x,), (a, b)), ((y,), (c, d))))

    def test_overlapping_domains_and_multiple_addends(self):
        # Wide domains, interior target values and both directions of a cycle.
        cols = ((((1, 4), (0, 3)), ((2, 2), (4, 5))),
                (((1, 7),), ((2, 2), (1, 7))),
                (((0, 0), (3, 3)), ((3, 5), (3, 3))))
        self.compare(cols, 1)
        self.compare(cols, 2)

    def test_same_completed_values_and_per_cord_limit(self):
        bounds = {f"UR068 p{p}": (1, 1) for p in range(14, 74)}
        bounds.update({f"{obj} p{p}": (3, 3) for obj in ("UR066", "UR067") for p in range(13, 33)})
        for p in (14, 34, 54):
            bounds[f"UR068 p{p}"] = (1, 3)
        bounds["UR066 p17"] = (9, 9)
        cost, values = paired(bounds, 4)
        # A sum of nine misses both threes and wins the single shifted nine.
        # All other shifted targets are threes. Only one shifted hit is lost.
        self.assertEqual(cost, -2)
        for p in (14, 34, 54):
            self.assertEqual(values[f"UR068 p{p}"], 3)
        chosen = {k: values[k] for k, (a, b) in bounds.items() if a != b}
        event = dict(assignment=chosen, shift=4, published=37, shifted=39, margin=-2)
        example(bounds, chosen, event, [-2, 0, 0, 0])
        with self.assertRaisesRegex(ValueError, "exceeds bounds"):
            example(bounds, chosen, dict(event, assignment=chosen | {"UR068 p14": 4}), [-2, 0, 0, 0])
        with self.assertRaisesRegex(ValueError, "Witness counts"):
            example(bounds, chosen, dict(event, published=36), [-2, 0, 0, 0])
