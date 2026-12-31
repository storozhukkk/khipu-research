"""Replay a local source comparison. No downloads, OCR or khipu data."""

import csv
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = "7e60b18f83d6d72cf78f89539a69e267444bda1f5681f202026d21a276a90b7c"


def read(name):
    with (HERE / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, strict=True))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def money(p, t, g=0):
    """Integer granos under the eight-tomines accounting convention."""
    p, t, g = int(p), int(t), int(g)
    require(p >= 0 and 0 <= t < 8 and 0 <= g < 12, "Invalid currency fields")
    return (8 * p + t) * 12 + g


def table_value(cell):
    p, _, t = cell.partition(",")
    return money(p, t or 0)


def compare(rows, names):
    expected = {"Conchucos A", "Conchucos B", "Piscobamba", "Sihuas",
                "Ichohuari", "Ichopincos", "Allaucapincos"}
    require(len(rows) == 7 and {r["table4_label"] for r in rows} == expected,
            "Missing or repeated 1591 entry")
    conchucos = {}
    for r in rows:
        label = r["table4_label"]
        for field in ("tributaries", "p", "t", "fifth_p", "fifth_t", "fifth_g"):
            require(r["ms_" + field] == r["edition_" + field], f"{label} differs in {field}")
        annual = money(r["ms_p"], r["ms_t"])
        fifth = money(r["ms_fifth_p"], r["ms_fifth_t"], r["ms_fifth_g"])
        require(table_value(r["table4_1591"]) == annual, f"{label} annual amount")
        # One grano of residual after multiplication = 1/5 grano in the share.
        require(annual - 5 * fifth == (1 if label == "Allaucapincos" else 0),
                f"{label} royal fifth")
        if label.startswith("Conchucos "):
            require(r["edition_label"] == "Conchucos", label)
            conchucos[label[-1]] = r

    require(len(names) == 4 and {n["holder_normalized"] for n in names} ==
            {"Juan de Mori", "Valentín Pardavé", "Captain Estupiñán", "Catalina de Mori"},
            "Incomplete named comparison")
    outcome = {}
    values = {}
    for n in names:
        name, year = n["holder_normalized"], n["table4_year"]
        pair = (n["table4_A"], n["table4_B"])
        require(values.setdefault(year, pair) == pair, f"Conflicting table 4 rows for {year}")
        annual = money(n["annual_p"], n["annual_t"])
        matches = [k for k in "AB" if table_value(n["table4_" + k]) == annual]
        require(len(matches) == 1, f"{name} lacks a unique amount in {year}")
        key = matches[0]
        if year == "1591":
            r = conchucos[key]
            require(n["witness"] == "Seville" and n["pdf_page"] == r["ms_image"]
                    and name == r["ms_conchucos_holder"] and n["tributaries"] == r["ms_tributaries"]
                    and all(n["table4_" + k] == conchucos[k]["table4_1591"] for k in "AB"),
                    f"{name} manuscript link")
        else:
            require(year == "1561" and n["witness"] == "Hampe", f"{name} witness")
        outcome[year, key] = (name, n["table3_key"])
    require(set(outcome) == {(year, k) for year in ("1561", "1591") for k in "AB"},
            "Incomplete year comparison")
    return outcome


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    require(hashlib.sha256((HERE / "scope.txt").read_bytes()).hexdigest() == PLAN,
            "Local scope changed")
    result = compare(read("assessments.csv"), read("holders.csv"))
    print("7/7 annual amounts agree under the pesos/tomines reading.")
    print("Both Conchucos royal fifths are exact. Allaucapincos differs by 1/5 grano.")
    for (year, key), (name, given) in sorted(result.items()):
        print(f"{year} table 4 {key}  {name}  table 3 {given or 'unlisted'}")
    require(result["1561", "A"][1] == "A" and result["1561", "B"][1] == "B"
            and result["1591", "B"] == ("Catalina de Mori", "A")
            and result["1591", "A"] == ("Captain Estupiñán", ""),
            "Attribution changed. Revisit the written conclusion.")
