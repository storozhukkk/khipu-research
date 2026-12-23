import math
import unittest

from scripts.feasibility import estimate


def tail(n, k, p):
    return sum(math.comb(n, i) * p**i * (1 - p)**(n - i) for i in range(k, n + 1))


class FeasibilityTests(unittest.TestCase):
    def test_first_adequate_and_discrete_drop(self):
        estimate8 = estimate(8, .75)
        self.assertEqual(estimate8.critical_wins, 7)
        self.assertAlmostEqual(estimate8.power, tail(8, 7, .75))
        self.assertEqual(estimate8.first_adequate, 23)
        for n in range(8, 25):
            k = next(i for i in range(1, n + 2) if tail(n, i, .5) <= .05)
            self.assertEqual(tail(n, k, .75) >= .8, n == 23)
        self.assertEqual(estimate(23, .75).first_adequate, 23)
        self.assertGreater(estimate(24, .75).first_adequate, 24)

    def test_unattainable_and_boundary(self):
        for n in (0, 4):
            result = estimate(n, 1)
            self.assertIsNone(result.critical_wins)
            self.assertEqual(result.power, 0)
            self.assertEqual(result.first_adequate, 5)
        self.assertEqual(estimate(4, 1, alpha=.0625).critical_wins, 4)
        self.assertIsNone(estimate(8, .501).first_adequate)

    def test_invalid_scenarios(self):
        for args in [(-1, .8), (1001, .6), (1.5, .6), (8, .5), (8, 1.1),
                     (8, .6, 0), (8, .6, .05, .01), (8, .6, .05, 1)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                estimate(*args)
