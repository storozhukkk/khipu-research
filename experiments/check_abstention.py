"""E13. Verify each slot from raw S01 by counting stronger or equal controls."""
from contextlib import closing
import csv
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
sys.path.insert(0, str(ROOT / "scripts"))
from check_reading_repair import PAIRS, check, neighbors, raw, solve
from inputs import require

METHODS = ("frequency", "paired")
VIEWS = ("original", "filtered", "grouped", "matched", "silent")


def source(db):
    frames = {}
    for name, pairs in PAIRS.items():
        targets, references = {}, {}
        for a, b in pairs:
            seq = raw(db, a)
            if a == 192:
                seq = seq[:104] if b == 470 else seq[127:223]
            references[b] = neighbors(seq[::-1] if b == 242 else seq)
            targets[b] = raw(db, b)
        frames[name] = targets, references
    return frames


def variants(clean):
    yield clean, None
    for kh in sorted(clean):
        for pos, old in enumerate(clean[kh], 1):
            if old:
                for new in (old-1, old+1):
                    if new:
                        trial = {k: v.copy() for k, v in clean.items()}
                        trial[kh][pos-1] = new
                        yield trial, (kh, pos, new, old)


def training(shams, test, method, grouped):
    excluded = {test}
    if grouped and test in ("Huacho", "Pachacamac"):
        excluded.update(("Huacho", "Pachacamac"))
    names = shams.keys() - excluded
    return [x[4:] for key in names for x in shams[key][method]], len(names)


def eligible(score, pool, n):
    return 2 * sum(other >= score for other in pool) <= 3 * n


def recount(frames, records, report):
    shams = {key: solve(*frame) for key, frame in frames.items()}
    stats = {}
    for name, (clean, references) in frames.items():
        controls = {m: [training(shams, name, m, together) for together in (False, True)]
                    for m in METHODS}
        expected = {m: {v: dict(exact=0, issued=0, covered=0, alerts=0) for v in VIEWS} for m in METHODS}
        for m in METHODS:
            cuts = [list(sorted(pool)[-1-3*n//2]) if len(pool) > 3*n//2 else None
                    for pool, n in controls[m]]
            check(cuts, report["cutoffs"][name][m], name)
        for trial_id, (visible, truth) in enumerate(variants(clean)):
            proposals = solve(visible, references)
            for idx in range(3):
                matched = all(len(proposals[m]) > idx and eligible(proposals[m][idx][4:], *controls[m][0])
                              for m in METHODS)
                for m in METHODS:
                    choices = proposals[m]
                    row = records[name, trial_id, m, idx+1]
                    if idx >= len(choices):
                        check(row, [""]*4 + ["0"]*3, "missing proposal")
                        continue
                    choice = choices[idx]
                    primary, grouped = (eligible(choice[4:], *group) for group in controls[m])
                    check(row, list(map(str, choice[:4])) + [str(int(v)) for v in (primary, grouped, matched)],
                          (name, trial_id, m, idx+1))
                    for view, active in zip(VIEWS, (True, primary, grouped, matched, False), strict=True):
                        if active:
                            counter = expected[m][view]
                            if truth:
                                counter["issued"] += 1
                                counter["covered"] += idx == 0
                                counter["exact"] += truth == choice[:4]
                            else:
                                counter["alerts"] += 1
        stats[name] = dict(expected, trials=trial_id)
    check(stats, report["blocks"], "all per-block tallies")
    return stats


def verify(stats, report):
    trials = sum(b["trials"] for b in stats.values())
    check((trials, report["trials"], report["sham_slots"]), (2206, 2206, 24), "denominators")
    passes = []
    for m in METHODS:
        def rates(view):
            return [Fraction(d[m][view]["exact"], d["trials"]) for d in stats.values()]

        original = rates("original")
        baseline = sum(b[m]["original"]["exact"] for b in stats.values())
        check(baseline, {"frequency": 354, "paired": 300}[m], m)
        for view in VIEWS:
            blocks = [b[m][view] for b in stats.values()]
            alerts = sum(b["alerts"] for b in blocks)
            proposals = sum(b["issued"] for b in blocks)
            hits = sum(b["exact"] for b in blocks)
            kept = rates(view)
            row = dict(exact=hits, issued=proposals, lost=baseline-hits, alerts=alerts,
                       covered=sum(b["covered"] for b in blocks),
                       blocks_alerted=len([b for b in blocks if b["alerts"]]),
                       abstentions=3*trials-proposals, slot_coverage=proposals/(3*trials),
                       precision=hits/proposals if proposals else None,
                       mean=float(sum(kept)/8), retention=float(sum(kept)/sum(original)))
            if view == "filtered":
                row["passed"] = 10*sum(kept) >= 9*sum(original) and alerts <= 12
                passes.append(row["passed"])
                row["omit_retention"] = {key: float(sum(kept[:i]+kept[i+1:]) /
                                                    sum(original[:i]+original[i+1:]))
                                         for i, key in enumerate(stats)}
            check(row, report["methods"][m][view], (m, view))
    check(all(passes), report["passed"], "joint forecast")


if __name__ == "__main__":
    require("S01")
    report = json.loads((ROOT / "reports/abstention.json").read_text(encoding="utf8"))
    frozen = ROOT / "data/derived/abstention.csv"
    digest = hashlib.sha256(frozen.read_bytes()).hexdigest()
    check(digest, (ROOT / "experiments/E13-forecast.sha256").read_text().strip(), "seal")
    check(digest, report["forecast_sha256"], "report")
    with frozen.open(newline="") as stream:
        reader = csv.reader(stream)
        next(reader)
        records = {(key, int(i), m, int(slot)): values for key, i, m, slot, *values in reader}
        check((len(records), reader.line_num), (13284, 13285), "forecast size")
    with closing(sqlite3.connect((ROOT / "data/raw/khipu.db").as_uri()+"?mode=ro", uri=True)) as db:
        verify(recount(source(db), records, report), report)
    print("E13 verified 13,284 slots, calibration folds and decisions from S01.")
