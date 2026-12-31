"""Rebuild the two Inkawasi alignments in memory and check the original outputs."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from scripts.inputs import LOCK, require as verify_inputs

from .align import run
from .extract import gather, require

DOCS = Path(__file__).resolve().parents[3] / "docs" / "inkawasi" / "alignment"
PUBLIC = ("alignments.csv", "stability.json")


def replay():
    pins = json.loads((DOCS / "fingerprints.json").read_bytes())
    sources = {
        entry["name"]: entry["sha256"] for entry in LOCK if entry["source"] in ("S01", "S02")
    }
    require(
        sources == pins["input_sha256"], "The manifest no longer matches the local source versions"
    )
    verify_inputs("S01", "S02")

    def check(name, body):
        require(
            sha256(body).hexdigest() == pins["derived_sha256"][name], f"Digest mismatch in {name}"
        )

    tables = gather()
    for name, body in tables.items():
        check(name, body)
    results = run(json.loads(tables["structure.json"]))
    for name, body in results.items():
        check(name, body)
    for name in PUBLIC:
        require(results[name] == (DOCS / name).read_bytes(), f"Published results differ in {name}")
    outputs = tables | results
    require(outputs.keys() == pins["derived_sha256"].keys(), "Incomplete replay")
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--show",
        choices=(
            "records.json",
            "groups.csv",
            "paths.csv",
            "structure.json",
            "partners.csv",
            *PUBLIC,
        ),
        help="Print one verified table to standard output for local inspection",
    )
    args = parser.parse_args()
    outputs = replay()
    if args.show:
        sys.stdout.buffer.write(outputs[args.show])
    else:
        print(
            "Verified all seven derived tables, including 96 comparisons and both stability summaries."
        )


if __name__ == "__main__":
    main()
