# Experiments

| ID | Question | Status | Verification |
| --- | --- | --- | --- |
| [E01](E01.md) | How does the relationship of UR068 to UR067 and UR066 change across editions? | Exploratory reproduction | [Main calculation](../scripts/puruchuco.py) and [second implementation](check_puruchuco.py) |
| [E02](E02.md) | Can a color mapping learned on early groups beat position in later groups? | Exploratory negative result | [Plan](E02-plan.md), [forecast](../scripts/color_transfer.py), [scoring](../scripts/score_colors.py) and [second implementation](check_color_transfer.py) |

[Plan template](PLAN.md) · [Open questions](../theories/current/README.md)

## Source audits

| ID | Question | Status | Verification |
| --- | --- | --- | --- |
| [E03](E03.md) | Can unmatched colors locate unmatched knots in S01? | No shared IDs. All gap rotations also score zero. | [Plan](E03-plan.md), [forecast and score](../scripts/missing_cords.py), [second implementation](check_missing_cords.py) |
