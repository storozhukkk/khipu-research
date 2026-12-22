# E03 · Do missing color and knot references identify the same cords?

**D00, 2026-12-22 UTC.** @storozhukkk is responsible for the submission.
Codex designed this audit on `6eca3fe6eb108ab1e069c120fcda4ade687ce9bb`.
A separate agent checked prior work. Reserve E02 for [PR #1](https://github.com/storozhukkk/khipu-research/pull/1)
on T02. This is a source audit before using color and knot joins, with no
change to the corpus or to the physical-inspection milestones.

## Prior information and prediction

- [D00](../data/README.md) gives 526 unmatched knot rows and 416 unmatched
  non-primary color rows using the local joins. Maria Contreras
  ([A12, draft audit §3](https://github.com/Disentangle-Lab/khipu-structural-graphs/blob/7e87ebcac230f0bd8a6e585f0bf63d761710d1fb/docs/OKR_DATA_QUALITY_ISSUE.md#L38-L46))
  reports about 330 missing color IDs and 106 empty codes across the source.
  [u00dxk2, OKR #7 §4](https://github.com/khipulab/open-khipu-repository/issues/7)
  reports 124 distinct missing knot IDs. Khosla's [KDB import, §5](https://khipufieldguide.com/databook/DatabaseSQLBuild.html)
  discusses filtering orphans. S05 G556 uses primary colors separately.
  This extension asks about the intersection and its specificity.
- Prior exposure includes those margins, E01 (Puruchuco), the PR #1 summary
  including UR1084 and HP055, examples of primary links in A12 and metadata
  anomalies in #7. We built the database and read the schema. We have not
  queried either orphan ID list, their overlap or their locations. No object
  is an independent holdout. One frozen edition, no training or tuning.
- Hypothesis: missing cord rows have left both kinds of reference at the
  **same ID** more often than shared numbering gaps alone predict. Rival:
  both streams occupy the same gaps, perhaps densely or in batches, with no
  extra correspondence at the exact number. An intersection alone cannot
  distinguish these explanations or establish a history of deletion.

## Mask, population and stopping rule

Use only the [S01](../SOURCES.md) SQLite snapshot at `4039ca5`, verified
against the manifest. Freeze from raw `cord` and non-primary color keys
(`PCORD_FLAG=0`) alone. Ignore shade, blankness, notes, identities of
recorders, archive, condition, later editions, clusters and every knot field.
Store sorted distinct candidate IDs and bounding gaps locally with SHA-256.
Commit the digest and forecast code before Codex opens the knot keys.
Require exact regeneration at scoring. A separate checker will read S01
directly after release.

- One forecast per distinct integer color `CORD_ID` absent from the raw
  `cord` primary key. Predict at least one `knot` row at that ID. Bound
  each gap by consecutive existing raw cord IDs. Abstain outside the range
  and report those separately. Count null or noninteger references separately.
  Count pair mismatches with an existing ID separately from absent IDs.
  Check raw versus imported scope, primary key collisions with `PCORD_ID`,
  missing objects and IDs pointing to multiple objects. Do not relink.
- Repeated rows, aliases and editions add no forecasts. Include empty colors,
  recorded zero and unknown knot values as references. Tabulate these
  separately. A missing knot row means no hit. No inference about knot
  amounts, intactness or zero totals. Absent cords have no usable damage
  or position data. Also report overlap in both directions for all absent
  integer IDs and the rows they account for, without a many-to-many join.
- A single fixed rule. Score once on the whole snapshot. Stop on source or
  digest drift. No eligible predictions means inconclusive. Preserve failures
  and report any later checks separately. Withdraw on a source-key error,
  leakage or unresolved disagreement between implementations.

## Adversarial comparison

Primary score = fraction of issued IDs hit minus its exact mean under
independent uniform cyclic shifts of the entire candidate mask inside each
gap (include zero). Hold knot locations fixed. This keeps each gap's size,
both counts, clustering around the circle and allocation of color records
to objects and recorders. Convolve all per-gap overlap histograms to give
the central 95% null range and inclusive upper-tail probability for total
hits. Full gaps and singletons can give hits with no possible gain.
This is a conditional reference model for database numbers. Circular
exchangeability and independence of gaps are assumptions.

Require **at least 10 percentage points** above that mean (one extra useful
link per ten checks) and one-sided probability ≤ 0.05. One primary test,
no multiplicity adjustment. A nonpositive gain fails the prediction.
No variation under shifts makes exact specificity unidentifiable. Other
shortfalls leave it unsupported. Also show both one-step rotations as
local alternatives, the gap with most misses and the largest missed
knot ID by knot row count (smallest ID breaks ties).

Report the effect after omitting each color-side archive, largest object,
largest color creator group (an entry proxy) and largest gap by issued
ID count. Pool null, zero or unlinked archives as unknown. Remove every
ID touching the omitted group, keeping the knot reference fixed. Break
size ties by smallest key. Report the range across nonempty archive omissions
and flag a lost sign or empty remainder. These are sensitivity checks.
Knot rows lack an object key. We cannot infer independent families or
estimate a population interval from this census. No transfer claim.

## Reproduction

Run from repository root with Python 3.11+.

```sh
python scripts/inputs.py --fetch S01
python scripts/missing_cords.py freeze
python scripts/missing_cords.py score
python experiments/check_missing_cords.py
```

Expect a local forecast, its digest, an aggregate `reports/missing_cords.json`
and a check of both margins, intersections, eligible hits and the gap
expectation using independent SQL against the original tables. Recomputing
the same records checks arithmetic only. A historical export with intact
parent keys would test any proposed mechanism.
