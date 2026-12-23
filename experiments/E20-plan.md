# E20 · Can color predict numerical magnitude beyond site and position?

2026-12-23 UTC · [Issue #38](https://github.com/storozhukkk/khipu-research/issues/38) · T02 · Base `acb89ae` · @storozhukkk with OpenAI Codex

## Forecast and prior exposure

I predict that adding full color to site, group size and slot will improve three-class mean recall by **at least five percentage points** over the better of two baselines and beat a palette-preserving control. Five points means an extra hit per twenty equally class-weighted opportunities, following the practical margin in [E05](E05.md) and [E18](E18.md). A competing account predicts that any association depends on the local collection, recording series or group palette and will transfer poorly to withheld families.

[Crafter Research, A21](https://github.com/crafter-research/khipu/tree/4d200f1f289b27d5440d1b359fa97025f484065e) reports 0.016 bits per cord about magnitude within objects after accounting for layout. Its OKR hash matches ours. This exploratory extension asks for predictive recall on other records. I read that result, the catalogue including A30, S05 summaries from the color search and earlier project evidence including E02/E11 pairings, E05/E18 color results and [E07](E07.md) total filters. Those studies reuse these sites, including examples such as KH0117, KH0237 and UR006. I have seen published numbers and color patterns. For this study I inspected S01 metadata, accession links, schemas and group coverage only. The coordinating agent checked the metadata too. No E20 predictions or scores were inspected. The new external archives stay unopened.

## Selection and dependence

Use only verified [S01](../data/manifest.json) at `4039ca5`. Start from all 213 records at Ica, Incahuasi, Leymebamba and Pachacamac. Use one row per level-1 pendant. Require globally unique cord IDs. Determine physical width and ordinal from **all** level-1 cords in the record and cluster before checking color, damage or totals. Reject an entire cluster if the ID is missing or nonpositive (including ambiguous zero at KH0489) or its slots are not exactly 1 through width. Keep singleton and monochrome groups. Other exclusions apply per pendant without renumbering.

1. Join non-primary color rows by object and cord. Require exactly one. Trim FULL_COLOR and retain component order. Exclude blanks, question marks, the PK token and the disputed bare hyphen. Do not pool rare codes.
2. Require termination K as in E07. Count broken B, cut C and other or missing ends separately.
3. Aggregate knot values separately per cord before joining. Exclude no knot, unknown or negative rows, recorded zero sums and positive sums containing any zero row in that order. Retain all other positive sums, without E07's decimal block restriction. Report ordered exclusions and overlapping marginal counts. Define classes 0, 1 and 2 by totals **1–9, 10–99 and 100+**.

Leave one whole block out at a time. Keep each nonzero archive together. For zero or null archive, group records by site and museum, with two overrides. Pool all Leymebamba records with archive 100. Split Incahuasi into two entire investigator series UR and JC across museum spellings, keeping E02/E11 links and fragments together. Join blocks transitively across the KH0478–0482 VA42607 parts and KH0132/0456. Check shared accessions, aliases and E02/E11 links for crossing these boundaries. Stop on any conflict. These conservative blocks can join unrelated accessions. They cannot prove independence or rule out unrecognized links.

## Frozen rules

Training uses only the other blocks, and all three methods forecast exactly the same positions. The predictors receive no identifiers, fold labels, recorder, eligibility masks, preservation fields, knot information, notes, neighbor readings or derived totals. Identifiers route the split and index forecasts. Classes of training pendants supply the votes.

- **Majority** takes the most frequent training class globally.
- **Layout** uses the most frequent class for the exact (site, width, slot), falling back first to site, then global.
- **Color** adds the exact full code to that cell and falls back to layout on an empty cell, including a previously unseen code.

Break all ties toward the smaller class. Log fallback counts. Empty training means abstain, scored as a miss. Codex will run `python scripts/color_magnitude.py freeze` to generate out-of-block predictions automatically. Each record rotates into training but its own block contributes no votes to its forecast. Keep the rows private. Commit their SHA-256 in `experiments/E20-forecast.sha256` before comparing to targets with `python scripts/color_magnitude.py score`. Reject any mismatch.

## Decision, controls and stopping rule

Pool all held-out positions first and average the three actual-class recalls equally. A class absent from training gets no votes. An absent test class contributes no rows when pooling. If a reported subset lacks any true class, show support and counts with undefined mean and gain. Report confusion matrices, abstentions and gain in points over the stronger aggregate baseline in each comparison. Stop as insufficient with missing sites or classes overall, fewer than two contributing blocks or no movable positions.

Use 99 independent permutations from one Python Random stream seeded 2038. Visit groups by KH and cluster in sorted order and slots in ascending order. Shuffle full codes only among eligible positions in each group, always starting from the original. Refit all three methods across all folds on every draw with the same rearrangement used in training and testing. Report groups and positions that can change, actual changes and how many gains meet or exceed the observed one. Require both a five-point gain and (1 + ties or exceedances) / 100 ≤ 0.05 using exact fractions. This is one primary comparison with no search, tuning or interim stopping. The shuffle asks whether placement matters given eligible palettes and can disrupt slot conventions. It gives no population interval.

As descriptive checks, report by site and refit after removing each site, the largest block by pendant count (break ties by smallest member KH), each investigator prefix and each original investigator prefix (use current if blank). Also refit keeping only the first eligible occurrence of each distinct total per record in cluster and slot order. Identify the worst complete-class block by gain, breaking ties by smallest member KH. Use the site omission range to describe sensitivity. Dependencies and four sites limit generalization. No interpretation of a commodity, word or unit follows.

Write aggregate JSON to `reports/color_magnitude.json`. Check it from the raw tables with separate extraction and training logic in `python experiments/check_color_magnitude.py`. Withhold or withdraw the result if verification fails or corrections to links, group boundaries, codes or totals alter the evidence. A fresh test requires new independently documented objects.
