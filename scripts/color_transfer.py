"""E02. Freeze predictions from numeric alignments before reading later B colors."""
import argparse
import csv
import hashlib
import io
import re
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from dataclasses import dataclass
from fractions import Fraction

from build import DB
from inputs import DERIVED, ROOT, require

FORECAST = DERIVED / "color_forecast.csv"
DIGEST = ROOT / "reports/color_forecast.sha256"
METHODS = ("frequency", "position", "cyclic", "identity", "dictionary")
# A, B, archive block, expected matches before and after the split.
# None denotes a split that failed the five-per-side threshold in the pilot.
SAMPLE = [
    (97, 586, "HP055", (58, 58)),
    (192, 470, "Huacho", (32, 34)),
    (192, 469, "Huacho", (12, 13)),
    (362, 49, "Nazca", (10, 7)),
    (491, 503, "Inkawasi", (20, 18)),
    (502, 514, "Inkawasi", (6, 7)),
    (492, 504, "Inkawasi", (6, 8)),
    (245, 242, "Leymebamba", (29, 21)),
    (284, 285, "UR053", None),
    (128, 137, "Ica", None),
    (132, 456, "Pachacamac", None),
    (143, 591, "Nazca", None),
]


@dataclass(frozen=True)
class Cord:
    id: int
    pos: int
    group: int
    slot: int
    end: str | None
    value: int | None
    reason: str


def pendants(db, kh):
    result = []
    for cid, pos, group, slot, end, n, zeros, total in db.execute("""
        SELECT cord_id,pos,cluster_id,cluster_ordinal,termination,n_knots,zero_knots,raw_sum
        FROM cords WHERE kh=? AND level=1 ORDER BY pos""", (kh,)):
        if end in ("B", "C"):
            reason = "broken_or_cut"
        elif not n:
            reason = "no_knot"
        elif zeros:
            reason = "zero_knot"
        elif total is None or total <= 0:
            reason = "other_nonpositive"
        else:
            reason = "positive"
        result.append(Cord(cid, pos, group, slot, end,
                           total if reason == "positive" else None, reason))
    if not result or len({c.pos for c in result}) != len(result):
        raise ValueError(f"Missing object or duplicate ordinal: {kh}")
    return result


def align(a, b):
    """Local match +3, gaps -1. First maximum and explicit traceback tie order."""
    scores = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    peak = x = y = 0
    for i, left in enumerate(a, 1):
        for j, right in enumerate(b, 1):
            match = left.value is not None and left.value == right.value
            diag = scores[i-1][j-1] + 3 if match else 0
            score = max(0, diag, scores[i-1][j] - 1, scores[i][j-1] - 1)
            scores[i][j] = score
            if score > peak:
                peak, x, y = score, i, j
    pairs = []
    while scores[x][y]:
        left, right = a[x-1], b[y-1]
        if (left.value is not None and left.value == right.value
                and scores[x][y] == scores[x-1][y-1] + 3):
            pairs.append((left, right))
            x -= 1
            y -= 1
        elif scores[x][y] == scores[x-1][y] - 1:
            x -= 1
        else:
            y -= 1
    return pairs[::-1]


def split(pairs):
    cuts = [i for i in range(1, len(pairs)) if pairs[i-1][1].group != pairs[i][1].group]
    if not cuts:
        return 0
    i = min(cuts, key=lambda k: abs(2*k - len(pairs)))
    if {b.group for _, b in pairs[:i]} & {b.group for _, b in pairs[i:]}:
        raise ValueError("Target cluster straddles split")
    return i


def colors(db, kh, groups):
    """Only retrieve labels for specified groups. Keep ambiguous codes separate."""
    values = defaultdict(list)
    marks = ",".join("?" for _ in groups)
    for cid, group, end, raw in db.execute(f"""
        SELECT c.cord_id,c.cluster_id,c.termination,t.full_color
        FROM cords c LEFT JOIN colors t USING(khipu_id,cord_id)
        WHERE c.kh=? AND c.level=1 AND c.cluster_id IN ({marks})""", (kh, *sorted(groups))):
        values[cid, group, end].append((raw or "").strip())
    codes, reasons, palettes = {}, {}, defaultdict(set)
    for (cid, group, end), rows in values.items():
        code = rows[0]
        if len(rows) != 1:
            reasons[cid] = "multiple"
        elif not code:
            reasons[cid] = "absent_or_blank"
        elif "?" in code or "PK" in re.findall("[A-Za-z0-9]+", code):
            reasons[cid] = "unknown"
        elif end not in ("B", "C"):
            codes[cid] = code
            palettes[group].add(code)
    for cid, group, _ in values:
        if cid in codes and len(palettes[group]) < 2:
            reasons[cid] = "no_diversity"
    return codes, reasons


@dataclass
class Sample:
    name: str
    family: str
    pairs: list
    cut: int
    source: list
    train: list
    flags: list


def prepare(db):
    if db.execute("SELECT 1 FROM knots WHERE value IS NULL LIMIT 1").fetchone():
        raise ValueError("Unexpected unknown knot in this snapshot")
    samples, excluded, used = [], {}, set()
    for a, b, family, expected in SAMPLE:
        first, second = f"KH{a:04}", f"KH{b:04}"
        name = f"{first}-{second}"
        left, right = pendants(db, first), pendants(db, second)
        if a == 192:
            lo, hi = (1, 104) if b == 470 else (128, 223)
            left = [c for c in left if lo <= c.pos <= hi]
        if b == 242:
            right.reverse()
        pairs = align(left, right)
        cut = split(pairs)
        support = (cut, len(pairs) - cut)
        if (support if min(support) >= 5 else None) != expected:
            raise ValueError(f"{name}: unexpected support {support}")
        if not expected:
            excluded[name] = support
            continue
        ids = {c.id for pair in pairs for c in pair}
        if ids & used or len(ids) != len(pairs)*2:
            raise ValueError(f"{name}: repeated matched cords")
        used.update(ids)
        ax, af = colors(db, first, {x.group for x, _ in pairs})
        by, bf = colors(db, second, {y.group for _, y in pairs[:cut]})
        source = [ax[x.id] if x.id not in af else None for x, _ in pairs]
        train = [by[y.id] if y.id not in bf else None for _, y in pairs[:cut]]
        flags = [af.get(x.id, "") for x, _ in pairs]
        samples.append(Sample(name, family, pairs, cut, source, train, flags))
    return samples, excluded


def mode(seq):
    counts = Counter(seq)
    return min(counts, key=lambda x: (-counts[x], x))


def period(seq):
    if len(seq) == 1:
        return 1

    def error(p):
        return Fraction(sum(x != y for x, y in zip(seq, seq[p:])), len(seq) - p)

    return min(range(1, min(12, len(seq)//2) + 1), key=error)


def predict(sample, source):
    """Return rows in numeric test order, without consulting test labels."""
    targets, slots, mapping = [], defaultdict(list), defaultdict(list)
    for x, y, (_, cord) in zip(source, sample.train, sample.pairs):
        if x and y:
            targets.append(y)
            slots[cord.slot].append(y)
            mapping[x].append(y)
    if targets:
        freq = mode(targets)
        by_slot = {k: mode(v) for k, v in slots.items()}
        by_color = {k: mode(v) for k, v in mapping.items()}
        cycle = targets[-period(targets):]
    predictions = []
    for i, (_, b) in enumerate(sample.pairs[sample.cut:]):
        x = source[sample.cut+i]
        if not x or not targets:
            predictions.append(("",) * len(METHODS) + ("abstain",))
            continue
        position = by_slot.get(b.slot, freq)
        predictions.append((freq, position, cycle[i % len(cycle)], x,
                            by_color.get(x, position), "mapped" if x in by_color else "fallback"))
    return predictions


def forecast(samples):
    buf = io.StringIO()
    out = csv.writer(buf, lineterminator="\n")
    out.writerow(("pair", "a_pos", "b_pos", "a_exclusion", *METHODS, "rule"))
    for s in samples:
        rows = predict(s, s.source)
        for i, row in enumerate(rows, s.cut):
            a, b = s.pairs[i]
            out.writerow((s.name, a.pos, b.pos, s.flags[i], *row))
    return buf.getvalue().encode("utf8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["freeze", "score"])
    args = parser.parse_args()
    require("S01")
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as db:
        samples, excluded = prepare(db)
        data = forecast(samples)
        digest = hashlib.sha256(data).hexdigest()
        if args.action == "freeze":
            if DIGEST.exists() and digest != DIGEST.read_text().strip():
                raise ValueError("Forecast differs from the committed digest")
            FORECAST.write_bytes(data)
            if not DIGEST.exists():
                DIGEST.write_text(digest + "\n", encoding="ascii", newline="\n")
            print(sum(len(s.pairs) - s.cut for s in samples), "test rows, SHA-256", digest)
        else:
            if digest != DIGEST.read_text().strip() or FORECAST.read_bytes() != data:
                raise ValueError("Reproduce the sealed forecast before opening answers")
            from score_colors import evaluate
            evaluate(db, samples, excluded, digest)


if __name__ == "__main__":
    main()
