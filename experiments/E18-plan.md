# E18 · Does the previous pendant's color improve predictions beyond slot?

2026-12-23 UTC · [Issue #29](https://github.com/storozhukkk/khipu-research/issues/29) · T02 · Base `cbe5be7` · @storozhukkk with OpenAI Codex

## One comparison

If the same slot follows different color patterns in repeated groups, knowing its predecessor may help distinguish them. If a common layout, a dominant shade or simple copying explains most hits, splitting the training counts further may even lose accuracy. I forecast that **slot and previous color together will beat the strongest of four baselines by at least 5 percentage points** on the balanced accuracy below. As in E02 and E05, five points is the minimum useful improvement, roughly one more correct reading in twenty equally weighted opportunities.

This is an exploratory extension on familiar data. I read [E02](E02.md), [E05](E05.md), their aggregate results and E05's example and exclusions, including KH0117 and KH0237. I checked [Clay's paper](https://doi.org/10.5334/jcaa.296), the catalogue including A04 and A11 and S05 entries G108 and G334, including examples of repeated layouts. Clay measured adjacent color information against shuffles. E05 measured identical neighbors. Neither statistic gives this held-out accuracy. No E18 predictions or scores have been viewed.

## Training and withholding

Use only the [S01 snapshot](../data/manifest.json) at `4039ca5`. Reproduce [E05's full-code selection](E05-plan.md) with the same sequential exclusions. Keep the disputed bare hyphen for the main comparison. Require 662 groups, 79 records, 3,159 adjacent pairs and all four sites. Retain monochrome groups. A gap, invalid reading or broken or cut end excludes the whole group. Preserve component order. No features from knot readings or metadata.

Within one catalogue record and group length, hold out one entire group at a time. Train only on slots 2 through the last of every other eligible group of that length on that record. Use slot 1 as a predecessor only. At each held-out target supply only its slot and the actual full code immediately before it. Do not expose the target, later codes, palette or group ID to the predictor. Never adjust counts from test answers. The same cord may serve as input for the next task, and groups rotate into training in other folds. These are one-step forecasts conditional on catalogue selection and a known predecessor.

For any nonempty count table take its most frequent target code, breaking ties by the lexicographically smallest full string in Unicode order.

- **Frequency** uses all training targets.
- **Slot** uses targets at the given slot.
- **Copy** repeats the given predecessor literally.
- **Transition** uses targets following the given predecessor at any slot. Fall back to frequency if unseen.
- **Combined** uses targets with both the given slot and predecessor. Fall back to slot if unseen.

Every slot has training support by construction. Any abstention scores zero and stays in the denominator. Log fallback counts and rates. Record the forecast SHA-256 for all five rules and fallback flags in `experiments/E18-forecast.sha256` in a separate commit before Codex scores any predictions. Keep individual forecasts local. Run `python scripts/previous_color.py freeze` and only after the commit run `python scripts/previous_color.py score` to verify the seal and produce `reports/previous_color.json`.

## Decision and limits

Count exact full-code hits equally across target positions within each record, average record accuracies equally within each site, then average sites equally. Subtract the **highest final baseline accuracy** from combined accuracy. Select the strongest baseline afresh for each descriptive subset. Also show the direct contrast with slot. Use exact fractions for the decision. A gain below five points fails this one forecast. No tuning, interim decisions or inferential tests.

Report site results, pooled hits, the lowest record gain over its strongest baseline (break ties by KH code), omission of each whole site including the largest, and a separate run excluding KH0237 entirely as in E05. Treat these as sensitivity checks only. Groups are nested in familiar records, with possible shared aliases and recorder effects. No method pools training across records. Use the site omission range to describe variation. Four sites and uncertain dependence do not justify a population interval. Boundaries may themselves reflect color. No claim about new archives, field observers or meaning follows.

Verify with `python experiments/check_previous_color.py` by rebuilding the groups and votes from raw S01 with SQL. If coverage, the seal or the independent calculation fails, withhold the result. Withdraw it if corrected identities, codes or grouping change the comparison. A new test requires independently delimited groups and fresh records.
