"""E22. Remove prespecified structural candidates before deduplicating E07 readings."""
from collections import Counter, defaultdict
from contextlib import closing
import csv
from fractions import Fraction
import hashlib
import io
from itertools import combinations
import json
import random
import re
import sqlite3
from typing import NamedTuple
import zipfile

from build import DB, xlsx_rows
from final_digits import category, screen
from inputs import RAW, ROOT, require
from subsidiary_links import families

SHA = "6a7bf254984820b433b4d7e8393f6d666a4f91289187f27ad5905b1d9757e80f"
FORECAST = ROOT / "experiments/E22-forecast.csv"
UNKNOWN = "unknown"


class Cord(NamedTuple):
    kh: str
    cluster: int
    pos: int
    value: int
    role: str

    @property
    def flagged(self):
        return self.role in {"top", "edge"}


def role(code, cluster, slot, slots):
    if code in ("T", "TPA"):
        return "top"
    if not cluster or cluster < 0 or not slots:
        return "invalid"
    if slots < 3:
        return "short"
    return "edge" if slot in (1, slots) else "interior"


def inventory(db, ids):
    # Width and position use the entire recorded group, even unreadable ends.
    groups, layout = defaultdict(list), defaultdict(list)
    damaged = Counter()
    for kh, cluster, slot, pos, code, end in db.execute("""
            SELECT kh,cluster_id,cluster_ordinal,pos,cord_classification,termination
            FROM cords WHERE level=1"""):
        groups[kh, cluster].append(slot)
        layout[kh].append((pos, code))
        damaged[kh] += end in ("B", "C")
    widths = {k: len(v) for k, v in groups.items()
              if set(v) == set(range(1, len(v) + 1))}
    ledger = defaultdict(Counter)
    cords = []
    for kh, cluster, slot, pos, code, end, value, zeros in db.execute("""
            SELECT kh,cluster_id,cluster_ordinal,pos,cord_classification,termination,raw_sum,zero_knots
            FROM cords WHERE level=1 ORDER BY cord_id"""):
        if ids.get(kh) != "unique":
            continue
        state = category(value, zeros)
        ledger[end or UNKNOWN][state] += 1
        if end == "K" and state == "in_range":
            tag = role(code, cluster, slot, widths.get((kh, cluster)))
            cords.append(Cord(kh, -1 if cluster is None else cluster, pos, value, tag))
    return ledger, cords, layout, damaged


def band(v):
    return 0 if v < 100 else 1 if v < 300 else 2


def rounded(x):
    return round(float(x), 8)


def mean(values):
    return sum(values, Fraction()) / len(values)


def excess(values):
    digits = Counter(v % 10 for v in values)
    return Fraction(50 * (2 * digits[0] - digits[8] - digits[2]), len(values))


def profile(data):
    if not data:
        return dict(accessions=0, readings=0, excess_pp=None)
    counts = [Counter(v % 10 for v in xs) for xs in data.values()]
    return dict(accessions=len(data), readings=sum(map(len, data.values())),
                counts=[sum(c[d] for c in counts) for d in range(10)],
                shares=[rounded(mean([Fraction(c[d], c.total()) for c in counts])) for d in range(10)],
                excess_pp=rounded(mean([excess(v) for v in data.values()])))


def readings(cords, *, repeats=False):
    rows = defaultdict(list)
    for c in cords:
        rows[c.kh].append(c.value)
    return rows if repeats else {k: set(v) for k, v in rows.items()}


def paired(before, after):
    common = {k: before[k] for k in after}
    lost = {k: v for k, v in before.items() if k not in common}
    delta = {k: excess(common[k]) - excess(v) for k, v in after.items()}
    reversal = min(delta, key=lambda k: (delta[k], k))
    selection = mean([excess(v) for v in before.values()]) - mean([excess(v) for v in common.values()])
    result = dict(full=profile(before), lost=profile(lost), common=profile(common), after=profile(after),
                  selection_pp=rounded(selection), reduction_pp=rounded(mean(delta.values())),
                  lower=sum(x > 0 for x in delta.values()), higher=sum(x < 0 for x in delta.values()),
                  tied=sum(x == 0 for x in delta.values()),
                  reversal=dict(kh=reversal, reduction_pp=rounded(delta[reversal])))
    return result, mean(delta.values())


def placements(cords, before, observed):
    strata = defaultdict(list)
    for c in cords:
        strata[c.kh, c.cluster, band(c.value)].append(c)
    mixed, fixed = [], []
    for key in sorted(strata):
        group = strata[key]
        if len({c.flagged for c in group}) == 2:
            mixed.append(group)
        else:
            fixed.extend(c for c in group if not c.flagged)
    rng = random.Random(22040)
    draws = []
    for _ in range(199):
        kept = fixed.copy()
        for group in mixed:
            flags = [c.flagged for c in group]
            rng.shuffle(flags)
            kept.extend(c for c, f in zip(group, flags) if not f)
        after = readings(kept)
        draws.append(mean([excess(before[k]) - excess(v) for k, v in after.items()]))
    return dict(mixed_strata=len(mixed), movable_cords=sum(map(len, mixed)),
                movable_accessions=len({g[0].kh for g in mixed}), draws=len(draws),
                mean_pp=rounded(mean(draws)), min_pp=rounded(min(draws)), max_pp=rounded(max(draws)),
                at_least_observed=sum(d >= observed for d in draws))


def peaks(data):
    result = {}
    for step, distance, omit_tens in [(5, 2, True), (10, 1, False), (50, 10, False), (100, 10, False),
                                      *((m, 2, False) for m in (5, 10, 50, 100))]:
        centers = {v for v in range(23 + distance, 993 - distance)
                   if v % step == 0 and (not omit_tens or v % 10)}
        targets = [{v + d for v in centers} for d in (-distance, 0, distance)]
        counts = [sum(len(xs & t) for xs in data.values()) for t in targets]
        shares = [mean([Fraction(len(xs & t), len(xs)) for xs in data.values()]) for t in targets]
        name = f"{step}{'_only' if omit_tens else ''}_vs_{distance}"
        result[name] = dict(centers=len(centers), left_middle_right=counts,
                            shares=list(map(rounded, shares)),
                            excess_pp=rounded(100 * (shares[1] - (shares[0] + shares[2]) / 2)))
    return result


def omissions(before, after, labels):
    full = {k: excess(v) for k, v in before.items()}
    kept = {k: excess(v) for k, v in after.items()}
    result = {}
    for name in sorted({labels[k] for k in full}):
        original = [full[k] for k in full if labels[k] != name]
        common = [k for k in kept if labels[k] != name]
        prior = mean([full[k] for k in common])
        post = mean([kept[k] for k in common])
        result[name] = dict(original_n=len(original), paired_n=len(common),
                            original_pp=rounded(mean(original)), common_pp=rounded(prior),
                            after_pp=rounded(post), reduction_pp=rounded(prior - post))
    return result

def accession(number):
    return re.sub("[^A-Z0-9]", "", (number or "").upper())


def attribution(db, numbers):
    matches = defaultdict(list)
    for kh, book, number in db.execute("""
            SELECT kh,book,json_extract(fields,'$.museum_num') FROM summary"""):
        matches[kh].append((book, number))
    books, reasons = {}, Counter()
    names = dict.fromkeys(numbers, UNKNOWN)
    with zipfile.ZipFile(RAW / "kfg-2024.zip") as archive:
        paths = {p.rsplit("/", 1)[1][:-5]: p for p in archive.namelist()
                 if "/data/KFG_DB_Excel/" in p and p.endswith(".xlsx")}
        for kh, number in numbers.items():
            if len(matches[kh]) != 1:
                reasons["multiple" if matches[kh] else "missing"] += 1
                continue
            book, other = matches[kh][0]
            if accession(number) != accession(other):
                reasons["accession_conflict"] += 1
                continue
            books[kh] = book
            with zipfile.ZipFile(io.BytesIO(archive.read(paths[book]))) as workbook:
                authors = [r["A"].split(":", 1)[1].strip() for r in xlsx_rows(workbook, 2)
                           if (r.get("A") or "").startswith("Investigator_Name:")]
                if len(authors) == 1 and authors[0]:
                    names[kh] = authors[0]
    return names, books, reasons


def series_contrasts(before, names, layout, damaged):
    cells = defaultdict(lambda: defaultdict(list))
    for kh, values in before.items():
        if names[kh] == UNKNOWN:
            continue
        for b in {band(v) for v in values}:
            key = b, len(values) >= 10, 4 * damaged[kh] >= len(layout[kh])
            cells[names[kh]][key].append(excess([v for v in values if band(v) == b]))
    out = []
    for a, b in combinations(sorted(cells), 2):
        weights = {k: min(len(cells[a][k]), len(cells[b][k])) for k in cells[a].keys() & cells[b].keys()}
        row = dict(first=a, second=b, cells=len(weights), weight=sum(weights.values()))
        if weights:
            x, y = [sum(w * mean(cells[name][k]) for k, w in weights.items()) / row["weight"]
                    for name in (a, b)]
            row.update(first_pp=rounded(x), second_pp=rounded(y), difference_pp=rounded(x - y))
        out.append(row)
    return out


def editions(db, books, layout, cords, names):
    negative = {k for k, in db.execute("SELECT DISTINCT kh FROM cords WHERE level<0")}
    tops = {b for b, in db.execute("SELECT DISTINCT book FROM kfg WHERE edition='2024' AND attachment='T'")}
    aligned, records = {}, Counter()
    for kh, book in books.items():
        rows = list(db.execute("""
            SELECT name,termination,value FROM kfg
            WHERE edition='2024' AND book=? AND name NOT LIKE '%s%'""", (book,)))
        size = len(layout[kh])
        if kh in negative or book in tops or any(tag in ("T", "TPA") for _, tag in layout[kh]):
            records["top_or_negative"] += 1
        elif len(rows) != size:
            records["different_size"] += 1
        elif ({pos for pos, _ in layout[kh]} != set(range(1, size + 1)) or
              {r[0] for r in rows} != {f"p{i}" for i in range(1, size + 1)}):
            records["bad_positions"] += 1
        else:
            records["aligned"] += 1
            aligned[kh] = {int(name[1:]): (end, v) for name, end, v in rows}
    a, b = defaultdict(set), defaultdict(set)
    counts, changes, by_series = Counter(), Counter(), defaultdict(Counter)
    for c in cords:
        if c.kh not in aligned:
            counts["unmatched_record"] += 1
            continue
        end, v = aligned[c.kh][c.pos]
        if end != "K":
            counts["other_end"] += 1
        elif not isinstance(v, int):
            counts["noninteger_or_missing"] += 1
        elif not v:
            counts["zero"] += 1
        elif not 23 <= v <= 992:
            counts["outside"] += 1
        elif band(v) != band(c.value):
            counts["changed_band"] += 1
        else:
            counts["paired"] += 1
            a[c.kh].add(c.value)
            b[c.kh].add(v)
            by_series[names[c.kh]]["positions"] += 1
            by_series[names[c.kh]]["equal"] += c.value == v
            changes["equal"] += c.value == v
            changes["gain_zero"] += c.value % 10 != 0 and v % 10 == 0
            changes["lose_zero"] += c.value % 10 == 0 and v % 10 != 0
    for kh in a:
        by_series[names[kh]]["accessions"] += 1
    return dict(records=records, positions=counts, from_s01_to_s02=changes, by_series=by_series,
                s01=profile(a), s02=profile(b))


def study(db, blocks, forecast):
    rows = db.execute("SELECT kh,museum_num,archive_num,alias,original FROM objects WHERE kh<>'KH0473'")
    metadata = {kh: (num, archive, alias, orig) for kh, num, archive, alias, orig in rows}
    ids = screen({k: v[0] for k, v in metadata.items()})
    ledger, cords, layout, damaged = inventory(db, ids)
    keep = [c for c in cords if not c.flagged]
    before, after = readings(cords), readings(keep)
    roles = Counter(c.role for c in cords)
    mixed = {c.kh for c in cords if c.flagged and c.kh in after}
    if (len(cords), sum(map(len, before.values())), len(before), len(mixed), len(after)) != (
            5619, 3978, 321, 224, int(forecast["accessions"])):
        raise ValueError("E22 abstains on changed support")
    original, delta = paired(before, after)
    repeats, _ = paired(readings(cords, repeats=True), readings(keep, repeats=True))
    names, books, unmatched = attribution(db, {k: metadata[k][0] for k in before})
    labels = dict(archive={k: str(int(v[1])) if v[1] else UNKNOWN for k, v in metadata.items()},
                  current={k: (v[2] or "")[:2].upper() or UNKNOWN for k, v in metadata.items()},
                  original={k: (v[3] or "")[:2].upper() or UNKNOWN for k, v in metadata.items()},
                  series=names, block=blocks)
    return dict(forecast_sha256=SHA, met=delta >= Fraction(forecast["percentage_points"]),
                identity=Counter(ids.values()), terminations=ledger, eligible_roles=roles,
                abstained=Counter(ids.values())["unique"] - len(before), affected=len(mixed),
                distinct=original, repeats=repeats, placements=placements(cords, before, delta),
                peaks=dict(full=peaks(before), common=peaks({k: before[k] for k in after}), after=peaks(after)),
                omit={label: omissions(before, after, values) for label, values in labels.items()},
                series=Counter(names.values()), unmatched=unmatched,
                series_pairs=series_contrasts(before, names, layout, damaged),
                editions=editions(db, books, layout, cords, names))


def main():
    require("S01", "S02")
    if hashlib.sha256(FORECAST.read_bytes()).hexdigest() != SHA:
        raise ValueError("Frozen E22 forecast changed")
    with FORECAST.open(encoding="ascii", newline="") as f:
        forecast, = csv.DictReader(f)
    with closing(sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as src:
        _, blocks, _ = families(src)
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as db:
        report = study(db, blocks, forecast)
    (ROOT / "reports/round_values.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n")
    print("E22 paired reduction (pp)", report["distinct"]["reduction_pp"], "met", report["met"])


if __name__ == "__main__":
    main()
