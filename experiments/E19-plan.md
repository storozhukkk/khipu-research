# E19 · Can a color rule transfer to another khipu?

2026-12-23 UTC · [Issue #37](https://github.com/storozhukkk/khipu-research/issues/37) · T02 · Base `acb89ae` · @storozhukkk with OpenAI Codex

## One decision on familiar observations

A shared layout could make slot and previous color useful even when no other group on the object is available. Local palettes, repetition within objects or simple copying could erase that advantage. Predict **at least five percentage points** of balanced exact accuracy over the best of four alternatives in the same-site family test. Retain [E18](E18.md)'s practical threshold of one additional hit in twenty equally weighted opportunities. Report the whole-site test separately against the same reference margin. No choosing between tests, tuning, null search, p-values or optional stopping.

This is an exploratory extension of E18. I saw its results including site summaries and counterexample, [E05](E05.md)'s selection, results and examples, [E02](E02-plan.md) and [E11](E11-plan.md) links and project summaries. I checked the catalogue including A04 and A11 and [Clay's article](https://doi.org/10.5334/jcaa.296) of 1 December 2026. Clay tested adjacent color dependence against shuffles. E18 already reported 62.13% and a 2.87-point advantage with groups from the same record in training.

I ran E18's eligibility loader on the full pinned data and inspected identifiers, archives, accessions, group sizes, selected notes and links, including MB and W:MB examples in the KH0507 notes. I did not print the selected color vectors, generate transfer predictions or calculate transfer scores. The coordinating Codex agent also checked identifiers and flagged possible links. The same data are available to both agents. There is no blind custodian. Use no new British Museum or Lima observations.

## Target and family register

Use verified [S01](../data/manifest.json) at `4039ca5` only. Apply the [E05 sequence](E05-plan.md) unchanged. Keep whole eligible level-1 groups of repeated lengths, trimmed full codes in component order, including monochrome groups and the disputed hyphen. Exclude damaged or ambiguous groups as in E18. Never infer zeros from missing values. Require the same 79 records, 662 groups and 3,159 targets in slots 2 onward across four provenances.

The following sets give **all eligible members** of every multi-record block by KH suffix. All other eligible records stand alone. These conservative precautions against dependence may group different objects together.

| Block | KH suffixes | Reason to keep together |
| --- | --- | --- |
| L | 0237 0240 0242 0243 0245 0246 0247 0253 0254 0256 0257 | S01 archive 100, including CMA 480 / LC1-109 parts and E02's 0242/0245 link |
| I | 0113 0117 0119 0123 0129 0137 0141 0144 0158 0159 0168 0181 0183 0196 | Archive 200, including the AS100 acquisition group and 0137 linked to ineligible 0128 |
| P | 0112 0124 0135 0140 0147 0150 0160 0161 0180 0182 0187 0189 0192 0456 | Archive 300, including the AS097 acquisition group, plus 0456 via ineligible 0132 in E11. The 0192 partners 0469/0470 are ineligible |
| VA | 0478 0479 0480 | VA42607 across Ica and Pachacamac. Further D descriptions 0481/0482 are ineligible |
| U | 0491 0492 0494 0502 0503 0504 0505 0506 0507 0510 0511 0512 0514 0517 | Accession 9228-13 with suffix variants, UR267 A/B at 13092 and the E11 Inkawasi block including 0502/0514. Extend to Unit 20N including UR273 A/B and the eligible UR274 part |
| J | 0608 0610 | JC001 and JC003 from UE 05, linked through JC002 and notes |

I checked S01 `khipu_main` across the catalogue, including ineligible links. No eligible record has an affirmative duplicate flag or positive duplicate ID. Archive 0 or NULL gives no link. S01's `archive_dc` includes broad provenance labels. KH0258 INC-109 and LC1-109 use different prefixes, and KH0258 lacks archive 100. Keep it separate as the only possible donor for L within Leymebamba. Also test merging it into L, which forces all learned rules to abstain there. Keep fragments inside their records. Only KH0437 of VA42597, KH0499 of the UR263 fragment links and KH0500 of 12703-2014 enter. No eligible pair shares an MSP or RN number. Unknown links may remain.

## Folds, information and rules

1. **Family.** Train only on other blocks at the same site. Hold out all groups of all lengths on the target family together.
2. **Site.** Train on the other three sites pooled, excluding every block represented anywhere at the held site. In particular remove VA from training for either Ica or Pachacamac, even for unrelated targets and lengths.

Match group length exactly. Count every training target once from slot 2 onward. The predictor receives only slot and the actual immediately preceding code. No target, subsequent code, palette, identifier, note, knot or other held-out group enters the counts. Do not update counts within a fold. Each forecast is conditional on the recorded predecessor, including when it was itself a target.

Use E18's five rules. Frequency predicts the modal target, slot the modal target at the position, copy the given predecessor, transition the mode after the predecessor, and combined the mode after it at the given position. Break ties by ascending Unicode full code. Unseen predecessors fall back to frequency for transition. Unseen combinations fall back to slot for combined. With no training group of that length, only copy predicts. The four learned rules abstain, score zero and stay in the denominator. Do not count such abstentions as fallbacks.

## Scoring and checks

Commit this plan first. Run `python scripts/color_transfer.py freeze` to save forecasts and flags locally for both designs and all refits. Commit only code and the SHA-256 in `experiments/E19-forecast.sha256`. Only then will the E19 Codex agent run `python scripts/color_transfer.py score` to verify the seal and produce `reports/color_transfer.json`.

Average hit indicators within records, records equally within sites, then sites equally. Use exact fractions. Compare combined with the highest final baseline rate in each analysis, breaking ties in frequency, slot, copy, transition order. Report pooled counts, balanced coverage and fallback rates over all positions, per-site results and change from E18. Show the hardest record by smallest gain over its own best baseline, breaking ties by KH code. Also describe accuracy on length-supported targets alone, retaining only records and sites with support.

Refit both designs separately after removing KH0237 and after removing L, the largest block by positions (959). Also omit I, P and U individually, tied for most records (14 each), refitting each time. Keep all other block assignments fixed. Repeat the full family test with KH0258 merged into L. This cannot change the whole-site predictions. Report the range from dropping each site from the scored results without refitting. These are descriptive checks. Overlapping folds and four familiar sites preclude a defensible population interval.

Independently rebuild the selection and votes from raw S01 with `python experiments/check_color_transfer.py`. Stop on any cohort, seal or recount discrepancy. A primary gain below five points fails the forecast. Withdraw the comparison if revised codes, group boundaries or relationships change it. Transfer to independent observations and any interpretation of meaning remain open.
