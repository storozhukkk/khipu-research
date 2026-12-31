"""Value-free controls, independent short-case enumeration and audit replay."""

import csv
from collections import Counter
from hashlib import sha256
from itertools import combinations, product
import json
import unittest

from scripts.inkawasi.alignment.align import (
    DIRECTIONS,
    MASKS,
    MODELS,
    analyze,
    chains,
    pattern,
    run,
    select,
)
from scripts.inkawasi.alignment.extract import RAW, forest, overlap, validate
from scripts.inkawasi.alignment.replay import DOCS, PUBLIC, replay


def brute(left, right):
    for n in range(min(len(left), len(right)), -1, -1):
        fits = [
            tuple(zip(ls, rs))
            for ls in combinations(range(len(left)), n)
            for rs in combinations(range(len(right)), n)
            if all(left[i] == right[j] for i, j in zip(ls, rs))
        ]
        if fits:
            return n, len(fits), dict(Counter(e for path in fits for e in path))


def sample(i, shape=("()",), **updates):
    return dict(
        dict(
            id=i,
            shape=list(shape),
            ordinary=True,
            same_span=True,
            same_tree=True,
            colors=["A"] * len(shape),
            edges=True,
            spacing=True,
            window=False,
            expanded=False,
        ),
        **updates,
    )


class Controls(unittest.TestCase):
    def test_published_matrix(self):
        pins = json.loads((DOCS / "fingerprints.json").read_bytes())
        for name in PUBLIC:
            digest = sha256((DOCS / name).read_bytes()).hexdigest()
            self.assertEqual(digest, pins["derived_sha256"][name], name)
        with (DOCS / "alignments.csv").open(encoding="utf8", newline="") as stream:
            cases = [
                (r["pair"], r["mask"], r["model"], r["direction"]) for r in csv.DictReader(stream)
            ]
        self.assertEqual(len(cases), 96)
        self.assertCountEqual(cases, product(("1", "2"), MASKS, MODELS, DIRECTIONS))

    def test_exhaustive(self):
        strings = [v for n in range(5) for v in product("xy", repeat=n)]
        for a, b in product(strings, repeat=2):
            self.assertEqual(chains(a, b), brute(a, b), (a, b))

    def test_unique(self):
        x = ["plain", "fork", "ladder"]
        self.assertEqual(chains(x, x), (3, 1, {(0, 0): 1, (1, 1): 1, (2, 2): 1}))
        self.assertEqual(chains(x, ["other"]), (0, 1, {}))

    def test_same_parent_count_different_shape(self):
        chain = {(1,), (1, 1), (1, 1, 1)}
        fork = {(1,), (1, 1), (1, 2)}
        self.assertNotEqual(forest(chain, 1, 1), forest(fork, 1, 1))
        with self.assertRaises(ValueError):
            validate({(1,), (1, 1, 1)}, [(1, 1)])

    def test_one_partner_can_still_be_optional(self):
        a = {"L1": [sample(1), sample(2)], "R1": [sample(7)]}
        s, ledger, fixed = analyze(a, "1", "full", "tree", "forward")
        self.assertEqual((s["alignments"], fixed), (2, set()))
        self.assertEqual([r["state"] for r in ledger], ["ambiguous"] * 3)
        self.assertEqual([r["skipped_in"] for r in ledger], [1, 1, 0])

    def test_reverse_both_levels(self):
        x = {
            "L1": [sample(1), sample(2, ["()", "(())"])],
            "R1": [sample(1, ["(())", "()"]), sample(2)],
        }
        self.assertEqual(analyze(x, "1", "full", "tree", "reverse")[2], {(1, 2), (2, 1)})
        self.assertEqual(analyze(x, "1", "full", "tree", "forward")[2], {(1, 2)})

    def test_orientation_limit_and_positive_control(self):
        # A true positive with known orientation must not be vetoed by reversal.
        sides = {k: [sample(i, ["()"] * i) for i in (1, 2, 3)] for k in ("L1", "R1", "L2", "R2")}
        obj = json.loads(run(sides)["stability.json"])["1"]
        self.assertEqual(obj["stable_forward"], [[1, 1], [2, 2], [3, 3]])
        self.assertEqual(obj["stable_both"], [])
        self.assertEqual(obj["stable_reverse"], [])

    def test_missing_and_disputes(self):
        self.assertEqual(select(sample(1, colors=None), "full", "pattern")[1], "unclear_color")
        self.assertEqual(select(sample(1, same_tree=False), "full", "tree")[1], "tree_dispute")
        self.assertEqual(select(sample(1, same_tree=False), "full", "spans"), (1, ""))
        self.assertEqual(select(sample(1, same_span=False), "full", "spans")[1], "span_dispute")
        self.assertEqual(select(sample(1, ordinary=False), "full", "okr")[1], "landmark")
        self.assertEqual(select(sample(1, window=True), "window", "tree")[1], "exposed")
        self.assertTrue(overlap(43, 45, 44, 58))
        self.assertFalse(overlap(59, 63, 44, 58))
        self.assertEqual(pattern(["W", "W", "AB"]), pattern(["AB", "AB", "MB"]))
        self.assertNotEqual(pattern(["W", "W", "AB"]), pattern(["AB", "MB", "AB"]))


def alternative_matching(left, right):
    """Partition each set of solutions by the fate of its last left group.

    Either that group is unused or it is matched to exactly one right group.
    Carry the intersection of pairs forward at ties instead of counting paths
    through edges of a longest chain.
    """
    previous = [(0, 1, set())] * (len(right) + 1)
    for i, left_key in left:
        current = [previous[0]]
        for end in range(1, len(right) + 1):
            size, ways, fixed = previous[end]
            for k, (j, right_key) in enumerate(right[:end]):
                if left_key != right_key:
                    continue
                n, count, links = previous[k]
                if n + 1 > size:
                    size, ways, fixed = n + 1, count, links | {(i, j)}
                elif n + 1 == size:
                    ways += count
                    fixed = fixed & (links | {(i, j)})
            current.append((size, ways, fixed))
        previous = current
    return previous[-1]


def comparison_keys(groups, paths, side, row):
    """Rebuild group keys from ordinal paths, without the forest encoder or selector."""
    model = row["model"]
    reverse = side.startswith("R") and row["direction"] == "reverse"
    result = []
    for group in groups:
        if group["side"] != side or group["kind"] != "ordinary":
            continue
        if row["mask"] != "full" and group[row["mask"]] == "True":
            continue
        if model == "edges" and group["separated"] == "False":
            continue
        if model == "spacing" and group["spacing_pass"] == "False":
            continue
        index = group["ordinal"]
        entries = paths[side, index]
        okr = {p for p, r in entries.items() if r["okr"] == "True"}
        kfg = {p for p, r in entries.items() if r["kfg_cords_row"]}
        roots = sorted((p for p in okr if len(p) == 1), reverse=reverse)
        if model == "spans":
            if set(roots) != {p for p in kfg if len(p) == 1}:
                continue
        elif model != "okr" and okr != kfg:
            continue
        key = tuple(frozenset(p[1:] for p in okr if p[:1] == root) for root in roots)
        if model in ("spans", "count"):
            key = len(roots)
        if model in ("literal", "pattern"):
            codes = [entries[p]["okr_pigment"] for p in roots]
            if "" in codes or codes != [entries[p]["kfg_pigment"] for p in roots]:
                continue
            key = (key, codes if model == "literal" else [codes.index(c) for c in codes])
        result.append((int(index), key))
    return result[::-1] if reverse else result


@unittest.skipUnless(
    all((RAW / name).is_file() for name in ("khipu.db", "kfg-2024.zip")), "Requires S01 and S02"
)
class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = replay()
        cls.rows = list(csv.DictReader(cls.files["alignments.csv"].decode().splitlines()))
        cls.data = json.loads(cls.files["structure.json"])

    def test_sources_and_scope(self):
        records = json.loads(self.files["records.json"])
        observed = [
            (r["record"], r["okr_roots"], r["kfg_roots"], r["okr_children"], r["kfg_children"])
            for r in records.values()
        ]
        self.assertEqual(
            observed,
            [
                ("UR267A", 82, 82, 6, 6),
                ("UR255", 86, 89, 4, 0),
                ("UR267B", 103, 103, 28, 28),
                ("UR256", 118, 118, 58, 0),
            ],
        )
        self.assertEqual(list(map(len, self.data.values())), [29, 29, 26, 24])
        fields = set(
            "id ordinary same_span same_tree shape colors edges spacing window expanded".split()
        )
        for groups in self.data.values():
            for ordinal, row in enumerate(groups, 1):
                self.assertEqual(set(row), fields)
                self.assertEqual(row["id"], ordinal)
                for tree in row["shape"]:
                    self.assertFalse(set(tree) - set("()"))

    def test_reversed_pair_two_link_disappears_on_full_records(self):
        partners = csv.DictReader(self.files["partners.csv"].decode().splitlines())
        example = {
            row["mask"]: (row["state"], row["possible"], row["skipped_in"])
            for row in partners
            if row["side"] == "L2" and row["cluster"] == "15"
            and row["model"] == "tree" and row["direction"] == "reverse"
        }
        self.assertEqual(example["window"], ("forced", "12@3", "0"))
        self.assertEqual(example["full"], ("unmatched", "", "1716"))

    def test_alternative_calculation(self):
        groups = list(csv.DictReader(self.files["groups.csv"].decode().splitlines()))
        paths = {}
        for entry in csv.DictReader(self.files["paths.csv"].decode().splitlines()):
            p = tuple(map(int, entry["path"][1:].split("s")))
            paths.setdefault((entry["side"], entry["cluster"]), {})[p] = entry
        fixed = {}
        for entry in csv.DictReader(self.files["partners.csv"].decode().splitlines()):
            if entry["state"] == "forced" and entry["side"].startswith("L"):
                key = tuple(entry[k] for k in ("pair", "mask", "model", "direction"))
                other = int(entry["possible"].split("@")[0])
                fixed.setdefault(key, set()).add((int(entry["cluster"]), other))
        self.assertEqual(len(self.rows), 96)
        for row in self.rows:
            case = tuple(row[k] for k in ("pair", "mask", "model", "direction"))
            left, right = [
                comparison_keys(groups, paths, prefix + row["pair"], row) for prefix in "LR"
            ]
            size, ways, links = alternative_matching(left, right)
            actual = (len(left), len(right), size, ways, len(links))
            self.assertEqual(
                actual,
                tuple(int(row[k]) for k in ("left", "right", "maximum", "alignments", "forced")),
                case,
            )
            self.assertEqual(links, fixed.get(case, set()), case)

    def test_decision_and_counterexamples(self):
        summary = json.loads(self.files["stability.json"])
        for side in summary.values():
            for direction in ("forward", "reverse", "both"):
                self.assertEqual(side["stable_" + direction], [])
        self.assertEqual(summary["2"]["outside_forward"], [[3, 12], [4, 13]])
        self.assertEqual(summary["2"]["outside_reverse"], [[15, 12]])
        self.assertEqual(summary["2"]["tree_all_masks_reverse"], [])
        rows = {(r["pair"], r["mask"], r["model"], r["direction"]): r for r in self.rows}
        self.assertEqual(int(rows["1", "window", "tree", "forward"]["alignments"]), 4368)
        self.assertEqual(int(rows["1", "window", "spacing", "forward"]["forced"]), 11)
        self.assertEqual(int(rows["1", "expanded", "spacing", "forward"]["forced"]), 0)
        self.assertEqual(int(rows["2", "window", "count", "forward"]["forced"]), 0)
        self.assertEqual(int(rows["2", "window", "pattern", "forward"]["forced"]), 0)
