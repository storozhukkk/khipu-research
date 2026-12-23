"""E21. Seal recurrent full-code sequences in other families before comparison."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
import json
import sqlite3
from typing import NamedTuple

from inputs import DERIVED, RAW, ROOT, require
from next_color_transfer import FAMILY
from previous_color import SITES, load

DIGEST = ROOT / "experiments/E21-forecast.sha256"
LOCAL = DERIVED / "e21-forecast.json"
LENGTHS = (2, 3, 4, 5)


class Matrix(NamedTuple):
    kh: str
    family: str
    site: str
    rows: tuple


def sample(db):
    records, groups, coverage = load(db)
    matrices = []
    for (record, width), batch in groups.items():
        site, kh = records[record]
        rows = tuple(batch[g] for g in sorted(batch))
        matrices.append(Matrix(kh, FAMILY.get(kh, kh), site, rows))
    matrix_ids = {m.kh for m in matrices}
    shape = (len(matrix_ids), len({m.family for m in matrices}), sum(len(m.rows) for m in matrices),
             sum(len(row) - 1 for m in matrices for row in m.rows))
    if (shape != (79, 27, 662, 3159) or {m.site for m in matrices} != set(SITES)
            or not FAMILY.keys() <= matrix_ids):
        raise ValueError("Unexpected E05 sample or E19 families")
    return sorted(matrices, key=lambda m: (m.kh, len(m.rows[0]))), coverage


def windows(row, size):
    for i in range(len(row) - size + 1):
        yield row[i:i + size]


def vocabulary(matrices):
    """Aggregate types once per family, including types seen across sites."""
    found = defaultdict(set)
    for m in matrices:
        family = found[m.family]
        for row in m.rows:
            for n in LENGTHS:
                family.update(windows(row, n))
    return found


def support(types, held):
    votes = Counter()
    for family, words in types.items():
        if family not in held:
            votes.update(words)
    return sorted(word for word, n in votes.items() if n >= 2)


def forecasts(matrices):
    types = vocabulary(matrices)
    return {
        "family": {f: support(types, {f}) for f in types},
        "site": {s: support(types, {m.family for m in matrices if m.site == s}) for s in SITES},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["freeze", "score"])
    action = parser.parse_args().action
    require("S01")
    with closing(sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as db:
        matrices, coverage = sample(db)
    predictions = forecasts(matrices)
    data = json.dumps(predictions, sort_keys=True, separators=(",", ":")).encode()
    digest = sha256(data).hexdigest()
    if DIGEST.exists() and digest != DIGEST.read_text().strip():
        raise ValueError("Prediction sets differ from E21 seal")
    if action == "freeze":
        DERIVED.mkdir(parents=True, exist_ok=True)
        LOCAL.write_bytes(data)
        if not DIGEST.exists():
            DIGEST.write_text(digest + "\n", encoding="ascii", newline="\n")
        print("E21 forecast SHA-256", digest)
    else:
        if not DIGEST.exists() or LOCAL.read_bytes() != data:
            raise ValueError("Reproduce the frozen E21 predictions before scoring")
        from score_color_sequences import score
        score(matrices, coverage, predictions, digest)


if __name__ == "__main__":
    main()
