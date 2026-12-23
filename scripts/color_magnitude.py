"""E20. Freeze majority, layout and full-color forecasts outside each family."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
import json
import re
import sqlite3
from typing import NamedTuple

from inputs import DERIVED, RAW, ROOT, require

SITES = ("Ica", "Incahuasi", "Leymebamba", "Pachacamac")
DIGEST = ROOT / "experiments/E20-forecast.sha256"
PRIVATE = DERIVED / "e20-forecast.json"
LINKS = (("KH0478", "KH0479", "KH0480", "KH0481", "KH0482"), ("KH0132", "KH0456"))
CHECKS = (("KH0491", "KH0503"), ("KH0492", "KH0504"), ("KH0502", "KH0514"),
          ("KH0242", "KH0245"))


class Pendant(NamedTuple):
    kh: str
    cluster: int
    slot: int
    block: str
    series: str
    original: str
    site: str
    width: int
    code: str
    total: int


def families(db):
    """Link archives before eligibility, then audit aliases against the split."""
    groups = defaultdict(set)
    aliases = defaultdict(set)
    info = {}
    for kh, site, archive, museum, number, current, original in db.execute("""
            SELECT okr_num, provenance, archive_num, museum_name, museum_num,
                   investigator_num, orig_inv_num FROM khipu_main"""):
        if site not in SITES:
            continue
        series = current[:2].upper()
        info[kh] = site, series, (original or current)[:2].upper()
        if site == "Leymebamba":
            archive = 100
        key = archive or (site, series if site == "Incahuasi" else museum.strip())
        groups[key].add(kh)
        # Include multiple MSP and RN identifiers and VA fragment suffixes.
        for name in (current, original):
            for alias in re.findall(r"[A-Z]{2}\d+", (name or "").upper()):
                aliases[alias].add(kh)
        for part in re.split(r"/(?=RN)", number.upper()):
            accession = re.sub(r"[^A-Z0-9]", "", part)
            accession = re.sub(r"^VA|[A-Z]+$", "", accession)
            if re.search(r"\d", accession):
                aliases["id:" + accession].add(kh)

    blocks = list(groups.values())
    for linked in LINKS:
        touched = [b for b in blocks if b.intersection(linked)]
        blocks = [b for b in blocks if b not in touched] + [set.union(*touched)]
    owner = {kh: min(block) for block in blocks for kh in block}
    for linked in (*LINKS, *CHECKS, *aliases.values()):
        if len({owner[kh] for kh in linked}) != 1:
            raise ValueError("Related records cross folds")
    return {kh: (*meta, owner[kh]) for kh, meta in info.items()}


def exclusions(n, code, end, total, unknown, zeros):
    """Each dimension contributes at most one marginal reason."""
    if not n:
        yield "missing_color"
    elif n != 1:
        yield "multiple_colors"
    elif not code:
        yield "blank_color"
    elif "?" in code or "PK" in re.findall("[A-Za-z0-9]+", code):
        yield "unknown_color"
    elif code == "-":
        yield "disputed_color"

    if end != "K":
        yield {"B": "broken", "C": "cut"}.get(end, "other_end" if end else "missing_end")

    if unknown is None:
        yield "no_knot"
    elif unknown:
        yield "unknown_or_negative"
    elif total == 0:
        yield "zero_sum"
    elif zeros:
        yield "mixed_zero"


def load(db):
    info = families(db)
    if db.execute("SELECT count(*) != count(DISTINCT cord_id) FROM cord").fetchone()[0]:
        raise ValueError("Expected unique cord IDs")
    groups = defaultdict(list)
    for kh, g, *row in db.execute("""
        WITH codes AS (
            SELECT khipu_id, cord_id, count(*) n, max(full_color) code
            FROM ascher_cord_color WHERE pcord_flag=0 GROUP BY khipu_id, cord_id
        ), totals AS (
            SELECT cord_id, sum(knot_value_type) val, sum(knot_value_type=0) zeros,
                   sum(knot_value_type IS NULL OR knot_value_type < 0) bad
            FROM knot GROUP BY cord_id
        )
        SELECT okr_num, cluster_id, cluster_ordinal, n, code, termination, val, bad, zeros
        FROM cord JOIN khipu_main USING(khipu_id)
        LEFT JOIN codes USING(khipu_id,cord_id) LEFT JOIN totals USING(cord_id)
        WHERE cord_level=1 ORDER BY okr_num, cluster_id, cluster_ordinal"""):
        if kh in info:
            groups[kh, g].append(row)

    sample = []
    excluded, marginal = Counter(), Counter()
    for (kh, g), rows in groups.items():
        site, series, original, block = info[kh]
        layout = []
        if not g or g < 0:
            layout.append("unknown_group")
        elif [row[0] for row in rows] != list(range(1, len(rows) + 1)):
            layout.append("irregular_slots")
        for slot, n, code, end, total, bad, zeros in rows:
            code = (code or "").strip()
            reasons = layout + list(exclusions(n, code, end, total, bad, zeros))
            if reasons:
                excluded[reasons[0]] += 1
                marginal.update(reasons)
            else:
                sample.append(Pendant(kh, g, slot, block, series, original, site, len(rows), code, total))
    coverage = dict(records=len(info), pendants=sum(map(len, groups.values())),
                    excluded=excluded, marginal=marginal)
    return sample, coverage


def fit(training):
    votes = defaultdict(Counter)
    for features, target in training:
        for key in ((), features[:1], features[:3], features):
            votes[key][target] += 1
    return {key: min(c, key=lambda k: (-c[k], k)) for key, c in votes.items()}


def predict(model, features):
    site, cell = features[:1], features[:3]
    majority = model.get(())
    layout = model.get(cell, model.get(site, majority))
    return (majority, layout, model.get(features, layout),
            site not in model, cell not in model, features not in model)


def forecast(rows, codes):
    features = [(r.site, r.width, r.slot, code) for r, code in zip(rows, codes, strict=True)]
    folds = defaultdict(list)
    for i, row in enumerate(rows):
        folds[row.block].append(i)
    out = [None] * len(rows)
    for held, positions in folds.items():
        model = fit((features[i], int(r.total >= 10) + int(r.total >= 100))
                    for i, r in enumerate(rows) if r.block != held)
        for i in positions:
            out[i] = (*rows[i][:4], *predict(model, features[i]))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["freeze", "score"])
    action = parser.parse_args().action
    require("S01")
    with closing(sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as db:
        rows, coverage = load(db)
    if (coverage["records"] != 213 or {r.site for r in rows} != set(SITES)
            or len({r.block for r in rows}) < 2):
        raise ValueError("Insufficient E20 coverage")
    predictions = forecast(rows, [r.code for r in rows])
    data = json.dumps(predictions, separators=(",", ":")).encode()
    digest = sha256(data).hexdigest()
    if DIGEST.exists() and digest != DIGEST.read_text().strip():
        raise ValueError("Predictions differ from E20 seal")
    if action == "freeze":
        DERIVED.mkdir(parents=True, exist_ok=True)
        PRIVATE.write_bytes(data)
        if not DIGEST.exists():
            DIGEST.write_text(digest + "\n", encoding="ascii", newline="\n")
        print("E20 forecast SHA-256", digest)
    else:
        if not DIGEST.exists() or PRIVATE.read_bytes() != data:
            raise ValueError("Reproduce the frozen forecast before scoring")
        from score_color_magnitude import score
        score(rows, coverage, predictions, digest)


if __name__ == "__main__":
    main()
