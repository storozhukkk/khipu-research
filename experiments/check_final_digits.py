"""Recount E07 from raw S01 knot rows with SQLite window weights."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from inputs import RAW, ROOT, require


def check(label, observed, expected):
    if observed != expected:
        raise ValueError(f"E07 {label}: report {observed!r} differs from source {expected!r}")


def verify(db, report):
    def accession(code):
        return "".join(x for x in (code or "").upper() if x.isascii() and x.isalnum())

    db.create_function("accession", 1, accession)
    db.executescript("""
        CREATE TEMP TABLE candidate AS
        SELECT khipu_id, okr_num, accession(museum_num) code,
               count(*) OVER (PARTITION BY accession(museum_num)) copies
        FROM khipu_main WHERE okr_num != 'KH0473';

        CREATE TEMP TABLE readings AS
        SELECT m.okr_num kh, c.termination ending, sum(k.knot_value_type) v,
               min(k.knot_value_type) low, c.cord_id
        FROM candidate m JOIN cord c USING (khipu_id) LEFT JOIN knot k USING (cord_id)
        WHERE c.cord_level=1 AND m.copies=1 AND m.code GLOB '*[0-9]*'
        GROUP BY c.cord_id;

        CREATE TEMP VIEW eligible AS
        SELECT * FROM readings WHERE v BETWEEN 23 AND 992 AND low > 0;
    """)
    unique, = db.execute("SELECT count(*) FROM candidate WHERE copies=1 AND code GLOB '*[0-9]*'").fetchone()
    check("identified", report["identity"]["unique"], unique)
    check("abstentions", report["primary"]["records"] + report["primary"]["abstained"], unique)
    inventory = {}
    for end, state, n in db.execute("""
        SELECT coalesce(nullif(ending,''),'unknown'), CASE
          WHEN v IS NULL THEN 'no_knot' WHEN v=0 THEN 'zero_sum'
          WHEN v BETWEEN 23 AND 992 THEN iif(low=0,'mixed_in_range','in_range')
          ELSE iif(low=0,'mixed_outside','outside') END, count(*)
        FROM readings GROUP BY 1,2
    """):
        inventory.setdefault(end, {})[state] = n
    check("inventory", report["terminations"], inventory)

    for label, ends in (("primary", "K"), ("pooled_cords", "K"), ("pooled_distinct", "K"),
                        ("broken_or_cut", "BC"), ("including_damage", "KBC")):
        # Keep a separate row per cord for the pooled-cord comparison.
        query = """
            WITH sample AS (
                SELECT DISTINCT kh, v, CASE WHEN ? THEN cord_id END id
                FROM eligible WHERE instr(?, ending)>0 AND ending<>''
            ), weighted AS (
                SELECT kh, v%10 d, count(*) OVER (PARTITION BY kh) n FROM sample
            )
            SELECT d, count(*), sum(1.0/n) FROM weighted GROUP BY d
        """
        counts, weight = [0] * 10, [0.] * 10
        for d, n, w in db.execute(query, (label == "pooled_cords", ends)):
            counts[d], weight[d] = n, w
        result = report[label]
        check(label + " records", result["records"], round(sum(weight)))
        check(label + " values", result["readings"], sum(counts))
        mass = counts if label.startswith("pooled") else weight
        p = [x / sum(mass) for x in mass]
        ratio = (p[9] / p[1]) / (p[4] / p[6])
        excess = p[0] - (p[8] + p[2]) / 2
        check(label + " C/W", result["cw"], round(ratio, 8))
        check(label + " zero", result["excess"], round(excess, 8))
        if label in {"primary", "pooled_cords", "broken_or_cut"}:
            check(label + " counts", result["counts"], counts)
            check(label + " shares", result["shares"], [round(x, 8) for x in p])
            check(label + " baseline", result["flanks"], round((p[8] + p[2]) / 2, 8))
        if label == "primary":
            check("nine forecast", result["nine_pass"], ratio <= 0.85)
            check("zero forecast", result["zero_pass"], excess >= 0.02)


if __name__ == "__main__":
    require("S01")
    data = json.loads((ROOT / "reports/final_digits.json").read_text(encoding="utf8"))
    with closing(sqlite3.connect((RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as db:
        verify(db, data)
    print("E07 verified the inventory, forecast and five weighted or pooled profiles.")
