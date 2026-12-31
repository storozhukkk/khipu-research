"""Check the frozen archive extracts offline. No live searches or source downloads."""

import argparse
import csv
import hashlib
import re
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent

# PDF page, tributaries, persons, annual pesos and tomines. A blank is not zero.
EXTRACTS = {
    "miranda-mori": (258, 760, 4759, "", ""),
    "miranda-pardave": (258, 873, 5710, "", ""),
    "morales-estupinan": (365, 882, "", 3281, 2),
    "morales-mori": (366, 760, "", 2831, 2),
    "pallasca-local": (315, 339, 2670, "", ""),
    "pallasca-expanded": (316, 339 + 85, "", "", ""),
    "chaves-san-juan": (321, 167, "", "", ""),
    "corongo-leaders": (323, 167 + 244, 1684, "", ""),
    "corongo-pardaver": (323, 244, "", "", ""),
    "corongo-parish": (324, "", 1592, "", ""),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(filename, key):
    with (HERE / filename).open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream, strict=True))
    require(all(None not in r and None not in r.values() for r in rows), f"Ragged {filename}")
    indexed = {r[key]: r for r in rows}
    require(len(indexed) == len(rows) and "" not in indexed, f"Duplicate or blank {key}")
    return indexed


def check_records(sources):
    records = read("records.csv", "id")
    require(records.keys() == EXTRACTS.keys(), "Unexpected or missing record")
    fields = ("tributaries", "persons", "annual_pesos", "annual_tomines")
    context = ("date_basis", "scope", "source_type", "access_path", "reference_chain", "locator", "limits")
    documents = {"miranda": "arch-maurtua.pdf", "morales": "arch-seville.pdf"}
    for key, (page, *values) in EXTRACTS.items():
        row = records[key]
        require([row[f] for f in fields] == list(map(str, values)), f"Check values in {key}")
        require(all(row[f].strip() for f in context), f"Incomplete citation in {key}")
        source = documents.get(key.split("-")[0], "mogrovejo.pdf")
        require(row["url"] == sources[source]["source_url"] + f"#page={page}", f"Check link in {key}")


def check_queries():
    queries = read("queries.csv", "term")
    hits = {
        "Pallasca": ("7", "1646-07-20"), "Apallasca": ("1", "1808-02-04"),
        "Corongo": ("3", "1694-07-01"), "Conchucos": ("68", "1637-08-26"),
        "Tauca": ("3", "1657-10-16"), "Llapo": ("1", "1741-01-23"),
        "Huandoval": ("2", "1698-02-26"), "Recuay": ("11", "1786-11-22"),
        '"Juan de Llano"': ("3", "1678-05-29"),
    }
    require(len(queries) == 29 and hits.keys() <= queries.keys(), "Check catalogue coverage")
    for term, row in queries.items():
        require(row["as_of"] == "2026-12-31", f"Wrong search date for {term}")
        require(parse_qs(urlsplit(row["url"]).query).get("sq0") == [term], f"Check query for {term}")
        observed = row["descriptions"], row["earliest_displayed_start"]
        require(observed == hits.get(term, ("0", "")), f"Check count and earliest date for {term}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, help="Also verify the 13 PDFs in this directory")
    cache = parser.parse_args().cache
    scope = (HERE / "scope.txt").read_text(encoding="utf-8").encode("utf-8")
    require(hashlib.sha256(scope).hexdigest() ==
            "8e660fa67140e7d589a55b9fb048ce5586d7bc1c0db21eb83e7b26479ae46a3f", "Scope changed")
    sources = read("checksums.csv", "local_file")
    require(len(sources) == len({r["sha256"] for r in sources.values()}) == 13, "Check PDF coverage")
    for name, row in sources.items():
        require(re.fullmatch(r"[a-z0-9-]+\.pdf", name), f"Invalid filename {name}")
        require(re.fullmatch(r"[0-9a-f]{64}", row["sha256"]), f"Invalid digest for {name}")
        require(row["source_url"].startswith("https://"), f"Missing public link for {name}")
        if cache:
            with (cache / name).open("rb") as stream:
                require(hashlib.file_digest(stream, "sha256").hexdigest() == row["sha256"], f"Changed {name}")
    check_records(sources)
    check_queries()
    print("Verified scope, 10 records, 29 catalogue searches and 13 source entries.")
    print("All 13 PDF digests match." if cache else "PDF contents not checked. Use --cache to verify.")


if __name__ == "__main__":
    main()
