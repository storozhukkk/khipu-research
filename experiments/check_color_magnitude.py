"""Check E20 against raw S01. Subtract held-block votes from totals in each cell."""
from collections import Counter, defaultdict, namedtuple
from contextlib import closing
from fractions import Fraction
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path
from random import Random
import re
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
NAMES = ("majority", "layout", "color")
Row = namedtuple("Row", "kh g slot block site series original width code value target")


def recount(db):
    # The two Berlin blocks without an archive join archive 300 through
    # VA42607 and KH0132/0456. Map the other collections by catalogue ranges.
    db.create_function("unknown", 1, lambda c: "?" in c or "PK" in re.split("[^A-Za-z0-9]", c))
    db.executescript("""
        CREATE TEMP TABLE inventory AS
        WITH base AS (
            SELECT okr_num kh,cluster_id g,cluster_ordinal slot,c.cord_id,c.khipu_id,
                   termination ending,provenance site,substr(investigator_num,1,2) series,
                   substr(coalesce(nullif(orig_inv_num,''),investigator_num),1,2) original,
                   CASE WHEN archive_num=200 THEN 'KH0113'
                        WHEN archive_num=300 OR okr_num BETWEEN 'KH0432' AND 'KH0486' THEN 'KH0110'
                        WHEN provenance='Leymebamba' THEN 'KH0237'
                        WHEN okr_num BETWEEN 'KH0108' AND 'KH0109' THEN 'KH0108'
                        WHEN okr_num BETWEEN 'KH0351' AND 'KH0364' THEN 'KH0351'
                        WHEN okr_num BETWEEN 'KH0406' AND 'KH0407' THEN 'KH0406'
                        WHEN okr_num BETWEEN 'KH0489' AND 'KH0490' THEN 'KH0489'
                        WHEN okr_num BETWEEN 'KH0491' AND 'KH0519' THEN 'KH0491'
                        WHEN okr_num BETWEEN 'KH0533' AND 'KH0564' THEN 'KH0533'
                        WHEN okr_num BETWEEN 'KH0608' AND 'KH0630' THEN 'KH0608'
                        ELSE okr_num END block
            FROM cord c JOIN khipu_main USING(khipu_id) WHERE cord_level=1
            AND provenance IN ('Ica','Incahuasi','Leymebamba','Pachacamac')
        ), layout AS (
            SELECT kh,g,count(*) width, min(slot)=1 AND max(slot)=count(*)
                AND count(DISTINCT slot)=count(*) regular FROM base GROUP BY kh,g
        ), palette AS (
            SELECT khipu_id,cord_id,trim(min(full_color)) code,count(*) n
            FROM ascher_cord_color WHERE pcord_flag=0 GROUP BY khipu_id,cord_id
        ), sums AS (
            SELECT cord_id,sum(knot_value_type) val,min(knot_value_type) lo,
                   count(*)=count(knot_value_type) complete FROM knot GROUP BY cord_id
        )
        SELECT kh,g,slot,block,site,series,original,width,code,val,
            CASE WHEN val<10 THEN 0 WHEN val<100 THEN 1 ELSE 2 END target,
            CASE WHEN coalesce(g,0)<=0 THEN 'unknown_group'
                 WHEN coalesce(regular,0)=0 THEN 'irregular_slots' END bad_layout,
            CASE WHEN n IS NULL THEN 'missing_color' WHEN n>1 THEN 'multiple_colors'
                 WHEN coalesce(code,'')='' THEN 'blank_color'
                 WHEN unknown(code) THEN 'unknown_color' WHEN code='-' THEN 'disputed_color' END bad_code,
            CASE coalesce(ending,'') WHEN 'B' THEN 'broken' WHEN 'C' THEN 'cut' WHEN 'K' THEN NULL
                 WHEN '' THEN 'missing_end' ELSE 'other_end' END bad_end,
            CASE WHEN complete IS NULL THEN 'no_knot' WHEN complete=0 OR lo<0 THEN 'unknown_or_negative'
                 WHEN val=0 THEN 'zero_sum' WHEN lo=0 THEN 'mixed_zero' END bad_knot
        FROM base JOIN layout USING(kh,g) LEFT JOIN palette USING(khipu_id,cord_id)
        LEFT JOIN sums USING(cord_id);
    """)
    rows, excluded, marginal = [], Counter(), Counter()
    records = set()
    for values in db.execute("SELECT * FROM inventory ORDER BY kh,g,slot"):
        records.add(values[0])
        issues = list(filter(None, values[-4:]))
        if issues:
            excluded[issues[0]] += 1
            marginal.update(issues)
        else:
            rows.append(Row(*values[:-4]))
    return rows, dict(records=len(records), pendants=len(rows) + excluded.total(),
                      excluded=excluded, marginal=marginal)


def votes(rows, codes):
    cells = defaultdict(lambda: [0, 0, 0])
    keys = [(None, r.site, (r.site, r.width, r.slot), (r.site, r.width, r.slot, c))
            for r, c in zip(rows, codes, strict=True)]
    for row, buckets in zip(rows, keys):
        for key in buckets:
            cells[None, key][row.target] += 1
            cells[row.block, key][row.target] += 1

    cache = {}
    for row, buckets in zip(rows, keys):
        choices = []
        for key in buckets:
            pair = row.block, key
            if pair not in cache:
                rest = [a - b for a, b in zip(cells[None, key], cells[pair])]
                cache[pair] = rest.index(max(rest)) if any(rest) else None
            choices.append(cache[pair])
        a, b, c, d = choices
        layout = next((x for x in (c, b, a) if x is not None), None)
        yield (*row[:4], a, layout, layout if d is None else d, b is None, c is None, d is None)


def check(rows, expected=None, forecasts=None):
    if forecasts is None:
        forecasts = list(votes(rows, [r.code for r in rows]))
    support = [sum(r.target == t for r in rows) for t in range(3)]
    recalls = {}
    for col, name in enumerate(NAMES, 4):
        hits = Counter(r.target for r, p in zip(rows, forecasts) if r.target == p[col])
        if all(support):
            recalls[name] = sum(Fraction(hits[i], n) for i, n in enumerate(support)) / 3
        if expected is not None:
            assert expected["abstentions"][name] == 0
            if "confusion" in expected:
                counts = Counter((r.target, p[col]) for r, p in zip(rows, forecasts))
                matrix = [[counts[i, j] for j in range(4)] for i in range(3)]
                assert matrix == expected["confusion"][name]
    best = max(NAMES[:2], key=recalls.get) if recalls else None
    gain = 100 * (recalls["color"] - recalls[best]) if best else None
    if expected is not None:
        assert len(rows) == expected["positions"] and expected["support"] == support
        assert len({r.kh for r in rows}) == expected["records"]
        assert len({r.block for r in rows}) == expected["blocks"]
        assert expected["recalls"] == {m: round(float(recalls[m]), 8) if recalls else None for m in NAMES}
        assert expected["best"] == best
        assert expected["gain_pp"] == (round(float(gain), 8) if best else None)
        if "fallback" in expected:
            for col, key in enumerate(("site", "layout", "color"), 7):
                assert sum(p[col] for p in forecasts) == expected["fallback"][key]
    return gain


def permutations(rows, gain, report):
    palettes = [[r.code for r in group] for _, group in groupby(rows, lambda r: (r.kh, r.g))]
    movable = [p for p in palettes if len(set(p)) > 1]
    rng = Random(2038)
    gains, changes = [], []
    groups_changed = 0
    for _ in range(99):
        codes = []
        for palette in palettes:
            copy = list(palette)
            rng.shuffle(copy)
            groups_changed += copy != palette
            codes.extend(copy)
        changes.append(sum(c != r.code for c, r in zip(codes, rows)))
        gains.append(check(rows, forecasts=list(votes(rows, codes))))
    higher = sum(delta >= gain for delta in gains)
    assert report["shuffle"] == dict(
        groups=len(palettes), movable_groups=len(movable), movable_positions=sum(map(len, movable)),
        draws=99, changed_groups=groups_changed, changed_positions=sum(changes),
        changed_fraction=round(sum(changes) / (99 * len(rows)), 8),
        min_changed=min(changes), max_changed=max(changes),
        min_gain_pp=round(float(min(gains)), 8), median_gain_pp=round(float(sorted(gains)[49]), 8),
        max_gain_pp=round(float(max(gains)), 8), ties_or_higher=higher, p=(higher + 1) / 100)
    assert report["passes"] == (gain >= 5 and higher < 5)


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions to verify E20")
    source = ROOT / "data/raw/khipu.db"
    inputs = json.loads((ROOT / "data/manifest.json").read_text(encoding="utf8"))
    assert sha256(source.read_bytes()).hexdigest() == next(e["sha256"] for e in inputs if e["source"] == "S01")
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as db:
        rows, coverage = recount(db)
    result = json.loads((ROOT / "reports/color_magnitude.json").read_text(encoding="utf8"))
    preds = list(votes(rows, [r.code for r in rows]))
    seal = sha256(json.dumps(preds, separators=(",", ":")).encode()).hexdigest()
    assert seal == (ROOT / "experiments/E20-forecast.sha256").read_text().strip() == result["forecast_sha256"]
    assert result["coverage"] == coverage
    gain = check(rows, result["primary"], preds)

    def subset(field, value, expected=None):
        selected = [(r, p) for r, p in zip(rows, preds) if getattr(r, field) == value]
        cohort, fixed = zip(*selected)
        return check(cohort, expected, fixed)

    sizes = Counter(r.block for r in rows)
    assert sizes == result["block_positions"]
    complete = [(v, b) for b in sizes if (v := subset("block", b)) is not None]
    worst = min(complete)[1]
    largest = min(sizes, key=lambda k: (-sizes[k], k))
    assert result["worst"]["block"] == worst and result["omit_largest"]["block"] == largest
    subset("block", worst, result["worst"])
    check([r for r in rows if r.block != largest], result["omit_largest"])
    for field in ("site", "series", "original"):
        for key in {getattr(r, field) for r in rows}:
            check([r for r in rows if getattr(r, field) != key], result["omit_" + field][key])
            if field == "site":
                subset(field, key, result["sites"][key])
    first = {(r.kh, r.value): r for r in reversed(rows)}
    check(list(first.values()), result["distinct"])
    permutations(rows, gain, result)
    print("E20 verified from S01 including the seal, exclusions, omissions and 99 palette refits")


if __name__ == "__main__":
    main()
