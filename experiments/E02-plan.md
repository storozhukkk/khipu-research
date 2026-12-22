# E02 · Can a color dictionary predict the next block? (T02)

Frozen on 2026-12-22 UTC from `6eca3fe6eb108ab1e069c120fcda4ade687ce9bb`.
Responsible account @storozhukkk. Codex designed and runs the test. A second
agent checked S07 alignments. A separate implementation will check the result.

## What is known

This is an **exploratory extension on reused records**. [S05](../SOURCES.md)
G74, G108, G334 and G640 discuss in-sample correspondences, differences between
recorders and repeated templates. I saw their summaries including UR1175,
UR266 and HP055 substitution examples and the Inkawasi palettes. I also saw
E01, the S07 numeric ranges, the A18 catalogue verdict and [wil-pe's Step 15
protocol, §2](https://github.com/wil-pe/khipu-okr-matching/blob/a3abebdedbd9f0199364fa1d369b771b6e628c59/prereg/step15_copies.md).
A18 compared attributes across alignments. Here the mapping must work on
later groups without fitting to those groups. No claims of priority.

Before this commit I inspected metadata, sizes, termination and cluster
structure, and numeric alignment support on all 12 non-Puruchuco test pairs
below. A gapless +1/−1 local offset pilot gave little support, so I chose
gapped alignment using **only numbers and structure**. I inspected common
codes on other objects and the color codebook. Neither held-out S01 color
rows nor any forecast scores were inspected. No color result may change
these choices. No open PRs at selection.

## Fixed sample and order

Use only [S01](../data/manifest.json) at `4039ca5`, verifying its hash first.
Use A18 test directions A → B, excluding Puruchuco (development) and both
same-object controls. Each row gives the KH suffixes, family and expected
train/test matches before color filters. Restrict UR1175 to its two disjoint
A18 spans. The two UR267 parts, the two UR1175 links and the related site
records each stay together. No different edition, alias or workbook contributes
a second observation. Families are working blocks, not proven independent.

| A | B | Block | Train/test |
| --- | --- | --- | --- |
| 0097 | 0586 | HP055 | 58/58 |
| 0192 p1–104 | 0470 | Huacho | 32/34 |
| 0192 p128–223 | 0469 | Huacho | 12/13 |
| 0362 | 0049 | Nazca | 10/7 |
| 0491 | 0503 | Inkawasi | 20/18 |
| 0502 | 0514 | Inkawasi | 6/7 |
| 0492 | 0504 | Inkawasi | 6/8 |
| 0245 | 0242 reversed | Leymebamba | 29/21 |

Also screened 0284→0285, 0128→0137, 0132→0456 and 0143→0591.
None meets the split rule. Do not replace them. Stop for source, overlap
of matched cords across pairs, or support discrepancies.

1. Take all level-1 cords ordered by ordinal, descending only for KH0242.
   A match requires equal positive sums of S01 knot values, no zero-valued
   or unknown knot, at least one knot and neither end B/C. Keep R and
   unspecified ends flagged. Other cords still occupy space. No inferred zeros.
2. Local alignment, cumulative score at (i,j) is the largest of zero,
   diagonal +3 for a match only, above −1, left −1, ties in that order.
   Boundaries zero. Trace from the first maximum in A-major, B-minor order.
   Keep the diagonal pairs. This selects a numeric correspondence, without
   claiming a unique match or historical copying.
3. Split that sequence at the B cluster change nearest half its match count,
   earlier on ties. Require disjoint B clusters and ≥5 matches each side.
   The complete A object is available. Only B's training clusters may supply
   colors before freezing. Use no notes, external labels, corrections or filenames
   as predictors. Position means S01 cluster ordinal within a group.
4. Join non-primary colors on both object and cord. A usable code requires
   exactly one row with nonblank trimmed FULL_COLOR, excluding '?' and 'PK'
   (also as components). Keep order and punctuation. Call a cluster polychrome
   if ≥2 distinct usable codes appear among all its non-B/C level-1 cords.
   Fit only matched positions with usable codes in two polychrome groups.
   Issue predictions for every test match with an eligible A, abstaining if
   no training examples. Keep all other rows flagged. Only **after** freezing
   apply the same two-sided eligibility to score. This conditions on target
   diversity. Also show the effect of relaxing the B diversity filter on test
   alone. Do not treat a missing answer as a miss.

## Competing predictions and decision

Fit each pair separately. Break mode ties by Unicode order. Compare exact
trimmed B code forecasts on the same eligible rows. Abstentions score zero.

- Frequency uses the training B mode. Position uses the B mode for that B
  cluster ordinal, backing off to frequency.
- Cyclic repetition uses the sequence of eligible training B codes. Choose
  period p in 1..min(12, floor(n/2)) (1 if n=1) minimizing the fraction of
  errors at lag p over n−p comparisons, shorter on ties. Repeat the final p
  entries starting at the first numeric test match, advancing on every match.
- Literal identity copies A. The dictionary uses the modal training B for
  each A code and backs off to position for unseen codes. Report fallback
  counts and separate dictionary hits that actually change the code.

Primary statistic is mean family dictionary accuracy minus the largest of
the four mean family baseline accuracies. Pool rows within family, then
weight scorable families equally. Report every pair including empty tests,
pooled counts and the worst pair by gain over the winning baseline. Report
all leave-one-family-out gains (reselect best baseline), including deletion
of the largest by test count. Give a descriptive 95% percentile interval by
enumerating all ordered family resamples with replacement of the same size,
reselecting the best baseline each time. No cord-level independence claim.

A stable substitution should add ≥5 percentage points, remain positive
under each deletion and beat the following control at one-sided p ≤ .05
with ≥3 scorable families. Repetition or group layout alone may match it.
Run 9,999 null trials with Python Random(20261222). Shuffle A codes within
pair × phase × A cluster × A termination among A-eligible matches, keeping
B fixed, refitting the entire comparison including period search and baseline
selection. Keep the recorder, object sizes, cluster palettes, damage and
numeric alignment fixed. Report movable support and (1 + trials ≥ observed) /
10,000. This assumes exchangeability within those cells. One primary contrast,
no other significance tests. Zero or negative gain rejects improvement
here. Other failures leave the proposed gain unsupported. No tuning,
optional stopping or extra sample. Withdraw for leakage, bad pairing, source
changes or irreproducible counts.

## Audit trail

Run `python scripts/color_transfer.py freeze` to create an ignored CSV with
positions and predictions, then commit its SHA-256 and code. Only then may
Codex reveal test labels with `python scripts/color_transfer.py score`,
checking the digest and writing aggregate JSON. Use
`python experiments/check_color_transfer.py` for a separate calculation
from the original S01 tables, comparing alignment, eligible counts and
method hits. Recounts are computational checks. A new independently recorded
archive would be needed for a transfer claim. Record any deviations in E02.
