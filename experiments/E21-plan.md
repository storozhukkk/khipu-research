# E21 · Do ordered color sequences recur across families?

2026-12-23 UTC · [Issue #39](https://github.com/storozhukkk/khipu-research/issues/39) · T02 · Base `8b4f5f0` · @storozhukkk with OpenAI Codex

## Prediction and prior exposure

A transferable order extending beyond adjacent colors should produce more shared three-cord sequences than shuffles that preserve palettes, slots or even adjacent pairs. A common shade, copying a predecessor or repeating a local layout could instead account for much of the recurrence. **I predict that the family mean for exact triples will exceed the mean under each of the three controls by at least five percentage points and clear the adjusted permutation threshold below.** Triples are the shortest windows that can distinguish order beyond pairs. Five points means one more recurrence per twenty distinct windows under equal family weights, following the practical margin in [E19](E19.md).

I read [Clay (2026), 9(1), 436–455](https://doi.org/10.5334/jcaa.296) on sequential dependence and local palettes, [Contreras, A11](https://github.com/Disentangle-Lab/khipu-intra-grammar/tree/a63efc4418ceeac4ba72c55cbd8793d3c078a9ac) on within-record repetition and the catalogue including A04–05, A10, M18 and M36. E21 extends these questions to the recurrence of short sequences in other families. I saw published examples of patterned colors, including descriptions of KH0323 and KH0328, and project results on these same records. Earlier work includes [E05](E05.md)'s 1,594 identical neighbors among 3,159 pairs, E18–20, the [E19 family register](E19-plan.md), examples and metadata including KH0237, KH0258, KH0109, KH0137 and the VA42607 parts. I have seen no new E21 scores. This is an exploratory reuse of familiar observations. No independent custodian or new British Museum or Lima material.

## Sample, folds and forecast

Use only verified [S01](../data/manifest.json) at `4039ca5`. Reproduce [E05](E05-plan.md)'s complete level-1 groups at the four sites with ordered slots, repeated length per record, no broken or cut end and exactly one usable full color per slot. Retain even the disputed bare hyphen. Use E19's 27 provisional families, including cross-site aliases, without a new search for relatives in the colors. Require 662 groups on 79 records with 3,159 adjacent pairs. Keep monochrome windows in the primary test.

Slide by one slot in recorded order within each group for lengths 2, 3, 4 and 5. Keep component order. Pool across widths and starting slots. For each length, hold out a whole family. Predict the **set** of sequences seen in at least two other families pooled across sites. Each training family casts at most one vote per sequence. Training has no access to held-out colors, palettes or frequencies. Use identifiers only to route folds. No prediction abstentions. An empty prediction set scores zero for an eligible test family.

Codex will run `python scripts/color_sequences.py freeze` and commit `experiments/E21-forecast.sha256` over the sorted exact prediction sets for family and site holdouts before scoring via `python scripts/color_sequences.py score`. Each family supplies training evidence for other folds. The local lists remain private. Recompute and verify the seal before comparing with test sequences.

Count each distinct sequence once per test family. Divide the number predicted by the number observed and average these fractions equally over families with at least one window of that length. Report eligible families, all windows, distinct family–sequence pairs and hits separately. A family without a window has no denominator. This measures coverage of observed types, without penalizing additional predictions. It cannot identify the next cord.

## Conditional controls and decision

Start from the original groups for each of 499 draws per control. Use separate Python Random streams seeded 2101, 2102 and 2103 respectively. Sort matrices by KH and width, rows by group ID. Use ascending slots and lexical predecessor order. Shuffle even constant lists. Keep the same sample, metadata, families, group sizes and recording histories throughout.

1. Shuffle codes inside each group, retaining each palette with multiplicity.
2. Shuffle each slot independently across equal-width groups on the same record. This retains position counts but can change group palettes.
3. Within the same record and width keep the first slot. At each following slot, shuffle original successors separately by original predecessor code. Assign them in row order to paths currently ending in that code. This retains every directed adjacent-pair count at each slot and hence each slot histogram. The order beyond pairs may move only where paths can recombine. Distinct pairs must remain fixed.

Rebuild the training sets and test denominators from scratch on every draw using the same rearrangement for all folds. Report the number of movable shuffle pools (at least two different codes), changed positions and draws changing family sequence sets by length. Show central 95% of the simulated rates (13th and 487th ordered values). Compare exact fractions. Use one-sided (1 + draws meeting or exceeding observed) / 500 with ties included. Bonferroni-adjust over all 12 length-by-control contrasts, capped at one. Requiring adjusted p ≤ 0.05 and a gain ≥ 5 points for **all three triple contrasts** gives one decision. The statistic includes every supported pattern, with the whole search repeated on each draw. No tests on selected individual sequences, tuning, early stopping or other primary endpoints. A shortfall fails this forecast. Report insufficient evidence if any triple control never changes a family set or fewer than three families have triples. Withhold if inputs, membership, forecast or verification disagree.

## Descriptive checks

- Report each site using its own test windows per family, first excluding that family, then excluding every family present at that site from training even across sites.
- Remove the largest family by raw triple windows (lexical family ID breaks ties), reselect and rescore. Report the range after dropping each family and the lowest triple fraction by family, breaking ties lexically. Also merge KH0258 into L and refit. These ranges describe dependence, without a population interval.
- Recompute family coverage separately after excluding monochrome windows. Separately recode each window by first occurrence, so that two different palettes can both yield AAB. Keep monochrome patterns in this recoding. Use the same two-family minimum. This small vocabulary can saturate even by chance. No formal inference from these diagnostics.
- Publish aggregate JSON in `reports/color_sequences.json` and verify from raw S01 with `python experiments/check_color_sequences.py`. Reassess on corrected groups, readings or family links. Shared order alone cannot establish historical meaning, grammar or independence. A new test needs independently documented families and boundaries.
