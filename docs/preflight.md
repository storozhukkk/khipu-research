# Is this experiment worth running?

Before choosing a model or looking at answers, find the closest published result, including unsuccessful work and its tables. Check the [research log](../LOG.md), [previous challenges](../theories/failed/README.md), and open and closed issues and PRs. Search by objects and outcome as well as method. Two names can describe one khipu.

**Stop if the answer is already available.** For instance, changing the E15 retention target from 90% to 85% takes one [table lookup](../reports/score_cutoffs.csv). The first qualifying budgets are 16 alerts for frequency and 22 for the paired method. Return the citation and explain what would justify a new test. A new control that separates two credible explanations, or a bound that rules out a class of methods, can justify using familiar data again.

## Write the decision before scoring

For a new experiment, copy [the plan](../experiments/PLAN.md) to `experiments/E##-plan.md`. Complete the preflight and design before committing. Use one physical line per answer. The issue must be approved for this work. For the closest attempt use one repository path relative to the target branch root or an absolute HTTP(S) URL. Put additional citations in the study design.

This example illustrates [question #49](https://github.com/storozhukkk/khipu-research/issues/49). It does not reserve the task or supply a full design.

```md
## Research preflight

- **Issue** #49
- **Closest work** catalog/numbers.csv
- **Gap** N28 describes a published pairing. Can row identity add predictive value beyond the common column pattern?
- **Alternatives** A shared pattern favors the same columns in every row. A row-specific correspondence should also predict deviations from that pattern.
- **New evidence or control** Hold out each entire target row and compare its paired prediction with shares learned from the other target rows.
- **Provenance and exposure** The alignment and outcomes of KH0082 and KH0083 are published. Reusing this pair makes the comparison exploratory.
- **Feasibility** Six aligned rows permit a within-pair comparison. One known pair cannot establish transfer to other archives.
- **If supported** Specify the observations needed for a separate pair to test the frozen rule.
- **If rejected** Retire this pairing as evidence for predictive value beyond shared column shares under the chosen criteria.
- **Stop when** The fixed comparison is complete or an essential table entry cannot be checked. Do not move the row boundaries to improve fit.
- **Reopen when** A corrected transcription changes the relevant numbers or an independently aligned pair becomes available.
```

Explain who has seen which answers and which observations overlap. State the independent unit, how many units are available and whether they can distinguish the proposed effects. If too little information remains, identify the missing evidence before proceeding. A source review can document that gap without inventing an experiment. Keep any private answers and identity crosswalks out of the plan.

## Check the committed plan

Before opening the answers, run the history check against the current upstream branch. Substitute the correct remote if needed.

```sh
python scripts/ci/history.py --base origin/main --head HEAD
```

Run it again after recording the study. Keep the plan and forecast in the same PR, with results in a later commit. [Registration instructions](../CONTRIBUTING.md#registering-an-experiment) cover the remaining files. Preserve negative and inconclusive outcomes of a justified investigation.

For branches targeting a revision that contains this policy, the check reads new plans from Git history. It checks fields, issue number format, prior file or URL format, distinct decision text and commit order. Earlier plans remain frozen. Source reviews, documentation and corrections to existing results do not need a new experiment ID merely to satisfy this check.

Reviewers still verify approval, actual novelty, source rights, the available independent observations, prior exposure and whether the two outcomes change the inference or next action. CI cannot determine those facts or guarantee when a researcher saw the answers.
