"""Check tracked files on a clean checkout without downloading the corpus."""
import csv
import json
from pathlib import Path
import subprocess


MAX_BYTES = 5 * 1024 * 1024
LOCAL = ("private/", "data/raw/", "data/derived/")
SENSITIVE = {".netrc", ".npmrc", ".pypirc", ".aws", ".ssh", ".git-credentials"}
ARTIFACTS = {
    ".db", ".db3", ".sqlite", ".sqlite3", ".duckdb", ".xlsx",
    ".zip", ".7z", ".rar", ".tar", ".tgz", ".gz", ".xz", ".bz2", ".zst",
    ".pem", ".key", ".p12", ".pfx",
}


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def invalid_constant(token):
    raise ValueError(f"invalid JSON constant {token}")


def check_csv(stream):
    rows = csv.reader(stream, strict=True)
    header = [field.strip() for field in next(rows, [])]
    if not header or not all(header) or len(set(header)) != len(header):
        raise ValueError("expected a CSV header with unique, nonempty names")
    for row in rows:
        if len(row) != len(header):
            raise ValueError(f"CSV line {rows.line_num} has {len(row)} fields, expected {len(header)}")


def check_file(root, name, mode):
    path = root / name
    lower = name.casefold()
    parts = lower.split("/")
    if mode not in {"100644", "100755"} or path.is_symlink():
        raise ValueError("only regular files are allowed")
    if lower.startswith(LOCAL) or any(
        p in SENSITIVE or p == ".env" or p.startswith(".env.") for p in parts
    ):
        raise ValueError("keep local data and credentials out of Git")
    suffix = path.suffix.casefold()
    if suffix in ARTIFACTS:
        raise ValueError("remove database, workbook, archive or private key")
    if path.stat().st_size > MAX_BYTES:
        raise ValueError(f"file exceeds {MAX_BYTES} bytes")
    # A small SQLite export or ZIP workbook may have been renamed.
    with path.open("rb") as raw:
        if raw.read(16).startswith((b"SQLite format 3\0", b"PK\x03\x04")):
            raise ValueError("unexpected SQLite or ZIP content")
    if suffix in {".json", ".csv"}:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            if suffix == ".json":
                json.load(stream, object_pairs_hook=unique_object, parse_constant=invalid_constant)
            else:
                check_csv(stream)


def main():
    root = Path.cwd()
    tracked = subprocess.check_output(["git", "ls-files", "--stage", "-z"]).decode("utf8")
    errors = []
    for entry in tracked.rstrip("\0").split("\0"):
        index, name = entry.split("\t", 1)
        try:
            check_file(root, name, index.split()[0])
        except (OSError, ValueError, csv.Error) as exc:
            errors.append(f"{name!r} {exc}")
    if errors:
        raise SystemExit("\n".join(errors))
    print("Tracked files, CSV tables and JSON documents verified")


if __name__ == "__main__":
    main()
