# Research directions and evidence

The [register](../research/directions.json) supplies the roadmap on the dashboard. It covers selected questions where an earlier finding changes what we should try next. The [research log](../LOG.md) keeps the wider history.

Start with the question, read the linked evidence and check the [current issues](https://github.com/storozhukkk/khipu-research/issues) for availability. The register records scientific decisions. Only a maintainer can approve a task for contributors. Follow the [coordination guide](coordination.md) before starting.

## When to continue

| Direction status | Decision |
| --- | --- |
| `open` | A specified comparison or source check can proceed on available material. |
| `needs-data` | The main test awaits new observations. A linked source review can help find them. |
| `blocked` | Another prerequisite is missing. Name it and the check that would clear it. |
| `exhausted` | The stated approach has reached a limit on these inputs. Record what must change to justify another attempt. |
| `resolved` | The narrow question has an answer. Describe its scope and what could call it into doubt. |

For example, [E15](../experiments/E15.md) checked every alert budget for two rankings on eight blocks. Look up another budget in the [table](../reports/score_cutoffs.csv). A rule that changes the ranking could justify a new test. [E01](../experiments/E01.md) explains the origin of a catalogue correction. Whether a prediction can succeed before a new inspection remains open.

## What each source establishes

Assign a level to each link for the specific claim it supports. A single report may test one prediction and suggest another. Keep the experiment's registered outcome separate. A negative finding can qualify as `tested` or `replicated`.

| Evidence level | What a reviewer should be able to verify |
| --- | --- |
| `proposal` | A question, a competing explanation and a way to tell them apart. |
| `candidate` | A traceable source with an unresolved check, such as object identity or recording history. Keep it out of the analysis until the check passes. |
| `exploratory` | A pattern, comparison or discrepancy found with prior knowledge of the answers. State what was already known. |
| `tested` | A planned test or bounded audit with defined selection criteria, a reproducible result and explicit limits. |
| `replicated` | A separate test of the same claim on independent observations, with overlap and prior exposure checked. Recalculating the same records verifies arithmetic only. |
| `withdrawn` | A documented reason to stop relying on the result. Retain the original and link the correction or review. |

For instance, [E23](../experiments/E23.md) tested whether four features together improved a prediction. Color alone did better in that comparison. Testing color as a separate hypothesis needs independent families. A new catalogue code alone cannot establish independence.

## What progress means

The following baseline covers the nine selected questions on the initial roadmap. Counts are scoped to the record in each row. Avoid adding them into a score. Revise this table alongside the register when a reviewed result changes a decision, and preserve the earlier assessment in [review history](../DISCOVERY_REVIEWS.md).

| Measure | Baseline | Scope and evidence |
| --- | --- | --- |
| Narrow questions answered | 1 | [E01](../experiments/E01.md) explains why the recorded value changed. The original purpose of the khipu remains open. |
| Catalogue corrections traced to evidence | 1 published correction | Thompson's correction from a drawing, UR067 p13, recounted in E01. Credit belongs to the original researcher. Physical confirmation is still separate. |
| Families eligible for a blind correction test | 0 verified among 10 leads | [T01](t01-evidence.md) requires both a confirmed change and a confirmed unchanged reading. The true number in the archives is unknown. |
| Questions with independent replication | 0 recorded | Count distinct directions with independent observations and a reviewed `replicated` link in the [register](../research/directions.json). |
| Approaches with a demonstrated limit | 1 | [E15](../experiments/E15.md) covers the two fixed rankings on its eight blocks. Different rankings remain possible. |
| Correct predictions sealed before an independent inspection | Pending | The [blind protocol](../theories/current/README.md) has no eligible denominator yet. Synthetic trials and a known six cannot supply this number. |

## Updating the register

1. Reuse the existing `id` when the question is unchanged. Write a plain-language `question`, a scoped `finding` and a concrete `next` check or reopening condition. Give each evidence link a repository-relative `path` to a public record and a `level`. Keep private readings and links between predictions and hidden answers out of the register.
2. Link a related issue by number and describe it in `tasks` as a `source` review or an `experiment`. Leave `issues` empty when there is no related task. When a task ends, replace or remove its link and task entry, preserving the result and issue reference in the [log](../LOG.md). GitHub carries live availability and ownership.
3. Add each new English question, finding, next step and task title to the [roadmap dictionary](../site/i18n/roadmap.json) with Russian, Ukrainian and Spanish translations. Check the [dashboard](../CONTRIBUTING.md#research-dashboard) in all four languages.
4. Explain changes to a claim in the [review history](../DISCOVERY_REVIEWS.md). Ask the maintainer to review the evidence and its scope before changing a level or milestone. A passing build checks the files and calculations. Scientific judgments require review.

Track progress by the question answered, the correction verified, the claim revised, the independent observation secured or the limit established. For a blind prediction, preserve the forecast made before inspection and report successes, failures, abstentions and the eligible denominator. Cite the records behind each count and leave unknown quantities open. Merged contributions and repeated calculations do not measure independent support.
