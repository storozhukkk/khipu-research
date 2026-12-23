"""E23. Reconstruct a graph of metadata links and the votes directly from raw S01."""
from collections import Counter, defaultdict, namedtuple
from contextlib import closing
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import re
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
NAMES = "majority width slot P C T A PC CTA PTA PCA PCT PCTA".split()
Case = namedtuple("Case", "kh cord block site series original size damage x y")


def assignments(db):
    # Build an undirected graph independently, then traverse each component.
    keys, neighbors, meta = {}, defaultdict(set), {}
    for kh, archive, site, museum, num, inv, orig in db.execute("""
            SELECT okr_num,archive_num,trim(provenance),lower(trim(museum_name)),
                   upper(museum_num),upper(investigator_num),upper(orig_inv_num)
            FROM khipu_main"""):
        site = "Unknown" if site in ("", "unknown", None) else site
        meta[kh] = (site, inv[:2], (orig or inv)[:2])
        for stem, pattern in enumerate(("berlin", "incahu|incahausi|inahuasi", "goteborg", "quai branly",
                                        "museo nac|pueblo libre", "de ica|ica museum",
                                        "banco central", "soldi", "lowie|hearst")):
            if re.search(pattern, museum):
                museum = stem
                break
        tags = [archive or (site, museum)]
        for value in (inv, orig or ""):
            tags.extend(re.findall("[A-Z][A-Z][0-9]+", value))
        for part in (num or "").replace("/RN", "|RN").split("|"):
            code = "".join(c for c in part if c.isascii() and c.isalnum()).removeprefix("VA")
            code = code.rstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
            if code:
                tags.append((museum if re.fullmatch("[0-9]{1,3}", code) else None, code))
        for tag in tags:
            partner = keys.setdefault(tag, kh)
            neighbors[kh].add(partner)
            neighbors[partner].add(kh)
    for pair in ["121 473", "97 586", "192 469 470", "49 143 362 591", "491 492 502 503 504 514",
                 "242 245", "284 285", "128 137", "132 456", "237 258"]:
        linked = {"KH" + n.zfill(4) for n in pair.split()}
        for k in linked:
            neighbors[k].update(linked)
    lookup = dict(db.execute("SELECT khipu_id,okr_num FROM khipu_main"))
    for a, b in db.execute("SELECT DISTINCT khipu_id,attached_to_id FROM primary_cord"):
        if b in lookup:
            neighbors[lookup[a]].add(lookup[b])
            neighbors[lookup[b]].add(lookup[a])
    owner = {}
    for k in sorted(meta):
        queue = [k]
        while queue:
            v = queue.pop()
            if v not in owner:
                owner[v] = k
                queue.extend(neighbors[v])
    return meta, owner


def recount(db):
    meta, owner = assignments(db)
    banned = defaultdict(set)
    for k, block in owner.items():
        banned[meta[k][0]].add(block)
    db.create_function("invalid", 1, lambda s: "?" in s or "PK" in re.split("[^A-Za-z0-9]+", s))
    db.executescript("""
        CREATE TEMP TABLE parents AS SELECT c.*,okr_num kh,
            count(*) OVER (PARTITION BY khipu_id) n,
            count(*) OVER (PARTITION BY khipu_id,cluster_id) w
            FROM cord c JOIN khipu_main USING(khipu_id) WHERE cord_level=1;
        CREATE UNIQUE INDEX ids ON parents(khipu_id,cord_id);
        CREATE TEMP TABLE children AS SELECT khipu_id,pendant_from,
            EXISTS(SELECT 1 FROM parents p WHERE p.khipu_id=s.khipu_id
                   AND p.cord_id=s.pendant_from) valid FROM cord s WHERE cord_level=2;
        CREATE INDEX direct_link ON children(khipu_id,pendant_from);
        CREATE TEMP TABLE eligible AS
        WITH regular AS (
            SELECT khipu_id,cluster_id,1 ok FROM parents WHERE cluster_id>0
            GROUP BY khipu_id,cluster_id HAVING min(cluster_ordinal)=1
            AND max(cluster_ordinal)=count(*) AND count(DISTINCT cluster_ordinal)=count(*)),
        colors AS (
            SELECT khipu_id,cord_id,count(*) num,trim(min(full_color)) code
            FROM ascher_cord_color WHERE pcord_flag=0 GROUP BY khipu_id,cord_id)
        SELECT kh,cord_id,n,w,cluster_ordinal,twist,attachment_type,termination,code,
            EXISTS(SELECT 1 FROM children s WHERE s.khipu_id=p.khipu_id
                   AND s.pendant_from=p.cord_id) y,
            CASE WHEN kh='KH0473' THEN 'duplicate' END,
            CASE WHEN khipu_id IN (SELECT khipu_id FROM children WHERE NOT valid)
                 THEN 'unclear_parent' END,
            CASE WHEN ok IS NULL THEN 'irregular_layout' END,
            CASE WHEN num IS NULL THEN 'missing_color' WHEN num>1 THEN 'multiple_colors'
                 WHEN coalesce(code,'')='' THEN 'blank_color' WHEN code='-' THEN 'disputed_color'
                 WHEN invalid(code) THEN 'unknown_color' END,
            CASE WHEN coalesce(twist,'') NOT IN ('S','Z') THEN 'missing_twist' END,
            CASE WHEN coalesce(attachment_type,'') NOT IN ('R','V') THEN 'missing_attachment' END
        FROM parents p LEFT JOIN regular USING(khipu_id,cluster_id)
        LEFT JOIN colors USING(khipu_id,cord_id);
    """)
    rows, first, all_errors = [], Counter(), Counter()
    raw = {k: Counter() for k in ("twist", "attachment", "end")}
    for row in db.execute("SELECT * FROM eligible ORDER BY kh,cord_id"):
        k, cid, size, w, s, t, a, end, color, y = row[:10]
        for name, v in zip(raw, (t, a, end)):
            raw[name][v or ("null" if v is None else "blank")] += 1
        errors = [e for e in row[10:] if e]
        if errors:
            first[errors[0]] += 1
            all_errors.update(errors)
            continue
        rows.append(Case(k, cid, owner[k], *meta[k], size, end in ("B", "C"),
                         (w, s, (w, s), color, t, a), y))
    bad, affected = db.execute(
        "SELECT count(*),count(DISTINCT khipu_id) FROM children WHERE NOT valid").fetchone()
    coverage = dict(records=len(meta), blocks=len(set(owner.values())), raw=raw,
                    records_with_pendants=db.execute("SELECT count(DISTINCT kh) FROM parents").fetchone()[0],
                    pendants=len(rows)+first.total(), unresolved_links=bad, affected_records=affected,
                    resolved_links=db.execute("SELECT sum(valid) FROM children").fetchone()[0],
                    excluded=first, marginal=all_errors, damaged=sum(r.damage for r in rows),
                    eligible_records=len({r.kh for r in rows}), eligible_blocks=len({r.block for r in rows}),
                    twist=Counter(r.x[4] for r in rows), attachment=Counter(r.x[5] for r in rows))
    for i, key in enumerate(("widths", "slots", "layouts", "colors")):
        coverage[key] = len({r.x[i] for r in rows})
    return rows, coverage, banned


@lru_cache(maxsize=2048)
def decisions(majority, *votes):
    parts = dict(zip("wsPCTA", votes))
    scores = [sum(parts[key] for key in method) for method in ["w", "s", *NAMES[3:]]]
    return (majority, *(v > 0 for v in scores))


def predict(rows, attrs, banned=None):
    # One pass per attribute. A column contains row indices grouped by category.
    keys = [r.site if banned else r.block for r in rows]
    targets = [r.y for r in rows]
    folds = set(keys)
    blocks = [r.block for r in rows]
    groups = defaultdict(list)
    for i, b in enumerate(blocks):
        groups[b].append(i)
    drop = {f: banned[f] if banned else {f} for f in folds}
    sizes = {b: (len(ix), sum(targets[i] for i in ix)) for b, ix in groups.items()}
    total = sum(targets)
    donors = {}
    for f in folds:
        lost = [sizes[b] for b in drop[f] if b in sizes]
        donors[f] = (len(rows)-sum(z[0] for z in lost), total-sum(z[1] for z in lost))
    output = [[] for _ in rows]
    for column in zip(*attrs):
        cells = defaultdict(list)
        for i, val in enumerate(column):
            cells[val].append(i)
        for ix in cells.values():
            count = len(ix)
            pos = sum(targets[i] for i in ix)
            by_block = Counter(blocks[i] for i in ix)
            positives = Counter(blocks[i] for i in ix if targets[i])
            cache = {}
            for i in ix:
                fold = keys[i]
                if fold not in cache:
                    n, yes = donors[fold]
                    support = count - sum(by_block[b] for b in drop[fold])
                    hits = pos - sum(positives[b] for b in drop[fold])
                    delta = n * hits - support * yes if support >= 10 else 0
                    cache[fold] = int(delta > 0) - int(delta < 0)
                output[i].append(cache[fold])
    return [decisions(2 * donors[f][1] > donors[f][0], *v) if donors[f][0] else (None,) * len(NAMES)
            for f, v in zip(keys, output)]


def rounded(v):
    return None if v is None else round(float(v), 8)


def evaluate(rows, votes=None, expected=None):
    if votes is None:
        votes = predict(rows, [r.x for r in rows])
    positive = [v for r, v in zip(rows, votes, strict=True) if r.y]
    negative = [v for r, v in zip(rows, votes) if not r.y]
    p, q = len(positive), len(negative)
    rates, stats = {}, {}
    assert all(None not in v for v in votes)
    for name, hit, false in zip(NAMES, map(sum, zip(*positive)) if p else [0]*len(NAMES),
                                map(sum, zip(*negative)) if q else [0]*len(NAMES), strict=True):
        rates[name] = Fraction(hit*q+(q-false)*p, 2*p*q) if p and q else None
        if expected is not None:
            stats[name] = dict(tp=hit, fp=false, fn=p-hit, tn=q-false, abstained=0,
                               precision=rounded(hit/(hit+false)) if hit+false else None,
                               recall=rounded(hit/p) if p else None, balanced=rounded(rates[name]))
    best = max(NAMES[:-1], key=rates.get) if p and q else None
    gain = 100 * (rates["PCTA"] - rates[best]) if best else None
    if expected is not None:
        assert (p, q, p+q) == (expected["positive"], expected["negative"], expected["n"])
        assert best == expected["best"] and rounded(gain) == expected["gain_pp"]
        assert stats.pop("PCTA") == expected["full"]
        if "alternatives" in expected:
            assert expected["alternatives"] == stats
        elif best:
            assert expected["baseline"] == stats[best]
    return gain


def verify_null(rows, gain, report):
    strata = defaultdict(list)
    original = [r.x for r in rows]
    for i, r in enumerate(rows):
        strata[r.kh, *r.x[:2], r.damage].append(i)
    movable = [len(ix) for ix in strata.values() if len({original[i] for i in ix}) > 1]
    rng = Random(2341)
    changes, gains = [], []
    for _ in range(99):
        values = original[:]
        for key in sorted(strata):
            src = strata[key][:]
            rng.shuffle(src)
            for i, j in zip(strata[key], src):
                values[i] = original[j]
        changes.append(sum(a != b for a, b in zip(values, original)))
        gains.append(evaluate(rows, predict(rows, values)))
    high = sum(x >= gain for x in gains)
    assert report["shuffle"] == dict(
        draws=99, strata=len(strata), movable=len(movable), movable_rows=sum(movable),
        changed=sum(changes), min_changed=min(changes), max_changed=max(changes),
        ties_or_higher=high, p=(1 + high)/100,
        low_pp=rounded(min(gains)), median_pp=rounded(sorted(gains)[49]), high_pp=rounded(max(gains)))
    assert report["passes"] == (gain >= 2 and high < 5)


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    path = ROOT / "data/raw/khipu.db"
    manifest = json.loads((ROOT / "data/manifest.json").read_text(encoding="utf8"))
    assert sha256(path.read_bytes()).hexdigest() == next(m["sha256"] for m in manifest if m["source"] == "S01")
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro", uri=True)) as db:
        rows, counts, banned = recount(db)
    result = json.loads((ROOT / "reports/subsidiary_links.json").read_text(encoding="utf8"))
    assert result["coverage"] == counts
    features = [r.x for r in rows]
    family = predict(rows, features)
    sites = predict(rows, features, banned)
    forecasts = [(r.kh, r.cord, family[i], sites[i]) for i, r in enumerate(rows)]
    seal = sha256(json.dumps(forecasts, separators=(",", ":")).encode()).hexdigest()
    assert seal == result["forecast_sha256"] == (ROOT / "experiments/E23-forecast.sha256").read_text().strip()
    gain = evaluate(rows, family, result["family"])
    evaluate(rows, sites, result["site_transfer"])

    for name, votes, tags in [
        ("by_site", family, [r.site for r in rows]), ("transfer_by_site", sites, [r.site for r in rows]),
        ("by_size", family, ["100+" if r.size >= 100 else "25-99" if r.size >= 25 else "1-24" for r in rows]),
        ("by_original_series", family, [r.original for r in rows]),
    ]:
        assert set(result[name]) == set(tags)
        for k in set(tags):
            ix = [i for i, t in enumerate(tags) if t == k]
            evaluate([rows[i] for i in ix], [votes[i] for i in ix], result[name][k])

    blocks = Counter(r.block for r in rows)
    largest = min(blocks, key=lambda k: (-blocks[k], k))
    omissions, deltas = [], []
    for k in blocks:
        held, other = [], []
        for r, v in zip(rows, family):
            (held if r.block == k else other).append((r, v))
        delta = evaluate(*zip(*held))
        if delta is not None:
            deltas.append((delta, k))
        omissions.append(evaluate(*zip(*other)))
    for name, key in (("worst", min(deltas)[1]), ("largest", largest)):
        assert result[name]["block"] == key
        evaluate(*zip(*[(r, v) for r, v in zip(rows, family) if r.block == key]), expected=result[name])
    assert result["omission_range_pp"] == [rounded(min(omissions)), rounded(max(omissions))]
    evaluate([r for r in rows if r.block != largest], expected=result["without_largest"])
    evaluate([r for r in rows if not r.damage], expected=result["without_damage"])
    for s in {r.series for r in rows}:
        evaluate([r for r in rows if r.series != s], expected=result["omit_series"][s])
    verify_null(rows, gain, result)
    print("E23 verified from S01 including family and site predictions, ablations and 99 matched refits")


if __name__ == "__main__":
    main()
