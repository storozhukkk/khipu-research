"""E03: predict absent knot references from non-primary color keys in S01."""
import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
from contextlib import closing
from fractions import Fraction
from hashlib import sha256
import json
import sqlite3

from inputs import DERIVED, RAW, ROOT, require

FORECAST = DERIVED / "missing_cords.csv"
DIGEST = ROOT / "experiments/E03-forecast.sha256"


def candidates(db):
    """Return missing color IDs and inclusive bounds of their gaps, before reveal."""
    cords = [key for key, in db.execute("SELECT cord_id FROM cord ORDER BY cord_id")]
    result = {}
    for key, in db.execute("""
        SELECT DISTINCT cord_id FROM ascher_cord_color
        WHERE pcord_flag=0 AND typeof(cord_id)='integer' ORDER BY cord_id
    """):
        i = bisect_left(cords, key)
        if i < len(cords) and cords[i] == key:
            continue
        result[key] = (cords[i-1] + 1, cords[i] - 1) if 0 < i < len(cords) else None
    return result


def serialize(predictions):
    lines = ["cord_id,first_missing,last_missing,forecast"]
    for key, gap in sorted(predictions.items()):
        lines.append(f"{key},{gap[0]},{gap[1]},hit" if gap else f"{key},,,abstain")
    return ("\n".join(lines) + "\n").encode("ascii")


def freeze(db):
    predictions = candidates(db)
    payload = serialize(predictions)
    digest = sha256(payload).hexdigest()
    if DIGEST.exists() and digest != DIGEST.read_text(encoding="ascii").strip():
        raise ValueError("Forecast differs from the preregistered digest")
    FORECAST.parent.mkdir(parents=True, exist_ok=True)
    FORECAST.write_bytes(payload)
    print(f"Candidates {len(predictions)}, issued {sum(map(bool, predictions.values()))}")
    print(digest)


def checked_forecast(db):
    predictions = candidates(db)
    payload = FORECAST.read_bytes()
    if (sha256(payload).hexdigest() != DIGEST.read_text(encoding="ascii").strip()
            or payload != serialize(predictions)):
        raise ValueError("Forecast must match both the frozen digest and S01 keys")
    return predictions


def gap_scores(keys, knots, start, end):
    """Each color/knot pair contributes to exactly one cyclic shift."""
    width = end - start + 1
    offsets = Counter((k - c) % width for k in knots if start <= k <= end for c in keys)
    weights = Counter(offsets.values())
    if len(offsets) < width:
        weights[0] = width - len(offsets)
    return weights, [offsets[d % width] for d in (-1, 0, 1)]


def convolve(left, right):
    total = Counter()
    for a, m in left.items():
        for b, n in right.items():
            total[a+b] += m*n
    return total


def quantile(weights, percentile):
    cumulative = 0
    for value, weight in sorted(weights.items()):
        cumulative += weight
        if cumulative >= percentile * weights.total():
            return value


def compare(issued, knots):
    """Pool the exact distribution over independent rotations in occupied gaps."""
    gaps = defaultdict(set)
    for key, bounds in issued.items():
        gaps[bounds].add(key)
    weights = Counter({0: 1})
    shifts = [0, 0, 0]
    common = 0
    worst = None
    for (start, end), keys in sorted(gaps.items()):
        counts, local = gap_scores(keys, knots, start, end)
        weights = convolve(weights, counts)
        shifts = [x + y for x, y in zip(shifts, local)]
        common += max(counts) > 0
        misses = len(keys) - local[1]
        if misses and (not worst or misses > worst["misses"]):
            worst = dict(first=start, last=end, issued=len(keys), misses=misses)
    hits = shifts[1]
    mean = Fraction(sum(x * n for x, n in weights.items()), weights.total())
    gain = (hits - mean) / len(issued) if issued else None
    tail = Fraction(sum(n for x, n in weights.items() if x >= hits), weights.total())
    return {
        "issued": len(issued), "hits": hits, "gaps": len(gaps), "common_gaps": common,
        "worst_gap": worst, "minus_one_hits": shifts[0], "plus_one_hits": shifts[2],
        "expected_hits": str(mean), "gain": str(gain) if issued else None,
        "null_95_hits": [quantile(weights, p) for p in (Fraction(1, 40), Fraction(39, 40))],
        "weights": {str(x): n for x, n in weights.items()}, "upper_tail": str(tail),
        "identifiable": len(weights) > 1,
        "passes": bool(issued and gain >= Fraction(1, 10) and tail <= Fraction(1, 20)),
    }


def omissions(issued, knots, groups):
    result = {}
    for field, by_key in groups.items():
        rows = []
        for key, removed in sorted(by_key.items(), key=lambda item: (-len(item[1]), item[0])):
            remaining = {k: gap for k, gap in issued.items() if k not in removed}
            test = compare(remaining, knots)
            row = dict(removed=len(removed), issued=len(remaining), hits=test["hits"],
                       expected_hits=test["expected_hits"], gain=test["gain"])
            if field == "archive":
                row["archive"] = key
            rows.append(row)
            if field != "archive":
                break
        result[field] = rows
    return result


def diagnostics(db, cords, colors, knots):
    """Post-score checks only. Do other keys support either kind of reference?"""
    occupied = sorted(cords)
    positions = [bisect_left(occupied, k) for k in knots]
    bounded = [i for i in positions if 0 < i < len(occupied)]
    same_primary = db.execute("""
        SELECT count(DISTINCT a.cord_id) FROM ascher_cord_color a
        WHERE a.pcord_flag=0
          AND NOT EXISTS (SELECT 1 FROM cord c WHERE c.cord_id=a.cord_id)
          AND EXISTS (SELECT 1 FROM primary_cord p
                      WHERE p.pcord_id=a.cord_id AND p.khipu_id=a.khipu_id)
    """).fetchone()[0]
    clusters = db.execute("""
        SELECT kc.cord_id, kc.cluster_id, kc.num_knots, count(k.cord_id)
        FROM knot_cluster kc LEFT JOIN knot k
          ON k.cluster_id=kc.cluster_id AND k.cord_id=kc.cord_id
        WHERE NOT EXISTS (SELECT 1 FROM cord c WHERE c.cord_id=kc.cord_id)
        GROUP BY kc.cluster_id ORDER BY kc.cluster_id
    """).fetchall()
    cluster_keys = {row[0] for row in clusters}
    mismatches = [dict(cluster=cluster, declared=n, observed=m)
                  for _, cluster, n, m in clusters if n != m]
    return {
        "bounded_knot_ids": len(bounded), "knot_gaps": len(set(bounded)),
        "closest_id_distance": min((abs(c-k) for c in colors for k in knots), default=None),
        "colors_below_range": sum(c < occupied[0] for c in colors),
        "primary_same_object": same_primary,
        "clusters_missing_cord": len(clusters), "cluster_cord_ids": len(cluster_keys),
        "knot_ids_with_cluster_key": len(cluster_keys & knots.keys()),
        "color_ids_with_cluster_key": len(cluster_keys & colors.keys()),
        "knot_rows_with_matching_cluster": sum(row[3] for row in clusters),
        "cluster_count_mismatches": mismatches,
    }


def analyze(db, predictions):
    issued = {key: gap for key, gap in predictions.items() if gap}
    cords = dict(db.execute("SELECT cord_id, khipu_id FROM cord"))
    archives = dict(db.execute("SELECT khipu_id, archive_num FROM khipu_main"))
    primary = {key for key, in db.execute("SELECT pcord_id FROM primary_cord")}
    knots, colors = Counter(), Counter()
    objects = defaultdict(set)
    groups = {name: defaultdict(set) for name in ("archive", "object", "creator", "gap")}
    counts = Counter(invalid_knot_keys=0, invalid_color_keys=0)
    counts["cords_outside_import"] = sum(obj not in archives for obj in cords.values())
    for key, value in db.execute("SELECT cord_id, knot_value_type FROM knot"):
        counts["knot_rows"] += 1
        if not isinstance(key, int):
            counts["invalid_knot_keys"] += 1
        elif key not in cords:
            knots[key] += 1
            counts["zero_missing_knot_rows"] += value == 0
            counts["unknown_missing_knot_rows"] += value is None

    for key, obj, color, creator in db.execute("""
        SELECT cord_id, khipu_id, full_color, created_by
        FROM ascher_cord_color WHERE pcord_flag=0
    """):
        counts["color_rows"] += 1
        if not isinstance(key, int):
            counts["invalid_color_keys"] += 1
        elif key in cords:
            counts["other_object_color_rows"] += cords[key] != obj
        else:
            colors[key] += 1
            counts["empty_missing_color_rows"] += color is None or not color.strip()
            counts["unlinked_object_color_rows"] += obj not in archives
            objects[key].add(obj)
            if key in issued:
                groups["archive"][archives.get(obj) or 0].add(key)
                groups["object"][obj or 0].add(key)
                groups["creator"][creator or ""].add(key)
                groups["gap"][issued[key]].add(key)

    if set(colors) != predictions.keys():
        raise ValueError("Source color keys disagree with the forecast population")
    if counts["cords_outside_import"]:
        raise ValueError("Raw and imported cord scopes differ")
    shared = colors.keys() & knots.keys()
    counts.update(
        missing_knot_rows=knots.total(), missing_knot_ids=len(knots),
        missing_color_rows=colors.total(), missing_color_ids=len(colors),
        shared_ids=len(shared), shared_knot_rows=sum(knots[k] for k in shared),
        shared_color_rows=sum(colors[k] for k in shared), issued=len(issued),
        abstentions=len(colors) - len(issued), hits=len(issued.keys() & knots.keys()),
        primary_color_collisions=len(colors.keys() & primary),
        primary_knot_collisions=len(knots.keys() & primary),
        multiple_objects=sum(len(v) > 1 for v in objects.values()),
        issued_object_keys=len(groups["object"]), issued_creators=len(groups["creator"]),
        unlinked_issued_object_keys=len(groups["object"].keys() - archives.keys()),
        unlinked_issued_ids=sum(not objects[k].issubset(archives.keys()) for k in issued),
        issued_color_rows=sum(colors[k] for k in issued),
    )
    missed = min(knots.keys() - issued.keys(), key=lambda k: (-knots[k], k), default=None)
    return {
        "counts": dict(counts),
        "largest_missed_knot": None if missed is None else dict(cord_id=missed, rows=knots[missed]),
        "primary": compare(issued, knots),
        "omissions": omissions(issued, knots, groups),
        "post_score": diagnostics(db, cords, colors, knots),
    }


def score(db):
    predictions = checked_forecast(db)
    report = analyze(db, predictions)
    report["forecast_sha256"] = DIGEST.read_text(encoding="ascii").strip()
    payload = json.dumps(report, sort_keys=True, indent=2) + "\n"
    (ROOT / "reports/missing_cords.json").write_bytes(payload.encode("ascii"))
    print(payload, end="")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["freeze", "score"])
    args = parser.parse_args()
    require("S01")
    with closing(sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as db:
        if args.action == "freeze":
            freeze(db)
        else:
            score(db)
