"""Synthetic edge cases and a complete replay when both pinned inputs exist."""

import csv
from io import StringIO
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

# CI discovers tests in a second checkout with the original scripts package loaded.
ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT / "scripts"), *sys.path]):
    from inkawasi.summaries import check, structure
    from inkawasi.summaries.check import actual, bound, build, field_check, summary
    from inkawasi.summaries.extract import parse, reading
    from inkawasi.summaries.structure import check_partition, dimensions


class AdmissionTests(unittest.TestCase):
    def test_count_and_rank_are_distinct(self):
        one = dimensions([2, 1, 4], 3)
        self.assertTrue(one["one_per_group"])
        self.assertFalse(one["same_rank_across_groups"])
        repeated = dimensions([3, 3], 3)
        self.assertFalse(repeated["one_per_group"])
        self.assertTrue(repeated["same_rank_across_groups"])

    def test_divisibility_does_not_define_rows(self):
        a = dimensions([1, 2, 2, 3], 2)
        self.assertTrue(a["divisible_by_short_width"])
        self.assertFalse(a["one_per_group"])
        self.assertFalse(a["same_rank_across_groups"])

    def test_no_truncated_row_or_single_row(self):
        self.assertFalse(dimensions([3, 2], 3)["same_rank_across_groups"])
        self.assertFalse(dimensions([3], 3)["same_rank_across_groups"])

    def test_invalid_dimensions(self):
        for rows, width in [([], 1), ([0], 4), ([1], 0)]:
            with self.assertRaises(ValueError):
                dimensions(rows, width)

    def test_gaps_overlap_wrong_end_and_size(self):
        valid = [dict(group=1, first=1, last=2, size=2), dict(group=2, first=3, last=3, size=1)]
        check_partition(valid, 3)
        for change in [dict(first=2, size=2), dict(first=4, last=4),
                       dict(last=4, size=2), dict(size=3), dict(group=3)]:
            with self.assertRaises(ValueError):
                check_partition([valid[0], valid[1] | change], 3)


class CompatibilityTests(unittest.TestCase):
    def test_clean_integer_only(self):
        self.assertEqual(parse(" 00.000 "), 0)
        self.assertEqual(parse("7.0"), 7)
        for s in ["", "?", "0?", "2.1", "[4]", "-4", "+2", "1e3", "[formula]"]:
            self.assertIsNone(parse(s))

    def test_equal_total_but_one_input_too_large(self):
        r = actual({1: 5, 2: 1}, {1: 3, 2: 3})
        self.assertEqual(r["reasons"], ["input_larger_than_any_output"])
        self.assertEqual(r["above_observed_max"], [1])

    def test_total_excess_within_maximum(self):
        r = actual({1: 4, 2: 4}, {1: 4, 2: 3})
        self.assertEqual(r["reasons"], ["known_inputs_exceed_total", "unequal_totals"])
        self.assertTrue(bound({1: 3, 2: 3, 3: 3}, 2, 4)["over_capacity"])

    def test_total_shortfall_needs_complete_input(self):
        self.assertEqual(actual({1: 1, 2: 2}, {1: 4})["reasons"], ["unequal_totals"])
        self.assertEqual(actual({1: 1, 2: None}, {1: 4})["status"], "unresolved")
        self.assertEqual(actual({1: 9, 2: None}, {1: 4})["status"], "incompatible")

    def test_missing_output_not_zero_or_capped(self):
        r = actual({1: 10}, {1: 1, 2: None})
        self.assertEqual(r["status"], "unresolved")
        self.assertIsNone(r["outputs"]["total"])
        self.assertIsNone(r["above_observed_max"])
        self.assertEqual(r["minimum_required_in_unknown_outputs"], 9)
        self.assertEqual(bound({1: 10}, 2, 4)["status"], "incompatible_if_capped")

    def test_display_handles_missing_and_suspended_results(self):
        for output, expected in [(None, "unknown above output maximum"), (6, "suspended")]:
            with self.subTest(output=output):
                inputs, outputs = {1: 10}, {1: output}
                recorded = actual(inputs, outputs)
                result = dict(recorded=recorded, conservative=recorded, H=4,
                              field=field_check(outputs, {}, 4))
                if not result["field"]["suspended"]:
                    result["conditional"] = {"core": {"all": bound(inputs, 1, 4)}}
                with patch.object(check, "build", return_value=({}, {"sample": result})), \
                        patch.object(sys, "argv", ["check"]), patch.object(sys, "stdout", StringIO()) as out:
                    check.main()
                self.assertIn(expected, out.getvalue())

    def test_equalities_never_prove_partition(self):
        # Three twos cannot be divided into two threes.
        r = actual({1: 2, 2: 2, 3: 2}, {1: 3, 2: 3})
        self.assertEqual(r["status"], "necessary_checks_pass")
        self.assertEqual(bound({1: 3, 2: 3}, 2, 3)["status"], "no_bound_violation")

    def test_connector_can_eliminate_sole_witness(self):
        self.assertEqual(bound({1: 5, 2: 1}, 2, 4, True)["status"], "no_bound_violation")
        r = bound({3: 7, 1: 7, 2: None}, 2, 4, True)
        self.assertEqual(r["above_cap"], [3])
        self.assertFalse(r["over_capacity"])

    def test_field_scope(self):
        self.assertTrue(field_check({1: 1}, {1: 6}, 4)["suspended"])
        self.assertTrue(field_check({1: 5}, {1: None}, 4)["suspended"])
        self.assertEqual(field_check({1: None}, {}, 4)["recorded"], "incomplete")
        self.assertEqual(field_check({1: 4}, {}, 4)["recorded"], "within")

    def test_zero_and_absent(self):
        self.assertEqual(summary({1: 0})["total"], 0)
        self.assertIsNone(summary({1: None})["total"])
        self.assertIsNone(summary({1: None})["max_known"])

    def test_core_needs_matching_readings_ends_and_a_knot(self):
        row = {"kfg_end": "K", "raw_I": "7", "raw_J": "7.0"}
        self.assertTrue(reading(row, "K", 1)["core"])
        self.assertTrue(reading(row | {"raw_J": ""}, "K", 1)["core"])
        self.assertFalse(reading(row, "K", 0)["core"])
        self.assertFalse(reading(row, "B", 1)["core"])
        self.assertFalse(reading(row | {"kfg_end": "R"}, "K", 1)["core"])
        for alternate in ("?", "0", "8"):
            result = reading(row | {"raw_J": alternate}, "K", 1)
            self.assertFalse(result["core"])
            self.assertEqual(result["value"], 7)
        self.assertIsNone(reading(row | {"raw_I": ""}, "K", 1)["value"])
        self.assertFalse(reading(row | {"raw_I": "0", "raw_J": "0"}, "K", 1)["core"])


@unittest.skipUnless(all((ROOT / "data/raw" / f).is_file() for f in ("khipu.db", "kfg-2024.zip")),
                     "Requires S01 and S02")
class ReplayTests(unittest.TestCase):
    def test_structural_and_arithmetic_results(self):
        self.assertEqual(structure.ROOT, ROOT)
        files, report = build()  # Also checks all four output digests.
        self.assertEqual(len(list(csv.DictReader(StringIO(files["groups.csv"])))), 51)
        audit = json.loads(files["audit.json"])
        for source, counts in (("UR260", (24, 19, 4, 18, 5)), ("UR259", (13, 2, 0, 2, 0)),
                               ("UR264", (211, 2, 0, 0, 0)), ("UR265", (14, 10, 1, 0, 0))):
            record = audit["records"][source]
            self.assertIsNone(record["complete"])
            self.assertEqual((record["roots"], *(
                record[level].get(depth, 0) for level in ("okr_by_level", "kfg_by_level")
                for depth in ("2", "3"))), counts)
        checks = audit["dimensions"]
        for shape in checks.values():
            self.assertFalse(shape["one_per_group"] or shape["same_rank_across_groups"])
        self.assertEqual([s["divisible_by_short_width"] for s in checks.values()], [False, True])

        positions = list(csv.DictReader(StringIO(files["positions.csv"])))
        marker, = [r for r in positions if r["kind"] != "ordinary"]
        self.assertEqual((marker["record"], marker["p"], marker["raw_I"], marker["raw_J"]),
                         ("UR264", "199", "", ""))
        rows = [r for r in positions if r["kind"] == "ordinary"]
        self.assertEqual(len(rows), 261)
        self.assertEqual(sum(r["value"] == "0" for r in rows), 65)
        self.assertTrue(all(r["value"] and not r["raw_J"] and r["okr_end"] == r["kfg_end"]
                            for r in rows))

        for context, expected, core, sensitivity in (
            ("corridor", (24, 13, 694, 31, 116, 4, 12), (17, 7, 424, 18, 406),
             [(24, 694, 12), (17, 424, 9), (17, 424, 9)]),
            ("hall", (210, 14, 4677, 30, 180, 7, 118), (68, 11, 2142, 27, 2115),
             [(210, 4677, 118), (68, 2142, 54), (67, 2140, 54)]),
        ):
            result = report[context]
            recorded = result["recorded"]
            x, y = recorded["inputs"], recorded["outputs"]
            self.assertEqual(recorded["status"], "incompatible")
            self.assertEqual((x["n"], y["n"], x["total"], y["total"], x["max_known"],
                              y["max_known"], len(recorded["above_observed_max"])), expected)
            strict = result["conservative"]
            x, y = strict["inputs"], strict["outputs"]
            self.assertEqual(strict["status"], "unresolved")
            self.assertEqual((x["known"], y["known"], x["subtotal"], y["subtotal"],
                              strict["minimum_required_in_unknown_outputs"]), core)
            self.assertEqual(result["field"]["recorded"], "within")
            for label, metrics in zip(("recorded", "core", "core_no_notes"), sensitivity):
                layer = result["conditional"][label]
                full = layer["all"]
                self.assertEqual((full["known"], full["subtotal"], full["n_above"]), metrics)
                self.assertTrue(full["over_capacity"])
                if context == "hall":
                    one = layer["allow_one_connector"]
                    self.assertEqual((one["subtotal"], one["n_above"], one["max_known"]),
                                     (metrics[1] - 180, metrics[2] - 1, 180))
                    self.assertTrue(one["over_capacity"])
                else:
                    self.assertNotIn("allow_one_connector", layer)
