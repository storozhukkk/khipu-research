# E22 · Do possible totals account for the excess of final zeros?

## Research preflight

- **Issue** #40
- **Claim** assigned
- **Closest work** experiments/E07.md
- **Gap** E07 varied weights, identity and damage. It never removed possible totals before recomputing distinct readings within the same accessions.
- **Alternatives** A concentration at group edges or top positions predicts a drop there. Broad heaping or a shared transcription convention can persist elsewhere.
- **New evidence or control** Flag positions without using numerical equalities. Compare removal with equally many matched removals and check two editions at the same addresses.
- **Provenance and exposure** The public E07 readings and comparisons are familiar. S01 and S02 overlap. No new independent observation or withheld answer.
- **Data use** development
- **Independent units** 1 fixed corpus for the finite comparison. The 321 accession weights are not independent draws. No split or population inference.
- **Minimum effect** Require at least 2 percentage points less excess within common accessions, E07's practical margin, about one ninth of its published excess.
- **Feasibility** Before tabulating any new endings, E07 eligibility and layout alone give 224 mixed accessions, 81 with no flags and 16 with flags only. All 305 survivors can be compared exactly. A 2-point drop requires 6.1 summed accession units, or a mean of 2.724 points among the 224 affected. A full unit on one survivor moves the mean by 0.328 points.
- **Additional units** 0 for the complete paired census. New independently labelled totals and intact units are necessary for a causal test. Their required number is unknown.
- **If supported** Prioritize a documentary audit of roles at the flagged positions, checking matched removal before attributing the change to placement.
- **If rejected** Retire removal of this structural proxy as a two-point explanation on E07. Other totals and reporting effects remain possible.
- **Stop when** Complete the single frozen comparison and diagnostics. Abstain on a failed E07 recount, changed coverage, bad input hash or verifier disagreement.
- **Reopen when** Corrected identifications, documented role labels or a separately checked transcription with an intact units position can change the comparison.

## Study design

2026-12-24 UTC · @storozhukkk assigned [#40](https://github.com/storozhukkk/khipu-research/issues/40). OpenAI Codex designed the study at `576e487`. This continues E07. Before design I read the published [E07](E07.md) results including the size, archive and damage checks, prior work on Puruchuco, UR006, Ica, KH0082/83 and G106/G213 references. I checked [Bonilla v1.0](https://doi.org/10.5281/zenodo.24759304), especially the P4xx file. P438 tags arithmetically detected totals for the nine contrast. P441–442 examine digit profiles and hundreds with other denominators. I also saw KFG examples including KH0005, KH0011, KH0049 and KH0590 and checked S01 eligibility counts and S02 metadata. Treat **every** related object and edition as exposed. No custodian, blind reuse or independent replication. Score once after committing the plan and CSV forecast, verifying its SHA-256.

### Which cords might record totals?

Use the [pinned](../data/manifest.json) S01 `4039ca5` population and exclusions of [E07](E07-plan.md) unchanged, including level +1, knotted end K, no zero contributions and sum 23–992. Keep a ledger by end including missing knots, recorded zero sums, mixed readings and sums outside range. Require 5,619 eligible cords and 3,978 distinct accession-values. Count positive multiples of ten only.

Make one deliberately broad flag. Use **all** level +1 rows for each KH and positive cluster ID. Require unique slots 1 through group width. Flag first and last in groups of at least three, where two other cords could supply terms. Also flag any level +1 cord with classification T or TPA, even in invalid groups, as a possible top by analogy with S01 grouping codes. Report top, edge, interior, short and invalid separately, top first. No role is certain. An edge can be ordinary. Indexed totals could be inside. [KFG location](https://www.khipufieldguide.com/notebook/analyses/pendant_pendant_sum_location.html) motivates checking both ends, [N12](../catalog/numbers.csv) warns that correspondence can also run across groups. No search for sums, values, colors, fitted spans or corrections to define the flags.

### Decision and checks

1. For each accession compute 100 × (share ending in 0 − mean of shares ending in 8 and 2). Remove flagged **cords** then make a fresh set of values. Average equally over survivors before and after. Forecast a reduction of at least 2 points on this paired comparison using exact fractions. Report full, lost and paired baselines and the change due to losing entire accessions. Count paired directions and report the strongest reversal, breaking ties by KH. Repeat retaining every eligible cord.
2. As a placement control, permute flags within KH × cluster × magnitude (23–99, 100–299, 300–992). This fixes record size, preservation K and the counts removed in each stratum. For 199 draws use one Python Random(22040) stream. Order strata by KH, cluster (missing as −1), then band. Shuffle fresh flag lists in cord ID order only in mixed strata. Rebuild the distinct paired statistic on every draw. Report movable coverage, mean, range and ties or exceedances. This conditional reference assumes exchangeable positions within strata and can leave many flags fixed.
3. Report the ten ending shares before and after and with repeats. For distinct values before and after, contrast multiples of 5, 10, 50 and 100 with the mean two units either side. Use complete centers only, retaining all eligible readings in each denominator. Also check tens against ±1, fives excluding tens against ±2, and fifties and hundreds against ±10 to separate coarser concentration from a general excess at tens. A broad rounding account predicts peaks over neighbors, including extra peaks at coarser scales. None is unique to rounding.
4. Omit each archive code (zero or missing together), E23 connected block and attributed series in turn. Give ranges instead of a sampling interval. For S02 `167b8df`, require one summary row for KH with the same E07-normalized museum number. Use workbook sheet 2 Investigator_Name, otherwise unknown. These are recording series, never proof of the original observer. Keep the current and original S01 prefix omissions too. For pairwise comparisons between named series use common cells of magnitude as above, original distinct record size (<10 or ≥10), and broken/cut share among all level +1 (<25% or ≥25%). Within each cell average accession-specific excess equally, then use the smaller accession count per cell as the common weight. Abstain without overlap.
5. For an edition check on those unique accession matches require consecutive positions 1…n in both editions with the same n, unique S02 p-number names excluding subsidiaries, no S02 top attachment or S01 T/TPA and no S01 negative level. Compare S01 eligible positions with S02 K, integer Value in range in the same magnitude band. Use the workbook's main reading only. Count exclusions, exact matches, gains and losses of final zeros, then deduplicate separately per edition and compare equal-accession excess. Same addresses need not mean same cords. Both editions reuse earlier work including Harvard KDB and Ascher descriptions.

One primary decision. No significance tests or selection among diagnostics. Report all secondary contrasts descriptively as a family with no separate claims. They cannot reverse the decision. Withdraw if a source or implementation correction changes the result.

After the corpus build run `python scripts/round_values.py` for `reports/round_values.json`, then `python experiments/check_round_values.py` for an independent SQL recount of the primary and repeat contrasts from S01. Keep raw files and per-cord mappings local.
