"""Reconcile the source extracts offline. No khipu matching, scoring or fitting."""

import argparse
import csv
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(path, key):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        data = list(csv.DictReader(stream, strict=True))
    keyed = {row[key]: row for row in data}
    if len(data) != len(keyed) or any(None in r or None in r.values() for r in data):
        raise ValueError(f"Duplicate key or incomplete row in {path}")
    return keyed


def check(description, observed, expected):
    if observed != expected:
        raise ValueError(f"{description} — found {observed!r}, expected {expected!r}")
    print(f"{description} = {observed}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--objects", type=Path, help="Optional objects.csv from the chronology review")
    objects = parser.parse_args().objects
    scope = (HERE / "scope.txt").read_text(encoding="utf-8").encode("utf-8")
    check("Scope SHA-256 (LF)", hashlib.sha256(scope).hexdigest(),
          "121f006fa81909e5e50341a1495629a93eda7ea5894cf971fd21912999e822b3")

    # Cook pp. 43–44. Numbers in allocation order up to the Cararupay section.
    prior_43 = [17, 12, 2]
    prior_44 = [30, 32, 35, 6, 6, 8, 6, 35, 100, 18, 5, 18, 28, 44, 45,
                35, 45, 7, 5, 12, 4, 35, 15, 12, 40, 20, 10]
    prior = sum(prior_43 + prior_44)
    check("1543 preceding allocation", prior, 687)
    block = read(HERE / "allocation-1543.csv", "allocation_position")
    check("Allocation positions", list(map(int, block)), list(range(1, 14)))
    check("Visit positions (Gualla at 10 excluded)",
          sorted(int(r["visit_position"]) for r in block.values()),
          [n for n in range(1, 15) if n != 10])
    for r in block.values():
        if r["visit_units"] != r["service_units"]:
            raise ValueError(f"Check both readings at {r['allocation_label']}")
    check("Unresolved name pair outside the selection",
          (block["3"]["allocation_label"], block["3"]["visit_units"], block["3"]["proposed_1670_label"]),
          ("Sumcha", "20", ""))
    transfer = sum(int(r["service_units"]) for r in block.values())
    check("1543 transferred service units", transfer, 265)
    check("1543 Valderrama assigned rows", prior + transfer, 952)

    later = read(HERE / "readings-1670.csv", "group")
    selected = [r for r in block.values() if r["proposed_1670_label"]]
    check("Six retrospective candidates, service units", sum(int(r["service_units"]) for r in selected), 156)
    # Inspect the two fixed lists in their original sequence, with the published
    # group order as a comparator. Never search for a favourable permutation.
    check("Proposed labels in allocation order",
          [r["proposed_1670_label"] for r in selected], list(reversed(later)))
    by_visit = sorted(selected, key=lambda r: int(r["visit_position"]))
    check("Proposed labels in visitation order",
          [r["proposed_1670_label"] for r in by_visit],
          ["Ucore", "Guauyan", "Cusca", "Cuyuchin", "Namus", "Corongo"])

    visit = read(HERE / "visitation-1594.csv", "id")
    check("1594 Recuay target stays missing", visit["recuay"]["value"] == "", True)
    v = {k: int(r["value"]) for k, r in visit.items() if r["value"] != ""}
    check("1594 Corongo taxable", v["chaves"] + v["pardaver"], v["corongo_total"])
    check("Difference between all-person reports", v["souls_local"] - v["souls_parish"], 92)
    check("Pallasca entry with absentees", v["pallasca_town"] + v["absent"], v["with_absent"])
    remainder = v["guandoval"] + v["cabana"] + v["pardaver"]
    check("Wider Pallasca reconstruction without extra 85", v["pallasca_town"] + remainder, 858)
    check("Wider Pallasca alternative with extra 85", v["with_absent"] + remainder, 943)
    check("Chaves net assessment", v["assessment"] - v["chiefs"], v["liable"])
    check("Chaves separate San Juan list",
          sum(v[k] for k in ("tauca", "llapo", "chaves", "chaquilpon", "caras")), v["san_juan"])
    for key, expected in (("urton_2017", 131), ("medrano_urton_2018", 130)):
        check("1670 row sum in " + key, sum(int(r[key]) for r in later.values()), expected)

    # Material chronology is a separate context check. The calendar years
    # below were specified by the historical records, not estimated from ages.
    if objects is None:
        print("Material date context skipped. Supply --objects to check it.")
        return
    text = objects.read_text(encoding="utf-8")
    check("Chronology table SHA-256 (LF)", hashlib.sha256(text.encode("utf-8")).hexdigest(),
          "3013fd83da54db63a65a520a448e4c8da87258f09e1d14aa0a9f3f304aab7310")
    khipus = read(objects, "kh")
    check("Six-object reconstructed groups", sum(int(r["groups"]) for r in khipus.values()), 133)
    linked = {kh: r for kh, r in khipus.items() if r["status"] == "linked_2014"}
    check("Linked objects", set(linked) == {"KH0323", "KH0325", "KH0327", "KH0328"}, True)
    for year, expected in [(1543, ["KH0325", "KH0327"]), (1594, sorted(linked)), (1670, [])]:
        contains = [kh for kh, r in linked.items()
                    if any(int(r[p + "_start"]) <= year <= int(r[p + "_end"])
                           for p in ("first", "second"))]
        check(f"Printed ranges containing {year} (material only)", sorted(contains), expected)


if __name__ == "__main__":
    main()
