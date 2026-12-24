"""E26. Recount the four published groups on B/8707 from S01 and S02."""
from collections import defaultdict
from contextlib import closing
from hashlib import sha256
from io import BytesIO
import json
import sqlite3
from zipfile import ZipFile

from build import xlsx_rows
from inputs import RAW, ROOT, require

# Hyland number -> S01 ordinal of the following top. See experiments/E26-map.md.
TOPS = {1: 58, 6: 24, 7: 15, 8: 8}
POSITIONS = {p for t in TOPS.values() for p in range(t - 6, t + 1)}
EARLIER = 2  # Locke p. 44, group A, 6a. Hyland p. 176, note 5.
SEAL = ROOT / "experiments/E26-forecast.sha256"


def records():
    require("S01", "S02")
    with ZipFile(RAW / "kfg-2024.zip") as archive:
        path, = [p for p in archive.namelist() if p.endswith("/data/KFG_DB_Excel/UR186.xlsx")]
        with ZipFile(BytesIO(archive.read(path))) as book:
            info = {r["A"] for r in xlsx_rows(book, 2)}
            rows = {r["A"]: r for r in xlsx_rows(book, 5)}
    if not {"OKR_Name:KH0424", "Museum Number:B/8707"} <= info:
        raise ValueError("Wrong UR186 workbook")
    if any(name.startswith("p7s") for name in rows):
        raise ValueError("Revisit missing subsidiary")

    with closing(sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as db:
        (kid,), = db.execute("""
            SELECT khipu_id FROM khipu_main
            WHERE okr_num='KH0424' AND investigator_num='UR186' AND museum_num='B/8707'
        """)
        boundaries = set(db.execute("""
            SELECT beg_cord, end_cord, grouping_class FROM cord_cluster
            WHERE khipu_id=? AND cluster_level=1
        """, (kid,)))
        for t in TOPS.values():
            if not {(t - 6, t - 1, ""), (t, t, "T")} <= boundaries:
                raise ValueError("Unexpected Huando boundaries")
        if db.execute("""
            SELECT 1 FROM cord parent JOIN cord child ON child.pendant_from=parent.cord_id
             AND child.khipu_id=parent.khipu_id AND child.cord_level=2
            WHERE parent.khipu_id=? AND parent.cord_level=1 AND parent.cord_ordinal=7
        """, (kid,)).fetchone():
            raise ValueError("Revisit p7 attachment")

        clusters = defaultdict(list)
        for p, end, face, note, start, value in db.execute("""
            SELECT c.cord_ordinal, c.termination, c.attachment_type, c.cord_notes,
                   s.start_pos, sum(k.knot_value_type)
            FROM cord c LEFT JOIN knot_cluster s USING(cord_id)
            LEFT JOIN knot k ON k.cord_id=c.cord_id AND k.cluster_id=s.cluster_id
            WHERE c.khipu_id=? AND c.cord_level=1
            GROUP BY c.cord_id, s.cluster_id ORDER BY c.cord_ordinal, s.ordinal
        """, (kid,)):
            if p not in POSITIONS:
                continue
            row = rows[f"p{p}"]
            if (end, face) != (row["F"], row["C"]):
                raise ValueError(f"Conflicting physical record at p{p}")
            if p == 7 and ("36.0" not in note or start == 36 or note != row["L"]):
                raise ValueError("Check the loop annotation before proceeding")
            if (end == "B") != (p in (4, 15)):
                raise ValueError(f"Check preservation at p{p}")
            if value is not None:
                clusters[p].append(value)

    # Empty S01 lists are left unknown. Only an explicit S02 zero supplies a scalar.
    missing = {p for p in POSITIONS if not clusters[p]}
    if missing != {13, 22}:
        raise ValueError("Revisit the unrecorded knots")
    for p in POSITIONS:
        row = rows[f"p{p}"]
        if p in missing:
            if row.get("D") or int(row["I"]) != 0:
                raise ValueError(f"Expected explicit workbook zero at p{p}")
            clusters[p] = [int(row["I"])]
        elif sum(clusters[p]) != int(row["I"]):
            raise ValueError(f"Conflicting edition values at p{p}")
    return clusters


def split(cords, group, lower_positions):
    upper, lower = [], []
    for p in range(TOPS[group] - 6, TOPS[group]):
        values = cords[p]
        if not values:
            raise ValueError(f"Missing input at p{p}")
        if p in lower_positions:
            upper.append(sum(values[:-1]))
            lower.append(values[-1])
        else:
            upper.append(sum(values))
            lower.append(0)
    return upper, lower


def grid(upper, lower, earlier):
    choices = {"unavailable": None, "add": earlier, "subtract": -earlier}
    return {
        operation: {
            label: None if subtotal is None or term is None else subtotal + term
            for label, term in choices.items()
        }
        for operation, subtotal in {
            "add": upper + lower, "subtract": upper - lower, "separate": None
        }.items()
    }


def signed(upper, lower):
    return {"upper": upper, "lower": lower, "add": upper + lower, "subtract": upper - lower}


def forecast(cords):
    upper, lower = split(cords, 8, {2, 3, 5, 7})
    upper_sum, lower_sum = sum(upper), sum(lower)
    group8 = {
        "diagnostics": signed(upper_sum, lower_sum),
        "grid": grid(upper_sum, lower_sum, EARLIER),
    }

    upper, lower = split(cords, 7, {9, 10, 11, 12, 14})
    edition = signed(sum(upper), sum(lower))
    # Changes in the worked list on p. 176 (note 6), before either sign is applied.
    upper[5] = 20
    lower[1] = 2
    return {
        "controls": {str(g): sum(sum(cords[p]) for p in range(t - 6, t))
                     for g, t in TOPS.items() if g in (1, 6)},
        "group7": {"s02": edition, "hyland": signed(sum(upper), sum(lower))},
        "group8": group8,
    }


def digest(predictions):
    payload = json.dumps(predictions, sort_keys=True, separators=(",", ":"))
    return sha256(payload.encode("ascii")).hexdigest()


def score_grid(predictions, top):
    cells = {}
    counts = dict(hit=0, miss=0, indeterminate=0, unscored=0)
    compatible = []
    for lower, row in predictions.items():
        cells[lower] = {}
        for subsidiary, prediction in row.items():
            residual = None if prediction is None else prediction - top
            if lower == "separate":
                status = "unscored"
            elif subsidiary == "unavailable":
                status = "indeterminate"
            elif residual == 0:
                status = "hit"
                compatible.append({"lower": lower, "subsidiary": subsidiary})
            else:
                status = "miss"
            counts[status] += 1
            cells[lower][subsidiary] = {
                "prediction": prediction, "residual": residual, "status": status,
            }
    return {"grid": cells, "counts": counts, "compatible": compatible}


def score(predictions, cords):
    seal = digest(predictions)
    if seal != SEAL.read_text(encoding="ascii").strip():
        raise ValueError("Changed E26 forecast")
    tops = {str(g): sum(cords[p]) for g, p in TOPS.items()}
    controls = {
        group: {"prediction": value, "top": tops[group], "residual": value - tops[group]}
        for group, value in predictions["controls"].items()
    }
    # Hyland p. 176 and the broken termination allow any final digit.
    base = tops["7"]
    seven = {"min": base, "max": base + 9}
    for source, values in predictions["group7"].items():
        seven[source] = {
            **values,
            "compatible": [op for op in ("add", "subtract") if base <= values[op] <= base + 9],
        }

    top = tops["8"]
    eight = predictions["group8"]
    diagnostics = eight["diagnostics"]
    return {
        "forecast_sha256": seal,
        "controls": controls,
        "group7": seven,
        "group8": {
            "top": top,
            "lower": diagnostics["lower"],
            "historical_subsidiary": EARLIER,
            "diagnostics": {
                key: {"subtotal": diagnostics[key], "difference": diagnostics[key] - top}
                for key in ("upper", "add", "subtract")
            },
            **score_grid(eight["grid"], top),
        },
    }


if __name__ == "__main__":
    cords = records()
    report = score(forecast(cords), cords)
    (ROOT / "reports/huando.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    print("E26 group 8:", report["group8"]["counts"])
