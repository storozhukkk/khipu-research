# E11 · Can a second khipu locate and reverse an injected error?

2026-12-23 UTC · T01 development pilot · @storozhukkk with OpenAI Codex
(design, code, scoring and write-up). Base `a153fa43b3cb3f65b095650d2b60a21e8fe2935e`.

## What we already know

[Urton (2005)](https://doi.org/10.2307/30042809) describes partial numerical
matches, including VA16148 and VA47085. [S05](../SOURCES.md) G712 reports
more changes on broken cords. G750 compares known corrections with alternatives
including ±1 using sums of 2–12 neighboring values on the same object.
[S09 §2](https://github.com/wil-pe/khipu-okr-matching/blob/a3abebdedbd9f0199364fa1d369b771b6e628c59/prereg/step15_copies.md)
selected candidate copies using numerical similarity. I saw those pairings,
[E02](E02.md) match counts, E01/E04 examples, the above source summaries,
S05 G956, S01 record metadata, lengths and eligibility counts. I have not
scored any perturbations. These published matches favor a second record.
We test a mechanism on reused data, with no independent corrections.

## All twelve non-Puruchuco test pairs

Use only verified [S01](../data/manifest.json) at `4039ca5`. Take the following
KH suffixes, partner → target, including all four E02 screen failures.
Exclude S09 same-object controls and Puruchuco. Keep connected parts, aliases
and related pairs together. These blocks are provisional.

| Block | Pairs |
| --- | --- |
| HP055 | 0097 → 0586 |
| Huacho | 0192 p1–104 → 0470 and p128–223 → 0469 |
| Nazca | 0362 → 0049 and 0143 → 0591 |
| Inkawasi | 0491 → 0503, 0502 → 0514 and 0492 → 0504 |
| Leymebamba | 0245 reversed → 0242 |
| UR053 | 0284 → 0285 (both carry accession ATE 3517) |
| Ica | 0128 → 0137 |
| Pachacamac | 0132 → 0456 |

In each object use level +1 ordinals, including gaps. As in E02, mark
B/C terminations, no knots, any zero knot or a nonpositive sum unavailable
in that order. Stop on an unknown knot value or ambiguous position. Keep
other terminations, flag R/U in counts. Every unavailable position blocks
adjacency. Never convert an empty place into a numeric zero.

## Challenge

In each block change **one** available target reading x at a time. Try
x+1 and, only if x>1, x−1. Enumerate every allowed (site, change) once,
including sites where the partner disagrees or lacks a counterpart.
Use an untouched trial per block to measure false alerts relative to the
injection task. A trial includes **all** targets of that block.

Give the predictor only ordered numbers and gaps, object IDs for addressing
and the specified partner for each target. Withhold the injection location,
sign, trial ID, original target, knot details, notes, E02 alignment, other
editions and every other trial. Rebuild target features on each visible
sequence. The same agent will generate synthetic cases and later score them.
Recovery means restoring the S01 entry, even if the entry itself is wrong.

## Frozen rules

At every positive displayed value v, consider each positive y = v ± 1.
Compute these features on its own target sequence:

- F = (count(y) + 1) / count(v), the add-one frequency ratio with the
  current position omitted.
- D = change in the number of satisfied equations if this single edit
  is made. Count every instance where one pendant equals the sum of
  the next or preceding 2–12 consecutive available pendants. Include
  edits to both sides of equations and losses of existing matches.
- T = count of other centers with y and both immediate neighbors equal
  to the displayed left and right neighbors in order, minus the equivalent
  count for v. L = the analogous difference for just the left neighbor
  plus that for just the right. Require the corresponding neighbors
  available. Exclude only the current center. Keep the reference sequence
  fixed during these lookups, including overlapping windows.
- P and Q are the same triple and single-side differences counting all
  centers in the specified partner.

Use descending lexicographic scores. Frequency uses (0, 0, F), arithmetic
(D, 0, F), local context (D + T, L, F), and paired context
(D + T + P, L + Q, F). Repeat the complete paired procedure reversing
the specified partner as an order control. This keeps its size, gaps,
recorder and numerical distribution up to reflection. There is no fitted
alignment, training set or search for a better partner.

Require a score strictly above (0, 0, 1). Break ties by smaller target KH,
then lower ordinal, then lower proposal. Retain only the first proposal at
each address and take at most **three per block per trial**. Leave unused
slots empty. Run identical rules on untouched inputs.

## Decision and verification

One exact hit per perturbed trial at most, requiring the right object,
ordinal and original value. Wrong values and abstentions earn zero.
Average the hit rate over the eight blocks equally, pooling trials inside
each. Compare paired context to the best mean of the three target-only
methods. A useful order signal should gain at least **five percentage
points**, remain positive omitting any one block (reselect the baseline)
and beat the reversed partner overall. A repeated layout or generic
frequency effect might do just as well without the directed partner.
Reject the joint forecast if any condition fails. Report paired wins and
losses, sites found, proposals, abstentions and untouched alerts separately.
Also omit Huacho and Pachacamac together because KH0192 lists Pachacamac.

Stop after this enumeration. These related perturbations do not support
independent sampling intervals or significance tests. Use the omission
range to describe sensitivity. There is one decision rule, no multiplicity
adjustments or retuning. Stop on empty blocks, bad hashes or verification
failure. Withdraw for leakage, mistaken pair specification or disagreement
with the source recount. Record deviations in E11.md.

Run `python scripts/inputs.py`, `python scripts/build.py` and
`python scripts/reading_repair.py freeze`. Commit the local forecast CSV's
SHA-256 before `python scripts/reading_repair.py score` can compare to
injection labels and write aggregate JSON. Recount independently from the
raw S01 tables with `python experiments/check_reading_repair.py`.
