"""Search the curated catalogue, the KBCR index and the external research log locally."""
import argparse
import csv
import re
import sqlite3
import sys

from build import DB
from inputs import ROOT


def search(query, area, original=False):
    token = query.casefold()
    if area == "catalog":
        for path in sorted((ROOT / "catalog").glob("*.csv")):
            with path.open(encoding="utf-8-sig", newline="") as f:
                for row in csv.DictReader(f):
                    if token in " ".join(row.values()).casefold():
                        title = row.get("claim") or row["work"]
                        yield f"{row['id']} {title}\n  {row.get('sources') or row['url']}"
        return
    db = sqlite3.connect(DB.as_uri()+"?mode=ro", uri=True)
    try:
        if area == "prior":
            for label, body, url in db.execute("SELECT id,body,link FROM prior ORDER BY line"):
                # Accept both the source identifier and its Latin transliteration.
                label = "G" + label[1:]
                if re.fullmatch(r"[g\u0433]\d+", token):
                    if token[1:] != label[1:]:
                        continue
                elif token not in body.casefold():
                    continue
                text = " ".join(body.split())[:210] if original else "khipu-links research log"
                yield f"{label} {text}\n  {url}"
        if area == "kbcr":
            sql = """SELECT l.ref,l.year,l.authors,l.title,group_concat(DISTINCT m.code)
                     FROM literature l LEFT JOIN mentions m USING(ref)
                     GROUP BY l.ref ORDER BY l.year DESC,l.ref"""
            for ref, year, authors, title, codes in db.execute(sql):
                if token in " ".join((ref, year, authors, title, codes or "")).casefold():
                    yield f"{ref} {year} {authors[:110]} — {title}"
    finally:
        db.close()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("query")
    p.add_argument("--in", choices=("all", "catalog", "prior", "kbcr"), default="all", dest="area")
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--original", action="store_true", help="Include original-language excerpts from the external log")
    opts = p.parse_args()
    for area in ("catalog", "kbcr", "prior") if opts.area == "all" else (opts.area,):
        result = list(search(opts.query, area, opts.original))
        print(f"[{area}] {len(result)}")
        for entry in result[:opts.limit]:
            print(entry)
