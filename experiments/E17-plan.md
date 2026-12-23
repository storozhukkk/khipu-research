# E17 · Can Santa Valley maps agree on the wrong pendant?

2026-12-23 UTC · @storozhukkk with OpenAI Codex · [Issue #28](https://github.com/storozhukkk/khipu-research/issues/28) · base `cbe5be77684d4f4e99e64125815e5b050b120317` · [Forecast](E17-forecast.csv), SHA-256 `df4fbd303b4c6303a5b26bc3b24d74721e047b269ee97eb68fad27d2143b8eff`.

## Prior exposure and decision

I read [Aguiar v1, §II](https://arxiv.org/html/2612.31802v1) and [E08](E08.md), including the four candidate maps for the published example, the positions discussed there and the 2,330 of 2,862 synthetic lists fixing at least 50 rows. I built the index and searched the catalogue and bibliography. I have not scored the two-edit cases. This is an exploratory extension on a familiar object, relevant to the address checks needed for T01. The generating addresses are synthetic. The research agent will score them after committing the forecast.

With two errors and only one allowed, the true map cannot survive. The search might always fail visibly or leave the difficult rows ambiguous. Alternatively, moving the omission could absorb an edit and leave an apparently precise but wrong match. **Primary forecast** — at least one case fixes 50 or more rows with at least one wrong address. **Secondary forecast** — at least one case assigns a wrong address even with two or more maps left, regardless of how many rows are fixed. Zero instances reject the corresponding prediction.

## Enumeration

1. Reproduce the E08 benchmark. Use [S01](../SOURCES.md) revision `4039ca5`, KH0324 = UR088 = Santa Valley No. 1. Order 54 primary pendants by investigator number and count 48 direct level +2 children by parent link. Zero means no recorded direct child. Retain all damage and zero lengths. Stop on a failed input check, missing link, changed frame or benchmark disagreement.
2. Omit each pendant in turn. Add one branch to each of two distinct rows in the remaining forward list. Keep all 54 × C(53, 2) = 74,412 cases, even when lists coincide. Feed only the branch counts to the search. Withhold the generating addresses, omitted position, edited rows, physical attributes, knot values and notes.
3. Compare each list to the same 5,724 maps as E08, spanning every omission, start and direction. Count rows with unequal branch counts. Keep maps with at most one disagreement and repeat with at most two. Only then use the generating addresses. With two allowed, every case must include its generating map and have no wrong unanimous rows. Stop on a control failure.
4. Report empty searches separately. Among nonempty searches, classify each row as unanimously correct, unanimously wrong or ambiguous (abstain). A single map fixes all rows. Count lists with any wrong fixed row, the subset fixing at least 50 rows and the subset with multiple surviving maps. Report both budgets by omission and overall. Show the case with the most wrong fixed rows, breaking ties by smallest omitted pendant, then by the two edited row numbers in ascending order.
5. Stop after this enumeration. All cases reuse one record and one recorder context. Removing this archive leaves no observations. No inference from independent samples, significance tests or historical error rates is possible. Recompute if the parent links change. Keep the handwritten sheet and physical identity questions open.

After building the database, run `python scripts/santa_errors.py` for JSON totals and a CSV by omission. Run `python experiments/check_santa_errors.py` to reconstruct the counts directly from raw S01 and check the full enumeration by a different method. Withdraw the results on any discrepancy. Record deviations in the study.
