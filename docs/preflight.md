# Is this experiment worth running?

Before choosing a model or looking at answers, find the closest published result, including unsuccessful work and its tables. Check the [research log](../LOG.md), [previous challenges](../theories/failed/README.md), and open and closed issues and PRs. Search by objects and outcome as well as method. Two names can describe one khipu.

**Stop if the answer is already available.** For instance, changing the E15 retention target from 90% to 85% takes one [table lookup](../reports/score_cutoffs.csv). The first qualifying budgets are 16 alerts for frequency and 22 for the paired method. Return the citation and explain what would justify a new test. A new control that separates two credible explanations, or a bound that rules out a class of methods, can justify using familiar data again.

## Write the decision before scoring

For a new experiment, copy [the plan](../experiments/PLAN.md) to `experiments/E##-plan.md`. Complete the preflight and design before committing. Use one physical line per answer. The issue must be approved for this work. For the closest attempt use one repository path relative to the target branch root or an absolute HTTP(S) URL. Put additional citations in the study design.

This example illustrates [question #49](https://github.com/storozhukkk/khipu-research/issues/49). It does not reserve the task or supply a full design.

```md
## Research preflight

- **Issue** #49
- **Claim** 12345
- **Closest work** catalog/numbers.csv
- **Gap** N28 describes a published pairing. Can row identity add predictive value beyond the common column pattern?
- **Alternatives** A shared pattern favors the same columns in every row. A row-specific correspondence should also predict deviations from that pattern.
- **New evidence or control** Hold out each entire target row and compare its paired prediction with shares learned from the other target rows.
- **Provenance and exposure** The alignment and outcomes of KH0082 and KH0083 are published. Reusing this pair makes the comparison exploratory.
- **Data use** development
- **Independent units** 1 published pair, with six related rows.
- **Minimum effect** For illustration, reduce mean total variation distance by at least 0.05 versus the better baseline and retain a positive gain in all six leave-one-row-out checks.
- **Feasibility** Six aligned rows permit a within-pair comparison. One known pair cannot establish transfer to other archives.
- **Additional units** 0 for the within-pair question. Rank all 720 permutations descriptively. Transfer requires a separate design.
- **If supported** Specify the observations needed for a separate pair to test the frozen rule.
- **If rejected** Retire this pairing as evidence for predictive value beyond shared column shares under the chosen criteria.
- **Stop when** The fixed comparison is complete or an essential table entry cannot be checked. Do not move the row boundaries to improve fit.
- **Reopen when** A corrected transcription changes the relevant numbers or an independently aligned pair becomes available.
```

Explain who has seen which answers and which observations overlap. State the independent unit, how many units are available and whether they can distinguish the proposed effects. If too little information remains, identify the missing evidence before proceeding. A source review can document that gap without inventing an experiment. Keep any private answers and identity crosswalks out of the plan.

## Can the sample answer the question?

Enter the winning `/claim` comment ID from the receipt in **Claim**, or `assigned` for a sole direct assignment on a ready issue. The example ID and thresholds are illustrative. Choose `development`, `validation` or `holdout` following the [data use policy](data-use.md). Do not reopen an exhausted comparison by relabeling the same sample.

1. Start **Independent units** with a positive count and name the unit. Resolve editions, duplicate objects and correlated families first. Use a conservative bound if identities are uncertain. If there are no eligible units, report a gap or run an approved source review instead of scoring.
2. Set the smallest useful gain over a named baseline, its units and the action it would change. For finite checks specify the decisive discrepancy and coverage. For population claims justify a power calculation, simulation or exact bound including uncertainty, multiple searches, ties, exclusions, missingness, clustering and likely attrition.
3. In **Feasibility**, show the inputs, assumptions and numerical result or a reproducible reference. Start **Additional units** with the number still needed, including zero if justified, or `unknown` and the missing information. Never borrow power from individual cords when the independent units are families.
4. If the design cannot resolve the stated gain, pause before opening answers. Return the shortfall, acquisition target or proposed narrower claim to the maintainer. An underpowered failure cannot rule out a useful effect.

### Worked example for paired wins

For one prespecified comparison with one independent binary win or loss per family, run the following scenario without looking at any outcomes.

```sh
python scripts/feasibility.py --available 8 --win-rate 0.75 --alpha 0.05 --power 0.80
```

At eight pairs, seven wins are required and power is 36.71%. The first adequate size is 23 pairs, a shortfall of 15. At 24 pairs power falls below 80% again. The search stops at 1,000 pairs.

The helper uses a one-sided exact sign test against equal win probability. Here a 75% win rate is the hypothetical minimum useful effect, chosen before scoring. Count only independent, non-tied pairs. Budget separately for ties or exclusions. The helper reports the rejection threshold, power at the available count and the first adequate count at or above it. Exact power can drop at the next integer. Check the planned final count again. This model does not apply to continuous gains, conditional permutations of a single pair, clustered trials or an adaptive search.

## Check the committed plan

Before opening the answers, run the history check against the current upstream branch. Substitute the correct remote if needed.

```sh
python scripts/ci/history.py --base origin/main --head HEAD
```

Run it again after recording the study. Keep the plan and forecast in the same PR, with results in a later commit. [Registration instructions](../CONTRIBUTING.md#registering-an-experiment) cover the remaining files. Preserve negative and inconclusive outcomes of a justified investigation.

For branches targeting a revision that contains this policy, the check reads new plans from Git history. It checks fields, issue number format, prior file or URL format, distinct decision text and commit order. Earlier plans remain frozen. Source reviews, documentation and corrections to existing results do not need a new experiment ID merely to satisfy this check.

For a new registered experiment, PR checks also verify the approved issue and reservation against GitHub. Reviewers still verify scientific scope, novelty, rights, independence, exposure, statistical assumptions and the consequences of each outcome. Software cannot guarantee when a researcher saw the answers.
