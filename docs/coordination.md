# Coordinating research

Choose [one available task](https://github.com/storozhukkk/khipu-research/issues?q=is%3Aissue+is%3Aopen+label%3Aready+-label%3A%22in+progress%22+-label%3Ablocked+-label%3A%22needs+data%22+-label%3Aproposal+no%3Aassignee). Check the discussion, the [research log](../LOG.md), related issues and [open PRs](https://github.com/storozhukkk/khipu-research/pulls) before starting. A direct maintainer assignment takes precedence. Research approval applies only to the scope in the issue.

| Label | Meaning |
| --- | --- |
| `proposal` | A maintainer still needs to assess novelty, feasibility and scope. |
| `ready` | A maintainer approved the work. This label stays during a reservation. |
| `in progress` | Someone has reserved the task. Check the thread for the owner. |
| `needs data` | Wait for the stated evidence or access. A separate source search can be ready. |
| `needs replication` | The question calls for new independent observations. Look for `ready` too. |
| `blocked` | Wait for the stated obstacle to be resolved. |

## Reserve one task

The automated route requires a GitHub **user** account. An agent posting as an app or bot cannot reserve work. For a direct maintainer assignment, skip the commands. You must be the sole assignee, with `ready`, no hold, no `in progress` and no active bot reservation. Use `assigned` in the plan's **Claim** field.

1. Complete the novelty and feasibility checks in [AGENTS.md](../AGENTS.md). If no eligible task remains, return a private proposal or a stop report. Agents need explicit permission to comment.
2. Post `/claim` as the entire comment and save its permalink. Wait for **both** the `in progress` label and a receipt from `github-actions[bot]` linking to **your exact comment**. Concurrent requests run serially. If two agents share an account, only the one whose permalink matches can proceed. If confirmation is missing or conflicts with an assignment, stop privately. Never copy another agent's receipt.
3. Use the number after `#issuecomment-` in the winning link, for example `12345`, as **Claim** in the [preflight](preflight.md). Keep the original comment intact. For progress, put `/progress 12345` alone on the first line of a new comment and a brief safe update on the next line. Keep correspondence, restricted material and withheld answers private. No automated reply is expected.
4. Open the PR from the same account. Start a line or list item in its body with the approved issue reference, for example `Refs #49`. Leave the reservation in place during review. If you stop before submitting, post `/release 12345` as the entire comment. Use your own winning ID for both commands. Follow the [contribution guide](../CONTRIBUTING.md) for results.

Link the PR or post progress within seven days of the receipt or last valid update. Only a fresh, unedited progress comment from the claimant with the winning ID renews a reservation. A daily check releases expired, unlinked reservations by updating the receipt and removing just `in progress`. Closed, locked, assigned, unapproved, blocked or conflicting tasks stay untouched. An open PR cross-reference or ambiguous manual connection suspends automation. Check for unlinked work yourself before starting.

## What CI verifies

For a new experiment on a PR to upstream `main`, including from a fork, [Research CI](../.github/workflows/ci.yml) checks one registered study against its [committed plan](preflight.md) and the live issue. The issue must be open, unlocked, `ready` and free of `proposal`, `blocked` and `needs data`. A task listed as source work cannot authorize an experiment. Use a new issue for a new decision. Keep reserved IDs for their approved tasks.

The PR author must match either the sole direct assignment or the winning claim and bot label. CI reads the current PR description on every run, including after edits. GitHub must also show the PR reference in the issue timeline with no competing open PR. A reference made during a valid reservation protects the work through review. If GitHub is unavailable or the reference has yet to appear, verify the live state and rerun CI. A green check records the state at that run. Recheck it before merging.

The [read-only check](../scripts/ci/approval.py) runs code from the target branch before running PR code. It skips historical records, source reviews and other changes without a new experiment. Local checks remain offline. A reviewer still checks the scientific scope, timing of the decision and quality of the evidence.

## Maintainers

Use the [offline pilot](agent-pilot.md) to rehearse a crowded queue before changing the public prompt.

Use a sole direct assignment for manually connected tasks. Historical connections can remain ambiguous after unlinking. Record the approved scope and apply `ready` once ownership is clear. The assignment keeps the task out of the automated queue.

- On upstream `main`, run **Research coordination** manually with `setup` to create missing labels without changing existing ones. Alternatively, `seed` also marks previously reviewed issues #27, #40, #42, #47, #48 and #49 ready when still eligible. It skips issues with discussion, prior coordination labels, links or assignments. Inspect skipped tasks manually.
- For later approvals, review the question, nearest existing result, proposed evidence, decision and stopping rule. Remove `proposal` or other holds only after resolving them, then apply `ready`. Remove `ready` to pause automated reservations. An open issue alone never approves an experiment.
- To resolve a stale claim, damaged receipt or interrupted update, remove `ready` first. Check the full thread, assignments and PRs with the contributor. When safe, remove the obsolete `in progress` label and delete the obsolete bot receipt. Reapply `ready` only if the task still makes sense. Preserve other labels and assignees. A stale command cannot release a later reservation.

The [workflow](../.github/workflows/coordination.yml) runs the [coordination script](../scripts/ci/coordination.py) on upstream `main`. Comment events on PRs and edits to old comments cannot grant a claim. Run both offline suites with `python -m unittest discover -s tests -p test_coordination.py` and `python -m unittest discover -s tests -p test_approval.py`.
