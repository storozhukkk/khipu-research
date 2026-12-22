"""Recompute E02 from the original S01 tables, then compare the aggregate report."""

import hashlib
import json
import math
import re
import sqlite3
from collections import defaultdict
from contextlib import closing
from fractions import Fraction
from pathlib import Path
from typing import NamedTuple


ROOT = Path(__file__).resolve().parents[1]
# KH suffixes and expected numeric support from E02-plan.md.
SAMPLE = [
    (97, 586, "HP055", 58, 58),
    (192, 470, "Huacho", 32, 34),
    (192, 469, "Huacho", 12, 13),
    (362, 49, "Nazca", 10, 7),
    (491, 503, "Inkawasi", 20, 18),
    (502, 514, "Inkawasi", 6, 7),
    (492, 504, "Inkawasi", 6, 8),
    (245, 242, "Leymebamba", 29, 21),
]
SCREENED_OUT = [(284, 285), (128, 137), (132, 456), (143, 591)]
BASELINES = ("frequency", "position", "cyclic", "identity")


class Pendant(NamedTuple):
    pos: int
    group: int
    slot: int
    value: int | None
    code: str | None


def pendants(db, number):
    # Aggregate each one-to-many relation before joining, retaining gap positions.
    sql = """
        WITH p AS (
            SELECT c.khipu_id, c.cord_id, c.cord_ordinal, c.cluster_id,
                   c.cluster_ordinal, c.termination,
                   CASE WHEN count(k.knot_id) = count(k.knot_value_type)
                         AND sum(k.knot_value_type = 0) = 0
                         AND sum(k.knot_value_type) > 0
                        THEN sum(k.knot_value_type) END AS total
            FROM khipu_main m JOIN cord c USING (khipu_id)
            LEFT JOIN knot k USING (cord_id)
            WHERE m.okr_num = ? AND c.cord_level = 1
            GROUP BY c.khipu_id, c.cord_id
        ), colors AS (
            SELECT khipu_id, cord_id, max(full_color) AS code
            FROM p JOIN ascher_cord_color USING (khipu_id, cord_id)
            WHERE pcord_flag = 0
            GROUP BY khipu_id, cord_id HAVING count(*) = 1
        )
        SELECT cord_ordinal, cluster_id, cluster_ordinal, total, termination, code
        FROM p LEFT JOIN colors USING (khipu_id, cord_id)
        ORDER BY cord_ordinal
    """
    rows = []
    palettes = defaultdict(set)
    for pos, group, slot, value, end, raw in db.execute(sql, (f"KH{number:04d}",)):
        code = (raw or "").strip()
        if end in ("B", "C"):
            value, code = None, ""
        if code and not re.search(r"\?|\bPK\b", code):
            palettes[group].add(code)
        else:
            code = None
        rows.append(Pendant(pos, group, slot, value, code))
    if not rows or len({x.pos for x in rows}) != len(rows):
        raise ValueError(f"Missing or ambiguous positions for KH{number:04d}")
    return [x if len(palettes[x.group]) >= 2 else x._replace(code=None) for x in rows]


def alignment(db, a, b):
    left, right = pendants(db, a), pendants(db, b)
    if a == 192:
        lo, hi = (1, 104) if b == 470 else (128, 223)
        left = [x for x in left if lo <= x.pos <= hi]
    if b == 242:
        right.reverse()

    # Carry the winning sequence forward in two rolling rows. First tie wins.
    zero = (0, ())
    previous = [zero] * (len(right) + 1)
    best = zero
    for x in left:
        current = [zero]
        for j, y in enumerate(right, 1):
            options = [zero]
            if x.value and x.value == y.value:
                score, path = previous[j - 1]
                options.append((score + 3, path + ((x, y),)))
            for score, path in (previous[j], current[-1]):
                options.append((score - 1, path))
            winner = max(options, key=lambda item: item[0])
            current.append(winner)
            if winner[0] > best[0]:
                best = winner
        previous = current

    matches = best[1]
    groups = [y.group for _, y in matches]
    cuts = [i for i in range(1, len(groups)) if groups[i - 1] != groups[i]]
    split = min(cuts, key=lambda i: abs(2 * i - len(matches)), default=0)
    if set(groups[:split]).intersection(groups[split:]):
        raise ValueError(f"Target cluster crosses split for {a}, {b}")
    return matches[:split], matches[split:]


def mode(values, fallback=None):
    return min(set(values), key=lambda v: (-values.count(v), v), default=fallback)


def recount(train, test):
    examples = [(x, y) for x, y in train if x.code and y.code]
    targets = [y.code for _, y in examples]
    eligible = [(i, x, y) for i, (x, y) in enumerate(test) if x.code and y.code]
    hits = dict.fromkeys((*BASELINES, "dictionary"), 0)
    if not examples:
        return len(eligible), hits

    def lag_error(p):
        errors = sum(a != b for a, b in zip(targets, targets[p:]))
        return Fraction(errors, len(targets) - p)

    periods = range(1, min(12, len(targets) // 2) + 1)
    period = min(periods, key=lag_error, default=1)
    frequency = mode(targets)
    for i, x, y in eligible:
        position = mode([t.code for _, t in examples if t.slot == y.slot], frequency)
        mapped = mode([t.code for s, t in examples if s.code == x.code], position)
        hits["frequency"] += frequency == y.code
        hits["position"] += position == y.code
        hits["cyclic"] += targets[i % period - period] == y.code
        hits["identity"] += x.code == y.code
        hits["dictionary"] += mapped == y.code
    return len(eligible), hits


def calculate(db):
    for a, b in SCREENED_OUT:
        if min(map(len, alignment(db, a, b))) >= 5:
            raise ValueError(f"Excluded pair passes numeric screen: {a}, {b}")
    results = {}
    families = defaultdict(list)
    seen = set()
    for a, b, family, n, m in SAMPLE:
        pair = f"KH{a:04d}-KH{b:04d}"
        train, test = alignment(db, a, b)
        if (len(train), len(test)) != (n, m):
            raise ValueError(f"{pair}: expected split {n}/{m}, got {len(train)}/{len(test)}")
        digest = hashlib.sha256()
        for x, y in train + test:
            if (a, x.pos) in seen or (b, y.pos) in seen:
                raise ValueError(f"{pair}: reused position")
            seen.update(((a, x.pos), (b, y.pos)))
            digest.update(f"{x.pos},{y.pos}\n".encode("ascii"))
        eligible, hits = recount(train, test)
        results[pair] = dict(train_matches=n, test_matches=m, alignment_sha256=digest.hexdigest(),
                             eligible=eligible, hits=hits)
        if eligible:
            families[family].append((eligible, hits))

    # Minimum mean paired contrast = gain over the best global baseline.
    def contrast(rows, baseline):
        difference = sum(h["dictionary"] - h[baseline] for _, h in rows)
        return Fraction(difference, sum(count for count, _ in rows))

    if not families:
        raise ValueError("No scorable family")
    gain = min(sum(contrast(rows, b) for rows in families.values()) for b in BASELINES)
    return results, gain / len(families)


def main():
    manifest = json.loads((ROOT / "data/manifest.json").read_text(encoding="utf8"))
    source, = (s for s in manifest if s["source"] == "S01")
    path = ROOT / "data/raw" / source["name"]
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != source["sha256"]:
            raise ValueError("S01 checksum mismatch")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        results, gain = calculate(db)
    report = json.loads((ROOT / "reports/color_transfer.json").read_text(encoding="utf8"))
    if report["pairs"].keys() != results.keys():
        raise ValueError("Unexpected E02 sample")
    for pair, checks in results.items():
        for field, expected in checks.items():
            actual = report["pairs"][pair][field]
            if actual != expected:
                raise ValueError(f"{pair} {field}: report {actual}, S01 {expected}")
    if not math.isclose(report["gain"], float(gain), rel_tol=0, abs_tol=1e-12):
        raise ValueError(f"Gain: report {report['gain']}, S01 {gain}")
    print(f"Verified {len(results)} alignments, eligible counts and five hit counts per pair.")
    print(f"Family mean gain over the best baseline: {gain} ({float(gain):+.6%}).")


if __name__ == "__main__":
    main()
