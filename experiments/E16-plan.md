# E16 · How many cords must change together at Puruchuco?

2026-12-23 UTC · @storozhukkk with OpenAI Codex · [Issue #24](https://github.com/storozhukkk/khipu-research/issues/24) · base `489323f5a4ab89cdaecc1f75251d2a62c667956c` · [Forecast](E16-forecast.csv), SHA-256 `dc66463299041eb40036d5c88841a3a2f9263c648dade090b56f2f5743de481e`.

## Prior evidence and decision

[E12](E12.md) counted additional unknowns while letting 22 others vary freely. [E14](E14.md) found the smallest cap permitting a loss and gave an example. I know both studies, the E01 correction, the +2 and −1 margins at caps 12 and 13 and the four protective positions. I checked [Urton and Brezine (2005)](https://doi.org/10.1126/science.1113426), [Khosla §3.3](https://www.khipufieldguide.com/notebook/appendix/notebooks/12%20-%20Replicating%20Purucucho.html), N25 and the index of earlier UR068 studies. I have not computed the minimum number of simultaneous changes. These three records belong to one familiar family excluded from the T01 blind test.

A few influential changes could both remove published hits and create shifted ones. Alternatively, a reversal may require broad changes. **One forecast** says a strict loss in the corrected model requires changing a majority of the 29 adjustable cords. A minimum lead below zero with at most 14 changes rejects it. This numerical benchmark carries no physical probability.

## Fixed search

1. Use [S01 and S03](../SOURCES.md) only, with [E14's exact rules](E14-plan.md). Compare UR068 p14+i, p34+i, p54+i summed against both UR066 and UR067 p13+((i+s) mod 20) for i from 0 through 19. Keep only these 100 primary pendants. Score the same assignment for s = 0 and each rival s = 4, 8, 12, 16. Minimize the difference in hits out of 40.
2. Preserve all 70 fixed readings. For each of E14's 30 uncertain cords, keep positive knot contributions and add an integer from zero to the cap. No knots gives a lower bound of zero with the missing flag retained. Fix UR067 p13 at six from S03 at no cost in the primary model. Repeat with p13 adjustable from zero as a sensitivity check. Ignore all other revisions, notes and proposed corrections.
3. Reproduce E14's unrestricted margins at caps 12 and 13 first. At 13, charge one per adjustable pendant above its lower bound, including those already uncertain in E12. For each model and every budget from zero through the number adjustable, report the worst lead under that limit by shift and overall. Find the first nonpositive and first negative margin separately. Give both scores and assignments at each threshold, choosing the smallest margin then smallest shift and breaking remaining ties deterministically. Identify fills of missing positions separately from increases to recorded totals.
4. Stop after the stated comparisons. This is one exhaustive sensitivity calculation with no distributional inference, multiple significance tests or abstentions. Omitting the archive leaves no cases. A failed source check, control, witness or independent calculation invalidates the result. Log deviations separately.

After building, run `python scripts/puruchuco_budgets.py` for CSV and JSON. Use dynamic programming on cyclic shifts. Separately run `python experiments/check_puruchuco_budgets.py` from raw S01 and S03, using a different enumeration to verify the margins and checking the assignments directly. Test both on small exhaustive cases.
