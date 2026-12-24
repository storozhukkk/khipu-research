# E25 · Does row identity help on two Lluta Valley khipus?

## Research preflight

- **Issue** #49
- **Claim** assigned
- **Closest work** catalog/numbers.csv
- **Gap** N28 records a proposed correspondence. Neither matching totals nor a search for low-error boundaries tests whether a particular source row predicts better than the column pattern common to other rows.
- **Alternatives** A stable column profile could account for apparent agreement. If corresponding rows share specific departures from that profile, copying the paired shares should improve on both other-row means.
- **New evidence or control** Compare with a target-only and a source-only profile, refit both without each focal row and challenge the fixed mapping with all 720 source orders and six influence checks.
- **Provenance and exposure** Thompson's Tables 7 and 8 are public. S05 reports a related search. The pair, boundaries and original outcomes are familiar. See the exposure record below.
- **Data use** development
- **Independent units** 1 previously selected pair. Six related rows allow a finite comparison within it.
- **Minimum effect** Mean total variation distance must fall by at least 0.05 versus the lower of the two baseline means. The gain must stay strictly positive after removing any single pair of rows and refitting.
- **Feasibility** All six errors and the exact rank among 6! = 720 orders can be evaluated without sampling. For six distinct one-hot profiles matched perfectly, both other-row baselines have error 1, paired error is 0 and dropping any row keeps a gain of 1. Identical rows give gain 0. These controls span the decision boundary.
- **Additional units** 0 more for this exhaustive within-pair comparison. One new, independently aligned pair is the minimum for a first out-of-sample challenge. No population test is planned.
- **If supported** Carry the fixed rule forward only to an independently linked pair with boundaries chosen without reference to numerical agreement.
- **If rejected** Retire this example as evidence of a stable five-point benefit under the stated comparison, even if the published ordering ranks first.
- **Stop when** One planned comparison and its specified checks are complete. Stop without a primary score if an essential primary cell is illegible or lacks a numerical interpretation. Never optimize boundaries.
- **Reopen when** A documented correction changes a scored cell or another independently linked pair meets the requirements below.

## Study design

2026-12-24 UTC · N28 · @storozhukkk with OpenAI Codex · base `576e487990fcc1c040a521e360352670e65e003c`.

### Exposure and inputs

[Thompson (2025, online 2024)](https://doi.org/10.1080/00776297.2024.2411789) proposed the alignment. [Muravev, S05](https://github.com/VladimirMoor/khipu-links/blob/7a5e8393cf1f630aff8b1b5484c1f7bb425048f2/docs/project_log_ru.md#L160-L185) optimized segments and shuffled clusters. That answers a different question. The agent saw the catalogue, issue, preflight example, S05's first source row and search results, and publication search snippets including numbers from the tables before committing this plan. Treat all the original answers as exposed. No scores for this comparison have been computed. There is no private custodian or blind release. After this test the same comparison is exhausted.

Use the ten printed columns of Table 7A (KH0082, AS69) and 7B (KH0083, AS70 or UR35) in order. The aligned positions are 1 through 6. Keep the paper's cluster exclusions. Check the transcription twice, against the print layout and numerical checksums or a second rendering, and compare to Medrano and Khosla's S02 workbooks `AS069.xlsx` and `KH0083.xlsx` at `167b8df` where possible. Record differences, damage and missingness. Use the printed cell values even when the later calculation from cords disagrees. Distinguish explicit zeros from empty cells. Use zero contribution only for documented absence or where the table unambiguously treats an empty cell as no contribution. Never fill unreadable entries by borrowing a margin. Do not use the margins as inputs. Preserve gaps in the source audit.

Freeze a SHA-256 digest of the actual matched share predictions from the source side before scoring. Keep scans, transcriptions and the forecast matrix out of Git. Reconstruct numerical inputs from the pinned workbooks with documented differences. The publication and both descriptions of KH0083 count as part of this same pair. No additional sample arises from related recordings or workbook versions.

### One decision

1. Divide each source row by its own sum. Predict the corresponding target shares directly. For the two controls, average the **shares** of the other five target rows and, separately, the other five source rows. Each donor is normalized individually. A prediction never uses its target row, its total or revealing margins. Normalize the focal target only for scoring.
2. Compute total variation as half the sum of absolute differences over ten shares. Average errors with equal row weights. Compare the paired mean with the lower baseline mean, never a per-row oracle. A gain of 0.05 corresponds to five of every hundred share units moved into the right columns, half the uniform share of one column. A smaller difference alone would not justify taking the rule forward.
3. Rank the paired mean among all permutations of the six source vectors at fixed targets, counting strictly better orders and exact ties including the original. Report the rank interval. Reordering leaves the column patterns intact. This rank is descriptive given the prior search and the related rows. No significance test or additional selection across settings.
4. Delete each matched row pair in turn, especially row 4 which helped identify the match. For each remaining focal row rebuild both profiles from the other four donors. Report all six new means and gains. This describes influence. A population uncertainty interval would require independent pairs.
5. Describe the sparse seventh row separately, including its support and paired distance if both totals are positive. Use Table 8 (Scenario 2) only as a sensitivity calculation under the same scoring and omission rules. Never use either check to replace the primary result. Report unavailable checks explicitly.

Reject if either primary criterion fails. Withdraw if transcription, alignment or leakage errors affect the decision. On success a new pair needs independent provenance, a documented alignment set before revealing counts, comparable columns and a separate custodian who releases the targets only after freezing forecasts. Nothing here can identify commodities or a historical direction of transfer.

### Verification

Run `python scripts/lluta.py` to verify the seal and generate `reports/lluta.json` with per-row errors, means, gains, rank counts, omissions and source checks. Run `python experiments/check_lluta.py` for a separate calculation from the records using a different distance identity and transcription checks. This verifies arithmetic on one pair.
