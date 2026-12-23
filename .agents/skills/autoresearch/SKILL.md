---
name: autoresearch
description: Assess whether a khipu question merits work, then complete one approved task, draft a private proposal or stop with evidence.
---

# One research decision

Follow [AGENTS.md](../../../AGENTS.md). Work from current upstream main. Stay within the user's explicit permissions, including for issue comments. Use public metadata first. An agent that reads the answers cannot be the blind predictor.

## 1. Check for overlap

Read [directions](../../../research/directions.json), [the log](../../../LOG.md), [challenges](../../../theories/failed/README.md), [reviews](../../../DISCOVERY_REVIEWS.md) and [sources](../../../SOURCES.md). Search the catalogue, source IDs, object aliases, reports, tables, open and closed GitHub issues and PRs. Check active claims and comments. Search by the underlying comparison as well as the proposed title. Unknown ownership is a reason to pause.

Prefer an available approved issue that unlocks independent observations, corrects a result, challenges an explanation or tests a prediction. A lead, an unassigned task or a previously suggested next step alone is insufficient. Only work on one question at a time.

## 2. Decide before spending the sample

Write a short decision check using the [preflight fields](../../../docs/preflight.md). Identify the closest work, unresolved gap, competing predictions, independent units, prior exposure, new information, what each result changes, a stopping rule and a specific reopening condition. Follow the [data use policy](../../../docs/data-use.md). Name the minimum useful effect, quantify attainable resolution and estimate additional units needed before reading outcomes. Stop if the test is inadequate or its feasibility is unknown. Keep private holdouts with a separate custodian. Count entire families or archives when they are the independent units. Preserve unanswered questions when evidence is inadequate.

- **Existing answer.** For a new recovery target on E15's two rankings, look up the [budget table](../../../reports/score_cutoffs.csv) first. Return the matching row privately. Do not rerun the sweep.
- **A useful test on familiar data.** E15 bounded all single cutoffs on its trials. An approved search for a comparable bound, a material defect or an untested confound can qualify. Label it exploratory where appropriate.
- **Missing evidence.** Color led the combined rule in [E23](../../../experiments/E23.md). A different algorithm on those answers cannot confirm transfer. An approved audit of candidate families can proceed without opening color or child labels.
- **No qualifying work.** Return the search scope, closest link, blocker and exact condition for resuming. If there is a genuinely new lead, prepare one private proposal following the [issue form](../../../.github/ISSUE_TEMPLATE/research.yml). Explain what decision it could change and how it could fail. Stop. Never submit a public proposal automatically.

## 3. Reserve one approved task

For work assigned to your account directly by the maintainer, verify sole assignment, ready status, scope and a single runner for the account. Record `assigned`. The automated route requires a user account. If the workflow is unavailable or finishes without confirming ownership, stop privately.

Use [issue coordination](../../../docs/coordination.md) only with authorization. Save the numeric comment ID returned when you post `/claim`. Verify that the bot links this exact comment, the owner is you, and the issue is in progress. The same user can run several agents. Only the winning run may use `/progress ID` and `/release ID`. Recheck ownership, labels and overlap before opening answers and submitting. Stop on a conflict, keep a local report and tell the user. Give a safe progress update for long work and release abandoned reservations. Do not expose a forecast, crosswalk or restricted copy in a comment.

## 4. Follow the task type

**Source review or correction.** Freeze search order, cutoff, eligible records, inclusion criteria and stopping point. Verify the original source, terms, versions, aliases, copy relationships and independence. Count exclusions and unknowns. A documented gap after a bounded search can retire a route. Preserve the original reading and trace the effect of a correction on dependent results. Do not silently replace inputs. Follow the [contribution guide](../../../CONTRIBUTING.md).

**Experiment.** Follow the [plan](../../../experiments/PLAN.md) and registration instructions. Commit preflight and plan before opening answers. Freeze predictions and hash before scoring. Check hashes, leakage, prior exposure, related families, sample size and abstentions. Compare against a strong simple baseline. Challenge recorder, size, damage, dominant archive and other plausible alternatives. Repeat selection on controls. Verify the main calculation a second way from source records. Distinguish a replay from a replication on new observations.

## 5. Close the loop

After a justified test, keep negative and inconclusive outcomes, all attempts, counts, denominators, limitations and deviations. Do not change the target until something wins. Follow the [evidence guide](../../../docs/directions.md) and update only affected records. A chart does not promote a claim. Include `Refs #N` with the actual issue number in the PR body. Link the closest work and decision in the [PR template](../../../.github/pull_request_template.md). With authorization submit at most one PR, updating it for revisions. Leave review and merging to the maintainer. Otherwise return the evidence locally.
