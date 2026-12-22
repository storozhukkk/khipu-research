# E05 · Does adjacent color repetition survive group and position controls?

2026-12-22 UTC · T02 · [Issue #4](https://github.com/storozhukkk/khipu-research/issues/4) · Base `07c00f7` · @storozhukkk with Codex

## Prior exposure and scope

I read [Kevin Clay's article](https://doi.org/10.5334/jcaa.296), inspected the extraction logic in [S6](https://doi.org/10.5281/zenodo.23168603) and read [E02](E02.md) before planning. Clay reports 9,624 same-color transitions out of 19,233 and excess adjacent-color information at all four provenances against order shuffled within objects. E02 reports 88/129 exact codes for position versus 68/129 for a cross-record dictionary. A11 already studies color repetition by position. A04, A05, A15, A18 and A21 discuss coding, controls or related effects.

This is an exploratory extension on shared records. All 213 records have appeared in Clay's analysis. I checked S01's checksum, schema, site and recorder counts, group sizes and damage eligibility without scoring colors. I know aggregate results from the literature and E02 including its selected pairs. I have not inspected the new conditional match rates. Codex will read the labels for these calculations only after committing this plan and [forecast](E05-forecast.csv), SHA-256 `30f68e6ee25946e901df880a2aab14482b6654084fbf1dc5a643490c371ad45b`. No training, held-out archive or independent blind test.

## Fixed comparisons

Use the [S01 snapshot](../data/manifest.json) only. First recount Clay's published self-transitions as an extraction check. For Ica, Incahuasi, Leymebamba and Pachacamac, take the first nonempty COLOR_CD_1 alphabetically per non-primary cord ID as in S6, drop uncolored cords, order all levels by CORD_ORDINAL then CORD_ID within each record. Report denominators by site. No test of mutual information or all aspects of the original paper.

For the extension use those four provenance labels and group level-1 cords by object and cluster ID. Require a known cluster, at least three pendants, exactly one of each CLUSTER_ORDINAL from 1 through group size, no broken or cut ends (B/C), and a single usable non-primary color row per pendant joined on both IDs. Adopt E02's trimmed FULL_COLOR with component order intact, rejecting blanks, question marks and the token PK. Do not require positive knots or diverse palettes. Exclude whole ineligible groups to avoid bridging gaps. A zero count means no matches. Report exclusions and keep only group sizes appearing at least twice on the same object.

For each surviving record compare the fraction of consecutive within-group slot pairs with identical codes against two exact expectations on precisely these pairs.

1. **Group palette.** Shuffle slots uniformly within each group. For each adjacent pair use the chance of drawing two matching codes from that group without replacement.
2. **Position.** Independently shuffle each slot across equal-length groups of that record. For each adjacent pair use the dot product of the two slots' empirical color frequencies. This preserves repeated layouts in the marginals.

These controls constrain different features separately. A high same-color rate could simply reflect monochrome groups or repeated columns. If proximity adds a sizable excess under both comparisons, I predict at least **5 percentage points over each baseline in every provenance**, a practical margin set before scoring. Weight adjacent pairs equally inside records, records equally inside sites, sites equally in the overall summary. This is a single conjunctive forecast with four reported site outcomes. A site with fewer than three eligible records abstains and prevents a pass. No significance tests, parameter search, interim stopping or second attempt. Do not move the threshold after scoring.

## Dependence and checks

Treat each S01 ID as a catalogue record. No pairing across objects. Keep possible copies, fragments and aliases within their provenance block for sensitivity. Report the range after dropping each provenance in turn, including the largest by eligible record count. This is a descriptive robustness range. Shared records, unknown links and just four blocks preclude a defensible population confidence interval. Show the largest counterexample by smallest record gain over its stronger baseline, breaking ties by KH code.

Repeat descriptively with UR records alone to reduce recorder confounding and with first-listed COLOR_CD_1 on the same groups to isolate coding sensitivity. Report coverage and any missing first codes. A reversal limits interpretation. If a correction changes eligibility or counts, rerun and withdraw the affected comparison. A separate archive with independently documented group boundaries is needed to test transfer.

Run `python scripts/color_order.py` to produce `reports/color_order.json`. Verify from S01 with `python experiments/check_color_order.py` using a separate calculation that counts matching candidate pairs directly. Keep the published count check distinct from the new comparison and disclose deviations in the study page.
