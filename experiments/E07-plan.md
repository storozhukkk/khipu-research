# E07 · Do scarce final nines and frequent zeros survive equal object weights?

2026-12-23 UTC · @storozhukkk requested the study. OpenAI Codex designed the recount on `3d6c8fd` for [issue #5](https://github.com/storozhukkk/khipu-research/issues/5).

## Prior information

This is an exploratory extension. I have read [Bonilla v1.0](https://doi.org/10.5281/zenodo.24759304), especially §§1–3 and P429 in the appendix file. His pooled C/W was 0.640. His zero profile was high, the Brezine subset less supportive, and KH0473 duplicates KH0121. I know his examples including KH0326 and KH0498, the S05 G106 and G213 results, and prior project results including Puruchuco, UR006 and the Ica pair. [N41 and N42](../catalog/numbers.csv) flag digit interpretation and duplicates. I have inspected S01 schema, identifiers and termination categories. The object-weighted results have not been computed here. No blind sample, training, split, new readings or claim about Castile.

## Population and controls

Use [S01](../SOURCES.md) at `4039ca5` only. Exclude KH0473. A unique accession is a proxy for one physical khipu. Keep only museum numbers with an ASCII digit and a unique key across remaining records after uppercasing and removing all but ASCII letters and digits. Ignore the museum name for this screen so renaming a museum cannot separate identical keys. This conservative rule can lose distinct objects and miss aliases. Show all KH records except KH0473 separately.

Take only level +1 cords. Require a knotted end (K), at least one knot, no zero-valued knot rows and a sum of knot values from **23 to 992**. Report no knot row, zero sum, positive sum with a zero-valued row and out-of-range sums separately by termination. A missing reading never supplies a zero digit. Keep one of each eligible value per object. Give each object with data equal weight by averaging its ten final-digit fractions. Report how many objects abstain.

Within each of the 97 complete blocks 23–32 through 983–992, compare the count just before the round number with that just after it. Use the equally wide step between 4 and 6 as a control for a declining distribution. For 0 use the mean of the flanking digits 8 and 2, two units away, avoiding the tested 9 and its partner 1. This cancels a linear trend within a block. Heaping on specific numbers, asymmetry and knot reading conventions could still distort either comparison.

## Decision

Let p be the mean fractions. Predict **(p9 / p1) / (p4 / p6) ≤ 0.85** and **p0 − (p8 + p2) / 2 ≥ 0.02**. The first margin follows P429, the second asks for at least two extra zeros per hundred on this scale. A pooled effect driven by large records or repeated numbers could miss either margin here. Score the two requirements jointly, once, without tuning, interim stopping, p-values or multiple searches. Require at least 50 eligible objects and positive ratio denominators. Otherwise abstain. One failed margin defeats the joint forecast. Withdraw if an input or identity correction overturns the result.

[Forecast CSV](E07-forecast.csv) SHA-256 `9cab9ebd60dc7385944744d1b178a799131ecdebe4761f6adde4975dae69be87`. Commit this plan and file before scoring.

## Diagnostics

Compare pooled distinct values, all eligible cords with repeats, and equal-object scores retaining repeats. Check broken or cut cords separately and together with K, and K with mixed zero knots restored. Stratify by investigator prefix (an imperfect recording proxy). Compare small and large objects at ten distinct readings. Report the strongest contrary 9 versus 1 case among objects with at least ten readings. Show deletion ranges over archive codes, including unknown together, and name the largest known archive omitted. These are sensitivity ranges. Related records and incomplete archive labels preclude an independent-sample interval. No diagnostic can rescue the primary forecast.

After the corpus build run `python scripts/final_digits.py` for `reports/final_digits.json`, then `python experiments/check_final_digits.py` to verify the main counts and contrasts directly from S01 using a separate calculation. Seek a blind recount on independently identified objects next.
