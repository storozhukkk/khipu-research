"""E18. Forecast one pendant at a time in groups held out of training."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
from itertools import pairwise
import json
import sqlite3

from color_order import exclusion
from inputs import DERIVED, RAW, ROOT, require

DIGEST = ROOT / "experiments/E18-forecast.sha256"
FORECAST = DERIVED / "e18-forecast.json"
SITES = ("Ica", "Incahuasi", "Leymebamba", "Pachacamac")
METHODS = ("frequency", "slot", "copy", "transition", "combined")


def load(db):
    """Apply E05's exclusion sequence, retaining cluster IDs for the forecast key."""
    records = {k: (site, kh) for k, site, kh in db.execute(
        "SELECT khipu_id, provenance, okr_num FROM khipu_main") if site in SITES}
    clusters = defaultdict(list)
    for k, g, slot, end, n, code in db.execute("""
        SELECT c.khipu_id, c.cluster_id, c.cluster_ordinal, c.termination, a.n, a.code
        FROM cord c LEFT JOIN (
            SELECT khipu_id, cord_id, count(*) n, max(full_color) code
            FROM ascher_cord_color WHERE pcord_flag=0 GROUP BY khipu_id, cord_id
        ) a USING(khipu_id, cord_id)
        WHERE c.cord_level=1 ORDER BY c.cluster_ordinal"""):
        if k in records:
            clusters[k, g].append((slot, end, n, (code or "").strip()))

    blocks = defaultdict(dict)
    excluded = Counter()
    for (k, g), rows in clusters.items():
        reason = exclusion(g, rows)
        if reason:
            excluded[reason] += 1
        else:
            blocks[k, len(rows)][g] = tuple(r[3] for r in rows)
    sample = {key: groups for key, groups in blocks.items() if len(groups) > 1}
    excluded["size_seen_once"] = len(blocks) - len(sample)
    return records, sample, dict(records=len(records), groups=len(clusters), excluded=excluded)


def mode(counts):
    return min(counts, key=lambda code: (-counts[code], code))


def fit(training):
    """Index training targets by slot and predecessor, jointly and separately."""
    votes = defaultdict(Counter)
    for group in training:
        for slot, (prev, target) in enumerate(pairwise(group), 2):
            for key in ((None, None), (slot, None), (None, prev), (slot, prev)):
                votes[key][target] += 1
    return {key: mode(counts) for key, counts in votes.items()}


def predict(model, slot, prev):
    frequency, position = model[None, None], model[slot, None]
    return (frequency, position, prev,
            model.get((None, prev), frequency), model.get((slot, prev), position),
            (None, prev) not in model, (slot, prev) not in model)


def forecast(sample):
    rows = []
    for (record, _), groups in sample.items():
        for held, codes in groups.items():
            model = fit(group for g, group in groups.items() if g != held)
            for slot, prev in enumerate(codes[:-1], 2):
                rows.append((record, held, slot, *predict(model, slot, prev)))
    return sorted(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["freeze", "score"])
    action = parser.parse_args().action
    require("S01")
    with closing(sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as db:
        records, sample, coverage = load(db)
    rows = forecast(sample)
    if (len({k for k, _ in sample}), sum(map(len, sample.values())), len(rows),
            {records[k][0] for k, _ in sample}) != (79, 662, 3159, set(SITES)):
        raise ValueError("Unexpected E05 coverage")
    data = json.dumps(rows, separators=(",", ":")).encode()
    digest = sha256(data).hexdigest()
    if DIGEST.exists() and digest != DIGEST.read_text().strip():
        raise ValueError("Predictions differ from the registered forecast")
    if action == "freeze":
        DERIVED.mkdir(parents=True, exist_ok=True)
        FORECAST.write_bytes(data)
        if not DIGEST.exists():
            DIGEST.write_text(digest + "\n", encoding="ascii", newline="\n")
        print("E18 forecast SHA-256", digest)
    else:
        if not DIGEST.exists() or FORECAST.read_bytes() != data:
            raise ValueError("Reproduce the frozen forecast before scoring")
        from score_previous_color import score
        score(records, sample, coverage, rows, digest)


if __name__ == "__main__":
    main()
