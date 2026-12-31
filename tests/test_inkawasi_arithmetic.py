"""Offline checks for the retrospective Inkawasi arithmetic reproduction."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from collections import Counter
from unittest.mock import Mock

from scripts.inkawasi.arithmetic import balance as b
from scripts.inkawasi.arithmetic.boundaries import (
    BASE,
    STRUCTURE,
    TABLES,
    inputs,
    layouts,
    partition,
    readcsv,
    verify_frozen_inputs,
    verify_structure,
)


class Rules(unittest.TestCase):
    def test_literal(self):
        for raw in ("", "?", "2[4]", "1,0", "12.0", "-1", "0 0", "1,2345"):
            self.assertIsNone(b.number(raw))
        self.assertEqual([b.number(v) for v in ("0", " 005 ", "12,345")], [0, 5, 12345])

    def test_copies_are_not_addends(self):
        rows = [
            dict(row=str(i), path=k, raw=v)
            for i, (k, v) in enumerate([("p1", "11"), ("p2", "10"), ("p2s1", "1"), ("p2s1", "1")], 1)
        ]
        ledger = b.reconcile(rows)
        self.assertEqual(b.amounts(rows, ledger), [11, 10, 1])
        self.assertEqual(b.amounts(rows, ledger, printed=True), [11, 10, 1, 1])
        rows[-1]["raw"] = "?"
        self.assertIsNone(b.reconcile(rows)["p2s1"]["value"])

    def test_conflict_and_possible_subtotal_never_repair(self):
        rows = [
            dict(row=str(i), path=k, raw=v)
            for i, (k, v) in enumerate([("p4", "6"), ("p4s1", "3"), ("p4s1s1", "8"), ("p4", "9")], 1)
        ]
        entry = b.reconcile(rows)["p4"]
        self.assertTrue(entry["subtotal_possible"])
        self.assertIsNone(entry["value"])
        self.assertEqual((entry["first"], entry["last"]), (6, 9))
        rows[1]["raw"] = "?"
        self.assertFalse(b.reconcile(rows)["p4"]["subtotal_possible"])

    def test_failures_and_abstentions(self):
        self.assertTrue(b.evaluate([10, 10, 0], 10)["strict"])
        self.assertFalse(b.evaluate([0, 0, 0], 10)["strict"])
        wrong = b.evaluate([18, 8, 10], 10)
        self.assertTrue(wrong["balanced"])
        self.assertFalse(wrong["strict"])
        self.assertTrue(b.evaluate([18, 8, 10], 10, marker=2)["strict"])
        self.assertEqual(b.evaluate([18, 10, 9], 10)["difference"], -1)
        for args, kw, reason in [
            ([8, 8], {}, "short"),
            ([8, 8, None], {}, "unreadable"),
            ([12, 10, 2], {"held": True}, "disputed"),
        ]:
            result = b.evaluate(args, 10, **kw)
            self.assertEqual(result["status"], reason)
            for key in ("strict", "balanced", "fixed_ok", "rhs", "difference"):
                self.assertIsNone(result[key])

    def test_closed_and_orphan_annotations(self):
        self.assertEqual(
            list(partition(".AF..A.A..", [1, 0, 0, 1, 1, 0, 0, 0, 0, 1])),
            [(1, 4, True), (5, 7, False), (7, 10, True)],
        )

    def test_marked_spans_check_printed_sum_separately(self):
        # Synthetic span. The fixed role comes third. The last component is repeated.
        rows = [
            dict(
                row=str(i),
                path=p,
                alternate_path=p,
                pendant=i,
                role=role,
                raw=value,
                held=False,
                annotation="",
                mark=i == 4,
                cluster="1",
            )
            for i, (p, role, value) in enumerate(
                [("p1", "A", "15"), ("p2", ".", "5"), ("p3", "F", "10"), ("p3", ".", "10")], 1
            )
        ]
        spans, roles = layouts({s: rows for s in b.SERIES})
        self.assertEqual(roles[0]["proposal"], 1)
        book = b.reconcile(rows)

        def compare(mark):
            rows[-1]["annotation"] = mark
            calls = list(b.author("UR267B", rows, book, book, spans[:1], []))
            return calls[0], list(b.compare_sums(calls[:1], calls[1:2]))

        for mark, match in [("15", "distinct_only"), ("25", "lines_only"), ("55", "neither")]:
            marked, pairs = compare(mark)
            self.assertTrue(marked["strict"])
            self.assertEqual(marked["fixed_index"], 3)
            self.assertEqual(pairs[0]["matches"], match)
            self.assertTrue(pairs[0]["different"])
        marked, pairs = compare("?")
        self.assertTrue(marked["strict"])
        self.assertIsNone(marked["annotation_equals_rhs"])
        self.assertEqual(pairs, [])

    def test_alternative_paths_change_only_sensitivity(self):
        rows = [
            dict(path="p1", alternate_path="p1", raw="12"),
            dict(path="p1s1", alternate_path="p1s1", raw="10"),
            dict(path="p1s1s1", alternate_path="p1s1s1", raw="2"),
            dict(path="p1s1", alternate_path="p1s1s1", raw="10"),
            dict(path="p1s1s1", alternate_path="p1s1", raw="2"),
        ]
        self.assertEqual(b.amounts(rows, b.reconcile(rows)), [12, 10, 2])
        alt = b.reconcile(rows, "alternate_path")
        self.assertEqual(b.amounts(rows, alt, "alternate_path"), [12, None, None])
        self.assertEqual(b.amounts(rows, alt, "alternate_path", "first"), [12, 10, 2])
        self.assertEqual(b.amounts(rows, alt, "alternate_path", "last"), [12, 2, 10])

    def test_no_restarting_triples(self):
        rows = [
            dict(row=str(i), level="1", path=f"p{i}", pendant=i, raw=str(v), held=i == 2)
            for i, v in enumerate([12, 10, 2, 11, 10, 1, 8], 1)
        ]
        out = list(b.triples("UR267B", rows, b.reconcile(rows)))
        self.assertEqual(
            [(r["first_pendant"], r["status"]) for r in out], [(1, "disputed"), (4, "scored"), (7, "short")]
        )

    def test_rotations_keep_fixed_test_at_destination(self):
        seq = [
            dict(series="x", **b.evaluate(v, 10)) for v in [[11, 10, 2], [12, 9, 2], [7, 7], [14, 10, 4]]
        ]
        self.assertEqual([(r["balanced"], r["strict"]) for r in b.rotations(seq)], [(1, 1), (1, 0)])


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = json.loads((BASE / "results.json").read_bytes())
        cls.all = cls.results["ALL"]

    def test_pinned_inputs_and_document_guard(self):
        protocol, _ = verify_frozen_inputs()
        paper = protocol["../S1045663518000640sup001.docx"]
        self.assertEqual(paper, "add4e9b8d99128897b494d10ff267f9c88fa041d9552b10298a63aa1d62bc33a")
        counts = {"rows.csv": 606, "cords.csv": 513, "blocks.csv": 428, "clusters.csv": 114}
        self.assertEqual(set(TABLES), set(counts))
        for name in counts:
            self.assertRegex(protocol["../structure/" + name], r"^[a-f0-9]{64}$")
        if STRUCTURE.exists():
            verify_structure(protocol)
            for name, count in counts.items():
                self.assertEqual(len(readcsv(name, STRUCTURE)), count)
        bad = Mock()
        bad.read_bytes.return_value = b"unexpected document"
        with self.assertRaisesRegex(ValueError, "Input drift"):
            inputs(bad)

    def test_replay_rejects_incomplete_and_changed_exports(self):
        protocol, _ = verify_frozen_inputs()
        with TemporaryDirectory() as temp:
            directory = Path(temp)
            for name in TABLES[:-1]:
                (directory / name).write_bytes(b"synthetic")
            with self.assertRaisesRegex(ValueError, "Missing structural export"):
                verify_structure(protocol, directory)
            (directory / TABLES[-1]).write_bytes(b"synthetic")
            with self.assertRaisesRegex(ValueError, "Input drift"):
                verify_structure(protocol, directory)

    def test_aggregate_matches_each_outcome(self):
        rows = readcsv("outcomes.csv")
        self.assertEqual(len(rows), 214)
        for rule, family in (("primary", "catalogue"), ("marked", "authors")):
            for s in b.SERIES:
                summary = self.results[s][family][rule]
                units = [r for r in rows if r["series"] == s and r["rule"] == rule]
                self.assertEqual([int(r["unit"]) for r in units], list(range(1, summary["total"] + 1)))
                self.assertEqual(Counter(r["status"] for r in units), summary["statuses"])
                for key, metric in (("fixed_ok", "fixed"), ("balanced", "balanced"), ("strict", "strict")):
                    self.assertEqual(sum(r[key] == "True" for r in units), summary[metric])
                    for r in units:
                        self.assertEqual(r[key] != "", r["status"] == "scored")

    def test_reference_counts(self):
        expected = {
            "UR267A": (29, 26, 15, 22, 14, 22, 15, 20),
            "UR267B": (26, 25, 11, 22, 10, 21, 12, 18),
            "UR275": (26, 26, 11, 22, 10, 25, 10, 21),
            "UR268": (33, 28, 1, 16, 1, 23, 1, 6),
        }
        for s, counts in expected.items():
            result = self.results[s]
            r = result["catalogue"]["primary"]
            a = result["authors"]["marked"]
            self.assertEqual(
                (
                    r["total"],
                    r["scored"],
                    r["balanced"],
                    r["fixed"],
                    r["strict"],
                    a["scored"],
                    a["strict"],
                    result["marked"]["matched_sums"],
                ),
                counts,
            )
        self.assertEqual(self.all["catalogue"]["no_zero"]["statuses"]["zero_set_aside"], 40)
        self.assertEqual(
            self.all["catalogue"]["primary"]["statuses"],
            dict(scored=105, short=6, disputed=2, unreadable=1),
        )
        self.assertEqual(len(readcsv("rotations.csv")), 101)
        self.assertEqual(self.all["path_states"]["path"], dict(single=427, consistent=85, unreadable=1))
        self.assertEqual(self.all["path_states"]["alternate_path"]["conflict"], 4)

    def test_paired_denominators_and_branches(self):
        t = self.all["versus_triples"]
        self.assertEqual(t["shared"], 45)
        self.assertEqual(t["strict"], dict(both=17, primary_only=2, baseline_only=3, neither=23))
        self.assertEqual(t["balanced"], dict(both=18, primary_only=2, baseline_only=3, neither=22))
        self.assertEqual(
            self.all["branches_versus_pendants"]["strict"],
            dict(both=0, primary_only=2, baseline_only=3, neither=34),
        )
        self.assertEqual(self.all["versus_author_span"]["shared"], 82)
        self.assertEqual(self.all["versus_author_start"]["shared"], 90)
        self.assertEqual(self.all["leftovers"], 5)

    def test_annotation_accounting(self):
        self.assertEqual(
            (self.all["total_sum_marks"], self.all["questions"], self.all["orphan_sum_marks"]), (103, 8, 4)
        )
        self.assertEqual(self.all["marked"]["checked_sums"], 89)
        self.assertEqual(self.all["marked"]["fully_confirmed"], 37)
        self.assertEqual(
            self.all["checked_annotation_matches"],
            dict(both=61, lines_only=12, distinct_only=4, neither=12),
        )
        diff = readcsv("different_sums.csv")
        self.assertEqual(
            Counter(r["matches"] for r in diff), dict(lines_only=12, distinct_only=4, neither=4)
        )
        marked = {
            (r["series"], r["unit"]): (r["start"], r["end"])
            for r in readcsv("outcomes.csv")
            if r["rule"] == "marked" and r["status"] == "scored"
        }
        self.assertEqual(len({(r["series"], r["proposal"]) for r in diff}), 20)
        for r in diff:
            self.assertEqual(marked[r["series"], r["proposal"]], (r["start"], r["end"]))
        for s in b.SERIES:
            self.assertEqual(
                Counter(r["matches"] for r in diff if r["series"] == s),
                self.results[s]["different_rhs_matches"],
            )
        self.assertEqual(self.all["orphan_rows"], 52)


if __name__ == "__main__":
    unittest.main()
