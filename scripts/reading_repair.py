"""E11. Make three proposals from a visible set of pendants, then seal them."""
import argparse
from collections import Counter
from contextlib import closing
import csv
import hashlib
import io
import sqlite3

from build import DB
from inputs import DERIVED, ROOT, require

FORECAST = DERIVED / "reading_repair.csv"
DIGEST = ROOT / "experiments/E11-forecast.sha256"
METHODS = ("frequency", "arithmetic", "local", "paired", "reversed")
# Target -> partner. The two KH0192 windows are disjoint. Reverse KH0245 only.
BLOCKS = {
    "HP055": {586: 97},
    "Huacho": {469: 192, 470: 192},
    "Nazca": {49: 362, 591: 143},
    "Inkawasi": {503: 491, 504: 492, 514: 502},
    "Leymebamba": {242: 245},
    "UR053": {285: 284},
    "Ica": {137: 128},
    "Pachacamac": {456: 132},
}


def read(db, number, start=1, stop=None):
    rows = db.execute("""
        SELECT pos,termination,n_knots,zero_knots,raw_sum FROM cords
        WHERE kh=? AND level=1 AND pos>=? AND (? IS NULL OR pos<=?) ORDER BY pos
    """, (f"KH{number:04}", start, stop, stop)).fetchall()
    if not rows or len({row[0] for row in rows}) != len(rows):
        raise ValueError(f"Missing or repeated position in KH{number:04}")
    values = [None] * ((stop or rows[-1][0]) - start + 1)
    counts = Counter(gap=len(values) - len(rows))
    for pos, end, n, zeros, total in rows:
        if end in ("B", "C"):
            counts["broken_cut"] += 1
        elif not n:
            counts["no_knots"] += 1
        elif zeros:
            counts["zero_knot"] += 1
        elif total <= 0:
            counts["nonpositive"] += 1
        else:
            counts["eligible"] += 1
            if end in ("R", "U"):
                counts["eligible_" + end] += 1
            values[pos - start] = total
    return tuple(values), dict(counts)


def load(db):
    if db.execute("SELECT 1 FROM knots WHERE value IS NULL LIMIT 1").fetchone():
        raise ValueError("Unexpected null knot")
    blocks, inventory = {}, {}
    for name, pairs in BLOCKS.items():
        targets, partners = {}, {}
        for target, partner in pairs.items():
            span = {469: (128, 223), 470: (1, 104)}.get(target, ())
            seq, a = read(db, partner, *span)
            partners[target] = seq[::-1] if partner == 245 else seq
            targets[target], b = read(db, target)
            inventory[f"KH{partner:04}-KH{target:04}"] = {"partner": a, "target": b}
        if not any(any(seq) for seq in targets.values()):
            raise ValueError(f"No trials in {name}")
        blocks[name] = targets, partners
    return blocks, inventory


def challenges(targets):
    """Only displayed sequences leave this generator. No clean annotations."""
    yield targets.copy()
    for kh, seq in sorted(targets.items()):
        for i, value in enumerate(seq):
            if value is not None:
                for changed in (value - 1, value + 1):
                    if changed > 0:
                        yield {**targets, kh: seq[:i] + (changed,) + seq[i+1:]}


def balances(seq):
    """Change in adjacent equalities for every single ±1 edit in one pass."""
    changes = Counter()
    for i, total in enumerate(seq):
        if total is None:
            continue
        for step in (-1, 1):
            residual = total
            for length in range(1, 13):
                j = i + length * step
                if not 0 <= j < len(seq) or seq[j] is None:
                    break
                residual -= seq[j]
                if residual < -1:  # Further terms are strictly positive.
                    break
                if length < 2 or residual > 1:
                    continue
                for k in range(i, j + step, step):
                    if residual:
                        changes[k, -residual if k == i else residual] += 1
                    else:
                        changes[k, 1] -= 1
                        changes[k, -1] -= 1
    return changes


def index(seq):
    return (Counter(zip(seq, seq[1:])), Counter(zip(seq, seq[1:], seq[2:])))


def support(table, left, old, right, new, exclude=0):
    pairs, triples = table
    triple = sides = 0
    if left:
        sides += pairs[left, new] - pairs[left, old] + exclude
    if right:
        sides += pairs[new, right] - pairs[old, right] + exclude
    if left and right:
        triple = triples[left, new, right] - triples[left, old, right] + exclude
    return triple, sides


def candidates(seq, partner):
    """Score all locations with the same visible target and partner views."""
    freq, sums = Counter(seq), balances(seq)
    home, forward, backward = index(seq), index(partner), index(partner[::-1])
    for i, (left, v, right) in enumerate(zip((None,) + seq, seq, seq[1:] + (None,))):
        if v is None:
            continue
        for y in (v - 1, v + 1):
            if y <= 0:
                continue
            f = (freq[y] + 1) / freq[v]
            d = sums[i, y - v]
            t, local_sides = support(home, left, v, right, y, exclude=1)
            p, q = support(forward, left, v, right, y)
            r, s = support(backward, left, v, right, y)
            yield i + 1, v, y, {
                "frequency": (0, 0, f),
                "arithmetic": (d, 0, f),
                "local": (d + t, local_sides, f),
                "paired": (d + t + p, local_sides + q, f),
                "reversed": (d + t + r, local_sides + s, f),
            }


def predict(display, partners):
    ranked = {method: [] for method in METHODS}
    for kh, seq in display.items():
        for pos, v, y, scores in candidates(seq, partners[kh]):
            for method, (first, second, freq) in scores.items():
                if (first, second, freq) > (0, 0, 1):
                    ranked[method].append((-first, -second, -freq, kh, pos, y, v))
    for method, pool in ranked.items():
        seen = set()
        for a, b, f, kh, pos, y, v in sorted(pool):
            if (kh, pos) in seen:
                continue
            seen.add((kh, pos))
            yield method, len(seen), kh, pos, v, y, -a, -b, -f
            if len(seen) == 3:
                break
        for slot in range(len(seen) + 1, 4):
            yield method, slot, *("",) * 7


def forecast(blocks):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(("block", "trial", "method", "slot", "kh", "pos", "displayed",
                     "proposal", "first", "second", "ratio"))
    for name, (targets, partners) in blocks.items():
        for trial, displayed in enumerate(challenges(targets)):
            for row in predict(displayed, partners):
                writer.writerow((name, trial, *row))
    return stream.getvalue().encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["freeze", "score"])
    action = parser.parse_args().action
    require("S01")
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as db:
        blocks, inventory = load(db)
    data = forecast(blocks)
    digest = hashlib.sha256(data).hexdigest()
    if DIGEST.exists() and digest != DIGEST.read_text().strip():
        raise ValueError("Forecast differs from the committed digest")
    if action == "freeze":
        FORECAST.write_bytes(data)
        if not DIGEST.exists():
            DIGEST.write_text(digest + "\n", encoding="ascii", newline="\n")
        print("Forecast SHA-256", digest)
    else:
        if not DIGEST.exists() or FORECAST.read_bytes() != data:
            raise ValueError("Reproduce the sealed forecast before scoring")
        from score_repair import evaluate
        evaluate(blocks, inventory, data, digest)


if __name__ == "__main__":
    main()
