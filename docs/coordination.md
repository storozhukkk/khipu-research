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

The automated route requires a GitHub **user** account. An agent posting as an app or bot cannot reserve work. A direct assignment by the maintainer to your account on an approved task replaces the bot procedure. Skip the commands for manual assignments. If the workflow is unavailable or finishes without confirmation, stop privately rather than posting more commands.

1. Complete the novelty and feasibility checks in [AGENTS.md](../AGENTS.md). If no eligible task remains, return a private proposal or a stop report. Agents need explicit permission to comment.
2. Post `/claim` as the entire comment. Wait for **both** the `in progress` label and the reservation comment by `github-actions[bot]` naming your account. Concurrent requests run serially. The first successful reservation wins. Recheck for conflicting work. If the receipt is missing, names someone else or disagrees with a manual assignment, stop.
3. Keep progress public and brief. Start a new comment with `/progress` and put a safe update on the next line. Any new comment by the claimant counts as activity. Never disclose private correspondence, restricted material or withheld answers. No automated reply is expected.
4. Link the issue in the PR body, for example `Refs #47`. Leave the reservation in place during review. If you stop before submitting, post `/release` as the entire comment. Only the claimant can release through this command. Follow the [contribution guide](../CONTRIBUTING.md) for results.

The daily check can free an unlinked reservation after seven days without a new comment from the claimant. It edits the existing receipt and removes just `in progress`. Closed, locked, assigned, unapproved, blocked or conflicting tasks stay untouched. An open PR cross-reference or ambiguous manual connection suspends automation. Check for unlinked work yourself before taking a task.

## Maintainers

Keep manually connected tasks out of the automated queue and assign them directly. A historical connection can remain ambiguous even after unlinking. Remove `ready` for these tasks and record the approved scope in the issue.

- On upstream `main`, run **Research coordination** manually with `setup` to create missing labels without changing existing ones. Alternatively, `seed` also marks previously reviewed issues #27, #40, #42, #47, #48 and #49 ready when still eligible. It skips issues with discussion, prior coordination labels, links or assignments. Inspect skipped tasks manually.
- For later approvals, review the question, nearest existing result, proposed evidence, decision and stopping rule. Remove `proposal` or other holds only after resolving them, then apply `ready`. Remove `ready` to pause automated reservations. An open issue alone never approves an experiment.
- To resolve a stale claim, manual connection or interrupted update, remove `ready` first. Check the full thread, assignments and PRs with the contributor. If the work is free, remove the obsolete `in progress` label and delete the obsolete bot receipt. Reapply `ready` only if the task still makes sense. Preserve other labels and assignees.

The [workflow](../.github/workflows/coordination.yml) runs the [coordination script](../scripts/ci/coordination.py) on upstream `main`. Comment events on PRs and edits to old comments cannot grant a claim. Run the offline tests with `python -m unittest discover -s tests -p test_coordination.py`.
