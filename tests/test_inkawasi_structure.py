"""Exercise the Inkawasi reconstruction on invented trees and on the pinned catalogues."""
from collections import Counter, defaultdict
import csv
from functools import lru_cache
import io
import json
import unittest

from scripts.inkawasi.structure.extract import BASE, DB, ZIP, PAPER, check, parse_path, path_name
from scripts.inkawasi.structure.reconstruct import compile_outputs, invert, labels_of, render, spine, verify


@lru_cache(maxsize=None)
def forests(n):
    """All ordered forests on n nodes via the size of the first subtree."""
    if not n:
        return ((),)
    return tuple((inside, *rest) for children in range(n)
                 for inside in forests(children) for rest in forests(n-children-1))


def convert(shape, root):
    yield root
    for i, child in enumerate(shape, 1):
        yield from convert(child, (*root, i))


def expansion(shape, tag):
    """Independent expansion with nested tuples and no flat path prefix test."""
    def scan(node, label):
        yield label
        for i, child in enumerate(node, 1):
            yield from scan(child, i)
    yield from scan(shape, tag)
    for i, child in enumerate(shape, 1):
        yield from expansion(child, i)


class StructuralTest(unittest.TestCase):
    def test_catalogue_path_format(self):
        self.assertEqual(parse_path("p52s5s1s1"), (52, 5, 1, 1))
        for invalid in ["p2s0", "p0002", "p-1", "p1s02", "p4.1"]:
            with self.assertRaises(ValueError):
                parse_path(invalid)

    def test_every_ordered_shape_to_eight_nodes(self):
        shapes = defaultdict(set)
        for size in range(1, 9):
            for shape in forests(size-1):
                positions = tuple(expansion(shape, 13))
                tree = tuple(convert(shape, (13,)))
                shapes[positions].add(tree)
                self.assertEqual(labels_of(render(tree)), list(positions))
        self.assertEqual(sum(map(len, shapes.values())), 626)
        for seq, expected in shapes.items():
            self.assertEqual({t for t in invert(seq) if len(t) <= 8}, expected)

    def test_same_count_different_order(self):
        self.assertEqual(invert([22, 1, 2, 1, 2]), [((22,), (22, 1), (22, 2))])
        self.assertEqual(invert([22, 1, 1, 2, 2]), [])

    def test_excess_and_missing(self):
        self.assertEqual(invert([42, 1]), [])
        self.assertEqual(invert([42, 1, 1, 1]), [])
        self.assertEqual(invert([42]), [((42,),)])

    def test_missing_and_ambiguous_spine(self):
        self.assertEqual(spine([1, 2, 3, 1, 1, 4], 4), [0, 1, 2, 5, 6])
        for seq in ([1, 2, 4], [1, 2, 1, 2, 3, 4], [2, 1, 2, 3, 4]):
            with self.assertRaises(ValueError):
                spine(seq, 4)

    def test_span_and_parent_checks(self):
        check([(1,), (1, 1), (2,)], [(1, 1), (2, 2)])
        for paths, spans in [
                ([(1,), (2, 1)], [(1, 1)]), ([(1,), (1, 2)], [(1, 1)]),
                ([(1,), (1,)], [(1, 1)]), ([(1,), (2,)], [(1, 1), (1, 2)]),
                ([(1,), (2,)], [(1, 1)])]:
            with self.assertRaises(ValueError):
                check(paths, spans)

    def test_conservative_disputes(self):
        diffs = json.loads((BASE / "differences.json").read_bytes())
        self.assertEqual({(d["series"], d["pendant"]) for d in diffs}, {("UR267B",52), ("UR268",88)})
        for d in diffs:
            self.assertEqual(len(d["x_paths"]), len(d["y_paths"]))
            self.assertNotEqual(d["printed_labels"], d["y_labels"])
            self.assertEqual(len(d["printed_labels"]), d["printed_end"]-d["printed_start"]+1)
            self.assertEqual(invert(d["printed_labels"]), [tuple(map(parse_path,d["x_paths"]))])


@unittest.skipUnless(DB.exists() and ZIP.exists(), "Requires the two pinned catalogue downloads")
class InkawasiReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.outputs = compile_outputs(from_catalogues=True)
        verify(cls.outputs)
        if PAPER.exists():
            if compile_outputs() != cls.outputs:
                raise AssertionError("Document and catalogue reconstructions differ")

    def test_coverage_and_reference_integrity(self):
        def rows(name):
            return list(csv.DictReader(io.StringIO(self.outputs[name].decode("utf8"))))
        printed, cords, segments = rows("rows.csv"), rows("cords.csv"), rows("clusters.csv")
        self.assertEqual((len(printed), len(cords), len(segments)), (606, 513, 114))
        details = json.loads(self.outputs["summary.json"])["series"]
        for series, item in details.items():
            selected = [r for r in printed if r["series"] == series]
            paths = [r for r in cords if r["series"] == series]
            groups = [r for r in segments if r["series"] == series]
            self.assertEqual(len(selected), item["printed"])
            self.assertEqual(len(paths), item["paths"])
            self.assertEqual(len({r["okr_cord_id"] for r in paths}), len(paths))
            self.assertEqual([int(r["row"]) for r in selected],
                             [i for g in groups for i in range(int(g["first_row"]), int(g["last_row"])+1)])
            self.assertEqual(Counter(r["path"] for r in selected if r["own_visit"] == "1"),
                             Counter(r["path"] for r in paths))
            for cord in paths:
                p = parse_path(cord["path"])
                observed = [r for r in selected if r["path"] == cord["path"]]
                self.assertEqual([r["visit"] for r in observed], [path_name(p[:k]) for k in range(1,len(p)+1)])
                self.assertEqual([r["row"] for r in observed], cord["rows"].split())
                self.assertEqual(observed[-1]["row"], cord["own_visit_row"])
                self.assertTrue(all(r["okr_cord_id"] == cord["okr_cord_id"] for r in observed))

    def test_different_paths_with_identical_ordinals(self):
        rows = list(csv.DictReader(io.StringIO(self.outputs["rows.csv"].decode("utf8"))))
        for r in rows:
            self.assertEqual(parse_path(r["alternate_path"])[-1], int(r["ordinal"]))
            self.assertEqual(r["changes_in_challenge"] == "1", r["path"] != r["alternate_path"])
            if r["changes_in_challenge"] == "1":
                self.assertEqual(r["flexible_repeat"], "1")
            if r["flexible_repeat"] == "1":
                self.assertEqual(r["block_match"], "X_only")
        self.assertEqual(Counter((r["series"], r["alternate_path"]) for r in rows),
                         Counter((r["series"], r["path"]) for r in rows))
        changed = {(r["series"], int(r["row"])) for r in rows if r["changes_in_challenge"] == "1"}
        self.assertEqual(changed, {("UR267B",98), ("UR267B",99), ("UR268",147), ("UR268",148)})
        self.assertEqual(sum(int(r["flexible_repeat"]) for r in rows), 16)
        self.assertEqual(sum(" " in r["same_label_paths"] for r in rows), 24)
