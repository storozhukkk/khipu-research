"""Verify pinned inputs before parsing. Run from any directory with Python 3.11+."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
DERIVED = ROOT / "data/derived"
LOCK = json.loads((ROOT / "data/manifest.json").read_text(encoding="utf8"))
KFG_INTERVAL = 10


def verify(path, entry):
    with path.open("rb") as f:
        actual = hashlib.file_digest(f, "sha256").hexdigest()
    if actual != entry["sha256"]:
        raise ValueError(f"{entry['name']}: expected {entry['sha256']}, got {actual}. "
                         "Do not replace the snapshot. Review upstream changes first.")


def require(*ids, download=False):
    RAW.mkdir(parents=True, exist_ok=True)
    fetched_kfg = False
    for entry in LOCK:
        if ids and entry["source"] not in ids:
            continue
        path = RAW / entry["name"]
        if download and not path.exists():
            options = []
            if entry["source"] == "S03":
                # Allow a full pause after curl returns, including after a successful retry.
                options = ["--connect-timeout", "15", "--retry-delay", str(KFG_INTERVAL)]
                if fetched_kfg:
                    time.sleep(KFG_INTERVAL)
                fetched_kfg = True
            print("Fetching", path.name, flush=True)
            with tempfile.TemporaryDirectory(dir=RAW) as tmp:
                target = Path(tmp) / path.name
                subprocess.run(["curl", "-q", "-fsSL", "--proto", "=https", "--retry", "2",
                                "--max-time", "240", *options, "-o", str(target), entry["url"]], check=True)
                verify(target, entry)
                if not path.exists():
                    target.rename(path)
        if not path.is_file():
            raise FileNotFoundError(f"{path.name} missing. Run python scripts/inputs.py --fetch")
        verify(path, entry)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="Download missing files only")
    parser.add_argument("sources", nargs="*", help="Optional source IDs, e.g. S01 S02")
    args = parser.parse_args()
    if set(args.sources) - {x["source"] for x in LOCK}:
        parser.error("Unknown source ID")
    require(*args.sources, download=args.fetch)
    print("Verified SHA-256 for all selected files.")
