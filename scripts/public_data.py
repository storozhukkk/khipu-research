"""Read named files in the public checkout without following links."""
import csv
import json


def public_file(root, name):
    path = root / name
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"Expected a regular file at {name}")
    return path


def read_json(root, name):
    return json.loads(public_file(root, name).read_text(encoding="utf8"))


def rows(root, name):
    with public_file(root, name).open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream, strict=True)
