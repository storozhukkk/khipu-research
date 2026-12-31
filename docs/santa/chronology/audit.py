"""Reconcile Santa Valley records and check a single calendar year offline."""

import argparse
import csv
import hashlib
import json
from contextlib import closing
from itertools import groupby
from math import hypot
from pathlib import Path
import sqlite3

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
YEAR = 1670
CURVES = ("shcal20", "intcal20")
CURVE_SHA256 = "1154de5381b67292f297d8af78bb9843449691ecfb3b7a6e563059cc3429d7eb"
EXTRACTS = {
    "objects.csv": "3013fd83da54db63a65a520a448e4c8da87258f09e1d14aa0a9f3f304aab7310",
    "permit-2023.csv": "03219c782cdfd6c93f8575c1f4cc2be12a4fb6d8082213fb12c1bdc0f3e54bf0",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def read_curves(directory):
    """Verify only the calendar BP grid used in the original pointwise check."""
    grid = range(280, 381)
    curves = {}
    for name in CURVES:
        path = directory / f"{name}.14c"
        curve = {}
        # Citation comments can use different encodings. Parse only numeric rows.
        with path.open(encoding="utf-8-sig", errors="surrogateescape", newline="") as stream:
            for row in csv.reader(stream):
                if not row or row[0].startswith("#"):
                    continue
                bp = int(row[0])
                if bp not in grid:
                    continue
                require(len(row) >= 3, f"Missing measurement in {name} at {bp} cal BP")
                year = 1950 - bp
                require(year not in curve, f"Duplicate in {name} at {bp} cal BP")
                mean, sd = int(row[1]), int(row[2])
                require(sd > 0, f"Invalid uncertainty in {name} at {bp} cal BP")
                curve[year] = (mean, sd)
        require(len(curve) == len(grid), f"Incomplete {name} grid at 280–380 cal BP")
        curves[name] = curve

    lines = ["cal_bp,shcal20_bp,shcal20_sd,intcal20_bp,intcal20_sd"]
    for bp in grid:
        values = [bp, *curves["shcal20"][1950 - bp], *curves["intcal20"][1950 - bp]]
        lines.append(",".join(map(str, values)))
    canonical = ("\n".join(lines) + "\n").encode("ascii")
    require(hashlib.sha256(canonical).hexdigest() == CURVE_SHA256, "Curve values changed")
    return curves


def read_inputs(directory):
    for name, digest in EXTRACTS.items():
        canonical = (HERE / name).read_text(encoding="utf-8").encode("utf-8")
        require(hashlib.sha256(canonical).hexdigest() == digest, f"Check source for {name}")
    objects = rows(HERE / "objects.csv")
    require([r["kh"] for r in objects] == [f"KH{i:04}" for i in range(323, 329)], "Object set")
    require(len({r["ur"] for r in objects}) == 6, "Duplicate UR code")
    require({int(r["radicati"]) for r in objects} == set(range(1, 7)), "Radicati codes")
    dates = ("lab", "bp", "sd", "first_start", "first_end", "second_start", "second_end")
    for r in objects:
        if r["status"] == "no_row_2014":
            require(all(r[k] == "" for k in dates), "Do not fill an unlinked row")
        else:
            require(r["status"] == "linked_2014" and all(r[k] for k in dates), r["kh"])
            require(int(r["sd"]) > 0 and int(r["bp"]) > 0, r["lab"])
    linked = [r for r in objects if r["lab"]]
    require(len(linked) == len({r["lab"] for r in linked}) == 4, "Expected four lab IDs")
    return objects, linked, read_curves(directory)


def check_sources(objects, raw):
    """Check IDs, including ambiguous short labels. Do not assign any 2023 Q code."""
    files = {"khipu.db", "connections.csv"}
    manifest = json.loads((ROOT / "data/manifest.json").read_text(encoding="utf-8"))
    hashes = {e["name"]: e["sha256"] for e in manifest if e["name"] in files}
    require(set(hashes) == files, "Missing input digest")
    for name, expected in hashes.items():
        with (raw / name).open("rb") as stream:
            require(hashlib.file_digest(stream, "sha256").hexdigest() == expected, name)
    url = (raw / "khipu.db").resolve().as_uri() + "?mode=ro&immutable=1"
    with closing(sqlite3.connect(url, uri=True)) as db:
        actual = db.execute("""
            SELECT okr_num, investigator_num, museum_num FROM khipu_main
            WHERE okr_num BETWEEN 'KH0323' AND 'KH0328' ORDER BY okr_num
        """).fetchall()
    require(actual == [(r["kh"], r["ur"], r["radicati"]) for r in objects], "S01 mismatch")
    index = rows(raw / "connections.csv")
    differences = {}
    for r in objects:
        key = r["kh"] + " = " + r["ur"]
        refs = {}
        for a in index:
            ref = a["LitREF"]
            if ref not in {"CHER_2014_01", "FITZ_2024_02", "RADI_1964_01", "URTN_2017_01"}:
                continue
            if a["KFG_Khipu_Code"] == key:
                require(ref not in refs, f"Check duplicate {ref} for {key}")
                refs[ref] = a["Author_Code"].strip()
        expected = "UR" + str(int(r["ur"][2:])) if r["lab"] else None
        require(refs.get("CHER_2014_01") == expected, key)
        require(refs["FITZ_2024_02"] == "Radicati " + r["radicati"], key)
        require(refs["RADI_1964_01"].split(" (")[0] == "Quipu No. " + r["radicati"], key)
        if refs["URTN_2017_01"] != r["ur"] + " / Rad" + r["radicati"]:
            differences[r["kh"]] = refs["URTN_2017_01"]
    return differences


def published_years(r):
    a, b, c, d = (int(r[k]) for k in ("first_start", "first_end", "second_start", "second_end"))
    require(a <= b < c <= d, "Check printed intervals")
    return set(range(a, b + 1)) | set(range(c, d + 1))


def spans(years):
    out = []
    for _, block in groupby(enumerate(sorted(years)), lambda p: p[1] - p[0]):
        values = [v for _, v in block]
        out.append([values[0], values[-1]])
    return out


def compare(r, curve):
    """No calibration or inference about the year of use. Compare unrounded scores."""
    bp, sd = int(r["bp"]), int(r["sd"])
    scores = {year: abs(bp - mean) / hypot(sd, error) for year, (mean, error) in curve.items()}
    near = max((y for y, z in scores.items() if y < YEAR and z <= 2), default=None)
    return {"z_abs": round(scores[YEAR], 3), "within_two_sd": scores[YEAR] <= 2,
            "nearest_earlier_in_window_ce": near}


def chronology(objects, linked, curves):
    dates = {r["kh"]: published_years(r) for r in linked}
    results = {}
    for r in linked:
        years = dates[r["kh"]]
        results[r["kh"]] = {
            "lab": r["lab"], "printed_ranges_ce": spans(years),
            "year_in_printed_ranges": YEAR in years,
            "minimum_distance_years": min(abs(YEAR - y) for y in years),
            "point_checks": {k: compare(r, curve) for k, curve in curves.items()},
        }
    return {
        "test_year_ce": YEAR, "linked_objects": len(linked), "objects": len(objects),
        "groups_on_linked_objects": sum(int(r["groups"]) for r in linked),
        "groups_total": sum(int(r["groups"]) for r in objects),
        "no_linked_row_2014": [r["kh"] for r in objects if not r["lab"]],
        "conditional_shared_years_ce": spans(set.intersection(*dates.values())),
        "at_test_year_bp_sd": {k: curve[YEAR] for k, curve in curves.items()},
        "determinations": results,
    }


def previous_results():
    def reports(stem):
        base = ROOT / "reports" / stem
        data = [{k: int(v) for k, v in row.items()} for row in rows(base.with_suffix(".csv"))]
        return data, json.loads(base.with_suffix(".json").read_text(encoding="utf-8"))

    first, e08 = reports("santa_alignment")
    second, e17 = reports("santa_errors")
    omissions = list(range(1, 55))
    require(sorted(r["omitted"] for r in first) == omissions and len(second) == 108, "Omissions")
    require(e08["parents"] == 54 and e08["candidates"] == e17["maps"] == 54 * 53 * 2, "Frame")
    counts = {k: sum(r[k] for r in first) for k in ("at_least_50", "improved", "tied", "worse")}
    counts["cases"] = 54 * 53
    require(counts == e08["added"], "E08 totals")
    robust = sum(r["added_min"] >= 50 for r in first)
    require(robust == e08["omissions_at_least_50"]["added_min"], "E08 robustness")
    require(e17["e08"] == dict(cases=counts["cases"], fixed_50=counts["at_least_50"]), "E17 control")
    out = {"kh": "KH0324", "E08": dict(counts, robust_omissions=robust)}
    for budget, label in ((1, "one"), (2, "two")):
        selected = [r for r in second if r["budget"] == budget]
        require(sorted(r["omitted"] for r in selected) == omissions, label)
        totals = {k: sum(r[k] for r in selected) for k in e17[label]}
        require(totals == e17[label] and totals["cases"] == 54 * 53 * 52 // 2, label)
        out["E17_allow_" + label] = totals
    return out


def timeline(objects):
    """Draw printed ranges only. Keep blank rows visible and separate from the axis."""
    def x(year):
        return 236 + (year - 1450) * 3.1

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 504" role="img" '
        'aria-labelledby="title desc" font-family="Arial, sans-serif" fill="#123c40">',
        '<title id="title">Santa Valley khipus and the Christmas 1670 levy</title>',
        '<desc id="desc">Four published two-sigma ranges end before 1670. '
        'Two khipus have no row in the 2014 table. The dates concern material.</desc>',
        '<rect width="1080" height="504" rx="12" fill="#faf8f0"/>',
        '<text x="32" y="38" font-size="14" font-weight="bold" letter-spacing="2">'
        'SANTA VALLEY  /  SIX KHIPUS</text>',
        '<text x="32" y="82" font-size="31" font-family="Georgia, serif">'
        'When did the sampled fibres form?</text>',
        '<text x="32" y="111" font-size="16">Bars show the separate calendar ranges '
        'printed at 2σ. They do not date the tying of knots.</text>',
        '<text x="32" y="153" font-size="14" font-weight="bold">Object  /  Radicati</text>',
        '<text x="1048" y="153" text-anchor="end" fill="#973c22" '
        'font-size="16" font-weight="bold">1670 levy</text>',
        '<path d="M32 164H1048 M32 428H1048" stroke="#c0cdc6"/>',
    ]
    for year in range(1450, 1651, 50):
        parts.append(f'<path d="M{x(year)} 164V415" stroke="#d4dbd4"/>')
        parts.append(f'<text x="{x(year)}" y="153" text-anchor="middle" '
                     f'font-size="14">{year}</text>')
    parts.append(f'<path d="M{x(YEAR)} 143V415" stroke="#973c22" stroke-width="2.5" '
                 'stroke-dasharray="5 4"/>')
    for i, r in enumerate(objects):
        y = 188 + 41 * i
        parts.append(f'<text x="32" y="{y + 5}" font-size="16" font-weight="bold">'
                     f'{r["kh"]}  /  {r["radicati"]}</text>')
        if not r["lab"]:
            parts.append(f'<text x="256" y="{y + 5}" fill="#56686b" font-size="15">'
                         'No linked row in the 2014 table</text>')
            continue
        years = published_years(r)
        for a, b in spans(years):
            parts.append(f'<rect x="{x(a):.1f}" y="{y - 8}" width="{x(b)-x(a):.1f}" '
                         f'height="16" rx="3" fill="#136c6a"><title>{a}–{b} CE</title></rect>')
        parts.append(f'<text x="{x(max(years)) + 8:.1f}" y="{y + 5}" '
                     f'font-size="15">{max(years)}</text>')
    parts.extend([
        '<text x="32" y="458" font-size="15">Cherkinsky and Urton (2014), table 1, p. 34. '
        'Object identifiers follow FitzPatrick (2024), table 1.</text>',
        '<text x="32" y="482" font-size="14" fill="#56686b">'
        'Years CE. The numbers beside the bars mark the last printed endpoint. '
        'The two museum ranges have no verified object labels here.</text>',
        '</svg>',
    ])
    return "\n".join(parts) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--curves", type=Path, required=True, metavar="DIR",
                        help="Directory containing shcal20.14c and intcal20.14c")
    parser.add_argument("--raw", type=Path, help="Optional local S01 and S04 directory")
    parser.add_argument("--write", action="store_true", help="Regenerate local summary")
    args = parser.parse_args()
    try:
        objects, linked, curves = read_inputs(args.curves)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    output = chronology(objects, linked, curves)
    output["structural_checks"] = previous_results()
    if args.raw:
        differences = check_sources(objects, args.raw)
        print("S01 and S04 checked. S04 URTN_2017_01 short-label differences:", differences)
    artifacts = {"audit.json": json.dumps(output, indent=2, ensure_ascii=True) + "\n",
                 "timeline.svg": timeline(objects)}
    for name, content in artifacts.items():
        target = HERE / name
        if args.write:
            target.write_text(content, encoding="utf-8", newline="\n")
        else:
            require(target.read_text(encoding="utf-8") == content, f"Review changes to {name}")
    print("Santa chronology and E08/E17 aggregates checked.")


if __name__ == "__main__":
    main()
