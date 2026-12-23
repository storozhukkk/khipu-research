"""E23. Predict a direct recorded subsidiary using only the parent's profile."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from functools import lru_cache
from hashlib import sha256
import json
import re
import sqlite3
from typing import NamedTuple

from inputs import DERIVED, RAW, ROOT, require

DIGEST = ROOT / "experiments/E23-forecast.sha256"
PRIVATE = DERIVED / "e23-forecast.json"
METHODS = ("majority", "width", "slot", "P", "C", "T", "A", "PC", "CTA", "PTA", "PCA", "PCT", "PCTA")
LINKS = ((473, 121), (97, 586), (192, 470, 469), (362, 49, 143, 591),
         (491, 503, 502, 514, 492, 504), (245, 242), (284, 285),
         (128, 137), (132, 456), (258, 237))


class Row(NamedTuple):
    kh: str
    cord: int
    block: str
    site: str
    current: str
    original: str
    size: int
    damaged: bool
    width: int
    slot: int
    color: str
    twist: str
    attachment: str
    child: int


def collection(name):
    name = name.strip().lower()
    for part in ("berlin", "incahu", "incahausi", "inahuasi", "goteborg", "quai branly",
                 "museo nac", "pueblo libre", "de ica", "ica museum", "banco central",
                 "soldi", "lowie", "hearst"):
        if part in name:
            return {"incahausi": "incahu", "inahuasi": "incahu", "pueblo libre": "museo nac",
                    "ica museum": "de ica", "hearst": "lowie"}.get(part, part)
    return name


def families(db):
    keys = defaultdict(set)
    info = {}
    for kh, archive, museum, num, current, original, site in db.execute("""
            SELECT okr_num,archive_num,museum_name,museum_num,investigator_num,orig_inv_num,
                   provenance FROM khipu_main"""):
        site = (site or "").strip()
        if not site or site.lower() == "unknown":
            site = "Unknown"
        info[kh] = site, current[:2].upper(), (original or current)[:2].upper()
        place = collection(museum)
        keys[archive or (place, site)].add(kh)
        for tag in re.findall("[A-Z]{2}[0-9]+", (current + " " + (original or "")).upper()):
            keys["alias", tag].add(kh)
        for part in re.split("/(?=RN)", (num or "").upper()):
            token = re.sub("^VA|[A-Z]+$", "", re.sub("[^0-9A-Z]", "", part))
            if re.search("[0-9]", token):
                scope = place if token.isdigit() and len(token) < 4 else ""
                keys["accession", scope, token].add(kh)

    groups = list(keys.values()) + [{f"KH{n:04d}" for n in g} for g in LINKS]
    groups.extend(map(set, db.execute("""
        SELECT a.okr_num,b.okr_num FROM primary_cord p JOIN khipu_main a USING(khipu_id)
        JOIN khipu_main b ON b.khipu_id=p.attached_to_id WHERE p.attached_to_id>0""")))
    blocks = {k: k for k in info}
    for group in groups:
        related = {blocks[k] for k in group}
        if len(related) > 1:
            first = min(related)
            blocks = {k: first if b in related else b for k, b in blocks.items()}
    banned = defaultdict(set)
    for kh, (site, _, _) in info.items():
        banned[site].add(blocks[kh])
    return info, blocks, banned


def links(db):
    counts, invalid = Counter(), Counter()
    for record, parent, resolved in db.execute("""
        SELECT s.khipu_id,s.pendant_from,p.cord_id FROM cord s
        LEFT JOIN cord p ON p.khipu_id=s.khipu_id AND p.cord_id=s.pendant_from AND p.cord_level=1
        WHERE s.cord_level=2"""):
        if resolved is None:
            invalid[record] += 1
        else:
            counts[record, parent] += 1
    return counts, invalid


def color_error(number, color):
    if not number:
        return "missing_color"
    if number != 1:
        return "multiple_colors"
    if not color:
        return "blank_color"
    if color == "-":
        return "disputed_color"
    if "?" in color or "PK" in re.findall("[a-zA-Z0-9]+", color):
        return "unknown_color"


def extract(db):
    info, blocks, banned = families(db)
    counts, invalid = links(db)
    groups, sizes = defaultdict(list), Counter()
    for kh, kid, g, *row in db.execute("""
        WITH colors AS (
            SELECT khipu_id,cord_id,count(*) n,max(full_color) code
            FROM ascher_cord_color WHERE pcord_flag=0 GROUP BY khipu_id,cord_id)
        SELECT okr_num,khipu_id,cluster_id,cluster_ordinal,cord_id,twist,attachment_type,
               termination,n,code FROM cord JOIN khipu_main USING(khipu_id)
        LEFT JOIN colors USING(khipu_id,cord_id)
        WHERE cord_level=1 ORDER BY cluster_ordinal"""):
        groups[kh, kid, g].append(row)
        sizes[kh] += 1
    sample, excluded, marginal = [], Counter(), Counter()
    raw = {k: Counter() for k in ("twist", "attachment", "end")}
    for (kh, kid, group), rows in groups.items():
        width = len(rows)
        regular = group and group > 0 and [r[0] for r in rows] == list(range(1, width + 1))
        for slot, cord, twist, attach, end, n, color in rows:
            for name, value in zip(raw, (twist, attach, end), strict=True):
                raw[name][value if value else "blank" if value == "" else "null"] += 1
            color = (color or "").strip()
            reasons = [k for k in (
                "duplicate" if kh == "KH0473" else None, "unclear_parent" if kid in invalid else None,
                "irregular_layout" if not regular else None, color_error(n, color),
                "missing_twist" if twist not in ("S", "Z") else None,
                "missing_attachment" if attach not in ("R", "V") else None) if k]
            if reasons:
                excluded[reasons[0]] += 1
                marginal.update(reasons)
            else:
                sample.append(Row(kh, cord, blocks[kh], *info[kh], sizes[kh], end in ("B", "C"),
                                  width, slot, color, twist, attach, int(counts[kid, cord] > 0)))
    coverage = dict(records=len(info), records_with_pendants=len(sizes), pendants=sizes.total(),
                    blocks=len(set(blocks.values())), unresolved_links=invalid.total(),
                    affected_records=len(invalid), resolved_links=counts.total(),
                    excluded=excluded, marginal=marginal, raw=raw)
    return sorted(sample), coverage, banned


def features(row):
    return (row.width, row.slot, (row.width, row.slot), row.color, row.twist, row.attachment)


def vote(hits, size, positive, total):
    if size < 10:
        return 0
    diff = hits * total - positive * size
    return (diff > 0) - (diff < 0)


@lru_cache(maxsize=2048)
def decide(majority, width, slot, p, c, t, a):
    return (majority, width > 0, slot > 0, p > 0, c > 0, t > 0, a > 0, p + c > 0,
            c + t + a > 0, p + t + a > 0, p + c + a > 0, p + c + t > 0, p + c + t + a > 0)


def fit(training):
    cells = [defaultdict(lambda: [0, 0]) for _ in range(6)]
    total = positive = 0
    for attrs, label in training:
        total += 1
        positive += label
        for col, value in zip(cells, attrs, strict=True):
            cell = col[value]
            cell[0] += label
            cell[1] += 1
    if not total:
        return None
    return (positive * 2 > total,
            [{k: vote(h, n, positive, total) for k, (h, n) in col.items()} for col in cells])


def predict(model, attrs):
    if model is None:
        return (None,) * len(METHODS)
    majority, cols = model
    return decide(majority, *(col.get(key, 0) for col, key in zip(cols, attrs, strict=True)))


def forecast(rows, banned=None):
    """Fit directly from donors only. The held target never enters a training table."""
    attrs = [features(r) for r in rows]
    folds = defaultdict(list)
    for i, r in enumerate(rows):
        folds[r.site if banned is not None else r.block].append(i)
    out = [None] * len(rows)
    for key, indices in folds.items():
        held = banned[key] if banned is not None else {key}
        model = fit((attrs[i], r.child) for i, r in enumerate(rows) if r.block not in held)
        for i in indices:
            out[i] = predict(model, attrs[i])
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["freeze", "score"])
    action = parser.parse_args().action
    require("S01")
    with closing(sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as db:
        rows, coverage, banned = extract(db)
    if (coverage["records"] != 619 or coverage["pendants"] != 38854
            or len({r.block for r in rows}) < 3 or len({r.child for r in rows}) < 2):
        raise ValueError("Insufficient E23 support or changed inventory")
    family, sites = forecast(rows), forecast(rows, banned)
    payload = json.dumps([[r.kh, r.cord, f, s] for r, f, s in zip(rows, family, sites, strict=True)],
                         separators=(",", ":")).encode()
    digest = sha256(payload).hexdigest()
    if DIGEST.exists() and digest != DIGEST.read_text().strip():
        raise ValueError("Predictions differ from E23 seal")
    if action == "freeze":
        DERIVED.mkdir(parents=True, exist_ok=True)
        PRIVATE.write_bytes(payload)
        if not DIGEST.exists():
            DIGEST.write_text(digest + "\n", encoding="ascii", newline="\n")
        print("E23 forecast SHA-256", digest)
    else:
        if not DIGEST.exists() or PRIVATE.read_bytes() != payload:
            raise ValueError("Reproduce the E23 freeze before scoring")
        from score_subsidiary_links import score
        score(rows, coverage, family, sites, digest)


if __name__ == "__main__":
    main()
