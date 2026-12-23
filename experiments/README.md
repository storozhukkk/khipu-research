# Experiments

| ID | Question | Status | Verification |
| --- | --- | --- | --- |
| [E07](E07.md) | Do rare final nines and frequent zeros survive equal weights? | Zero excess passed. The adjusted nine ratio missed its margin. | [Plan](E07-plan.md), [forecast](E07-forecast.csv), [calculation](../scripts/final_digits.py), [report](../reports/final_digits.json) and [SQL recount](check_final_digits.py) |
| [E05](E05.md) | Do adjacent pendant colors repeat beyond group and position controls? | Exploratory negative result | [Plan](E05-plan.md), [forecast](E05-forecast.csv), [calculation](../scripts/color_order.py) and [SQL recount](check_color_order.py) |
| [E18](E18.md) | Does the previous color help predict a held-out pendant beyond its slot? | +7.96 points over slot, +2.87 over the best baseline. Missed the five-point target. | [Plan](E18-plan.md), [forecast](E18-forecast.sha256), [calculation](../scripts/previous_color.py), [scoring](../scripts/score_previous_color.py), [report](../reports/previous_color.json) and [SQL recount](check_previous_color.py) |
| [E01](E01.md) | How does the relationship of UR068 to UR067 and UR066 change across editions? | Exploratory reproduction | [Main calculation](../scripts/puruchuco.py) and [second implementation](check_puruchuco.py) |
| [E09](E09.md) | Does Puruchuco's alignment survive unknown readings? | Lower bound 24/40 versus shifted upper bound 18/40 | [Plan](E09-plan.md), [forecast](E09-forecast.csv), [calculation](../scripts/puruchuco_bounds.py), [report](../reports/puruchuco_bounds.json) and [recount](check_puruchuco_bounds.py) |
| [E02](E02.md) | Can a color mapping learned on early groups beat position in later groups? | Exploratory negative result | [Plan](E02-plan.md), [forecast](../scripts/color_transfer.py), [scoring](../scripts/score_colors.py) and [second implementation](check_color_transfer.py) |
| [E11](E11.md) | Can a second khipu locate and reverse an injected error? | Paired context trailed frequency by 0.62 points across eight blocks. | [Plan](E11-plan.md), [forecast](E11-forecast.sha256), [calculation](../scripts/reading_repair.py), [scoring](../scripts/score_repair.py), [report](../reports/reading_repair.json) and [raw recount](check_reading_repair.py) |
| [E13](E13.md) | Can we halve alerts while retaining exact repairs? | Paired retained 44.97% and frequency 75.06% against a 90% target. | [Plan](E13-plan.md), [forecast](E13-forecast.sha256), [filter](../scripts/abstention.py), [scoring](../scripts/score_abstention.py), [report](../reports/abstention.json) and [raw recount](check_abstention.py) |
| [E15](E15.md) | Could any single cutoff meet both E13 targets? | Each method required at least 22 of 24 alerts to retain 90%. | [Plan](E15-plan.md), [forecast](E15-forecast.csv), [sweep](../scripts/score_cutoffs.py), [report](../reports/score_cutoffs.json), [budgets](../reports/score_cutoffs.csv) and [raw recount](check_score_cutoffs.py) |
| [E04](E04.md) | Does one loop account for the shortfall on UR006? | Fixed test failed, conditional match after a marker skip | [Plan](E04-plan.md), [map](../reports/ur006.csv), [main calculation](../scripts/ur006.py) and [SQL recount](check_ur006.py) |
| [E08](E08.md) | How often can we locate 50 of 53 Santa Valley rows? | 2,330/2,862 synthetic lists on one record | [Plan](E08-plan.md), [forecast](E08-forecast.csv), [calculation](../scripts/santa_alignment.py), [report](../reports/santa_alignment.json) and [raw recount](check_santa_alignment.py) |
| [E06](E06.md) | Does pendant order distinguish the Ica sum? | Reproduced the one known match. Sorting recovers it too. | [Plan](E06-plan.md), [forecast](E06-forecast.csv), [search](../scripts/ica_sum.py), [report](../reports/ica_sum.json) and [raw recount](check_ica_sum.py) |
| [E12](E12.md) | Which uncertain readings determine Puruchuco's lead? | Two extra unknowns permit a tie and three permit a loss. | [Plan](E12-plan.md), [forecast](E12-forecast.csv), [calculation](../scripts/puruchuco_alignment.py), [examples](../reports/puruchuco_alignment.json) and [raw recount](check_puruchuco_alignment.py) |
| [E14](E14.md) | How much missing value would overturn the Puruchuco alignment? | A loss first becomes possible at 13 units per cord with either treatment of p13. | [Plan](E14-plan.md), [forecast](E14-forecast.csv), [calculation](../scripts/puruchuco_additions.py), [report](../reports/puruchuco_additions.json) and [raw recount](check_puruchuco_additions.py) |
| [E16](E16.md) | How many cords must change together at Puruchuco? | At the 13-unit cap, 11 changes can tie and 12 can reverse the lead. The majority forecast failed. | [Plan](E16-plan.md), [forecast](E16-forecast.csv), [calculation](../scripts/puruchuco_budgets.py), [report](../reports/puruchuco_budgets.json) and [raw recount](check_puruchuco_budgets.py) |

[Plan template](PLAN.md) · [Open questions](../theories/current/README.md)

## Source audits

| ID | Question | Status | Verification |
| --- | --- | --- | --- |
| [E03](E03.md) | Can unmatched colors locate unmatched knots in S01? | No shared IDs. All gap rotations also score zero. | [Plan](E03-plan.md), [forecast and score](../scripts/missing_cords.py), [second implementation](check_missing_cords.py) |
| [E10](E10.md) | Can neighboring cord IDs identify the source object? | 265/265 issued color predictions matched. All 57 knot leads lack labels. | [Plan](E10-plan.md), [forecast](E10-forecast.sha256), [calculation](../scripts/cord_neighbors.py), [report](../reports/cord_neighbors.json) and [SQL recount](check_cord_neighbors.py) |
