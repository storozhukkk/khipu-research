"""Checks for the UR006 positional audit."""
import csv
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import ur006


class Pairing(unittest.TestCase):
    def test_marker_is_an_abstention_even_if_the_next_loop_fits(self):
        direct = list(range(1, 21))
        groups = [direct, [21], [22]]
        ends = {(i,): "" for i in range(1, 23)}
        ends.update({(1, 1): "K", (22, 1): "B", (22, 1, 1): "K"})
        rows, extras = ur006.pair_map(groups, ends)
        row, = rows
        self.assertEqual((row["carrier"], row["loop"], row["abstained"]), (21, 0, 1))
        self.assertEqual((row["post_carrier"], row["post_loop"], row["post_deeper"]), (22, 1, 1))
        self.assertEqual((row["loop_bc"], row["post_loop_bc"]), (0, 1))
        self.assertEqual(extras, {2: [21, 21, 0], 3: [22, 22, 1]})
        rows, _ = ur006.pair_map([direct, [21]], {(i,): "K" for i in range(1, 22)} |
                                 {(21, 1): "U", (21, 1, 1): "K"})
        self.assertEqual((rows[0]["loop"], rows[0]["deeper"], rows[0]["abstained"]), (1, 1, 0))

    def test_unlinked_child_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "parent"):
            ur006.pair_map([[1]], {(1,): "", (1, 2, 1): "K"})

    def test_preserved_map(self):
        with (ROOT / "reports/ur006.csv").open(encoding="utf8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 48)
        for source in ("S01", "S02"):
            sample = [{k: int(v) for k, v in r.items() if k != "source"}
                      for r in rows if r["source"] == source]
            self.assertEqual([r["pair"] for r in sample if r["abstained"]], [3])
            self.assertEqual([r["pair"] for r in sample if r["carrier"] != r["post_carrier"]], [3])
            ref = ur006.forecasts()
            self.assertEqual([r["pair"] for r, expected in zip(sample, ref["figure"], strict=True)
                              if (r["direct"], r["post_loop"]) != expected], [8])
            strict = ur006.scores(sample, ref)
            self.assertEqual(strict["covered_subtotal"], 699)
            self.assertEqual(strict["block_hits"]["forecast"], [5, 6, 6, 6])
            self.assertEqual(strict["rotation_hits"]["nine"], [20] * 24)

    @unittest.skipUnless(ur006.DB.exists(), "Build the local database for source comparison")
    def test_reproduce_both_reports(self):
        rows, result = ur006.run()
        self.assertEqual(json.loads(json.dumps(result)),
                         json.loads((ROOT / "reports/ur006.json").read_text(encoding="utf8")))
        with (ROOT / "reports/ur006.csv").open(encoding="utf8", newline="") as f:
            self.assertEqual([{k: str(v) for k, v in r.items()} for r in rows], list(csv.DictReader(f)))
