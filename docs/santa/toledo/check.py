"""Offline arithmetic for the Huánuco summary and the Conchucos comparison."""

import csv
import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SCOPE = "2dbad0eae53e4b58c99c4b4c6f175fbe560b377ef29c46bacd29f67c1d5270ac"


def read(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, strict=True))


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def tomines(p, t):
    check(int(p) >= 0 and 0 <= int(t) < 8, "Invalid pesos or tomines")
    return int(p) * 8 + int(t)


def replay(entries, later, pairs):
    order = [(p, i + 1) for p, n in [(956, 11), (957, 26)] for i in range(n)]
    check([(int(r["pdf_image"]), int(r["row_on_image"])) for r in entries] == order,
          "Check the 37 Huanuco rows and their order")
    gross = [tomines(r["pesos"], r["tomines"]) for r in entries]
    target = [v for r, v in zip(entries, gross) if r["selected_place"] == "Conchucos"]
    check(target == [gross[5], gross[10]], "Conchucos locators")
    # Read separately at the foot of each page and in the provincial summary.
    first, second, province = tomines(40689, 6), tomines(25965, 0), tomines(66654, 6)
    check(sum(gross[:11]) == first and sum(gross[11:]) == second, "Partial sums")
    check(first + second == sum(gross) == province, "Provincial total")
    rest = sum(gross[:5] + gross[6:11])
    check(first - rest == province - second - rest == target[0], "Residual")

    check([int(r["row"]) for r in later] == list(range(1, 9)), "Espinosa rows")
    counts = [int(r["tributaries"]) for r in later]
    charges = []
    for r in later:
        g = int(r["gross_g"])
        check(0 <= g < 12, "Invalid granos")
        charges.append(12 * tomines(r["gross_p"], r["gross_t"]) + g)
    check(sum(counts) == 4396 and sum(charges) == 12 * tomines(16309, 5) + 4,
          "Espinosa gross or headcount subtotal")
    check(charges[:2] == [12 * v for v in target], "Cross-source gross pair")
    check(target == [30 * n for n in counts[:2]], "Implied rate for two rows")

    table = {r["source"]: r for r in pairs}
    check(len(table) == len(pairs) == 5, "Missing or duplicate pair")
    for key in ("toledo_1575_summary", "espinosa_1839_section", "morales_1591_order"):
        r = table[key]
        observed = [tomines(r[s + "_p"], r[s + "_t"]) for s in ("first", "second")]
        if key == "morales_1591_order":
            check(observed == [5 * tomines(656, 2), 5 * tomines(566, 2)], "Royal fifths")
            check([x - y for x, y in zip(observed, target)] == [240, 0], "Pair difference")
        else:
            check(observed == target, key)
    for key, amount in [("cook_1571", "3281"), ("leon_1571", "3821")]:
        r = table[key]
        check((r["first_p"], r["second_p"]) == (amount, "2831")
              and r["first_t"] == r["second_t"] == "", "Published precision")
    print("37 rows, 2 subtotals and provincial total agree. First Conchucos residual",
          divmod(first - rest, 8), "(pesos, tomines)")
    print("8 gross rows in section 1839 agree with the gross and headcount totals.")
    print("Morales minus Toledo in tomines by row order", [240, 0])
    print("1571 remains unresolved. No amount has been imputed.")


if __name__ == "__main__":
    check(hashlib.sha256((ROOT / "scope.txt").read_bytes()).hexdigest() == SCOPE,
          "Review scope changed")
    replay(read("guanuco.csv"), read("espinosa.csv"), read("pair.csv"))
