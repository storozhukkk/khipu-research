# E26 · What can the Huando top cord distinguish?

## Research preflight

- **Issue** #56
- **Claim** assigned
- **Closest work** https://doi.org/10.32873/unl.dc.zea.1617
- **Gap** Hyland's worked example uses an earlier observation alongside a later reading. Which choices about the lower quantity and the subsidiary are necessary to obtain the intact top total?
- **Alternatives** Subtracting the lower quantity could be decisive with the same subsidiary treatment, or agreement could require a particular combination of signs and sources. A separate quantity has no implied scalar total.
- **New evidence or control** Cross the lower operation with subsidiary availability and sign at fixed upper readings. Keep the damaged check and edition differences separate from sign changes.
- **Provenance and exposure** The owner and Codex team treat Hyland's published result and examples on KH0424 as exposed. The issue identifies the historical dependency, damage and loop. No comparison has been scored for E26.
- **Data use** development
- **Independent units** 1 physical khipu with four related groups, one intact focal comparison, two alignment checks and one damaged check. No split across editions.
- **Minimum effect** For fixed material, subtraction must reproduce the intact total exactly and addition must miss by at least one unit. A match requiring a specific historical input supports only that conditional comparison.
- **Feasibility** With upper sum U, lower L and a known signed contribution C, addition and subtraction predict U+C+L and U+C−L, separated by 2L. For integer L ≥ 1, a one-unit resolution suffices. Four numeric cells at most among nine choices per complete set of readings. Removing group 8 leaves zero intact focal checks.
- **Additional units** 0 for the finite audit. Testing transfer would require at least one independently documented object with complete inputs, an intact check and roles fixed in advance.
- **If supported** Identify exactly which material and subsidiary sign permit the discrimination. Distinguish conditional agreement from support in the later record alone.
- **If rejected** Report all ties, counterexamples or missing inputs and retire this comparison as evidence for distinguishing the signs under those assumptions.
- **Stop when** Groups 1, 6, 7 and 8 have been checked once under the frozen choices. Stop any comparison without a traceable boundary or essential reading and state what would resolve it.
- **Reopen when** A documented correction changes a relevant reading or attachment, or independent evidence fixes the lost material, its role or a damaged digit.

## Study design

2026-12-24 UTC · M35 / N08 · @storozhukkk with OpenAI Codex · base `0b0d034954438c6514062c1912d0a5bb6a35a6a1`. One directly assigned runner. No associated T series. No private custodian, withheld sample or release step. Reuse only to audit this arithmetic, never as fresh predictive evidence.

Use [Hyland (2024), pp. 175–176, notes 5–6](https://www.academia.edu/116497260/Knot_Anomalies_on_Inka_Khipus_Revising_Lockes_Knot_Typology), [Locke (1928), printed pp. 44–46](https://digitallibrary.amnh.org/server/api/core/bitstreams/3cd0fdfa-a879-47fb-9a20-bc531c227655/content#page=10), the [object catalogue](https://www.khipufieldguide.com/catalog/KH0424.html) and the matching records in [S01 and S02](../data/manifest.json) at `4039ca5` and `167b8df`. Read the printed columns visually. Check museum identity, orientation, group boundaries, attachments, loop, annotations and damage without using totals. Commit the resulting physical map before computing. Keep disputed identifications unresolved. The published numbers are visible during this step. Record exposure and discrepancies.

1. Use the worked example as the primary reading. Compare traceable source variants as recorded. Make no substitutions between sources except the explicit historical subsidiary in group 8. Never reconstruct inputs by balancing an equation. Distinguish a stated zero, unknown digit, damaged cord, missing observation and absent knot row. Use the published treatment of the loop and describe the consequence of counting it differently if its value is traceable.
2. Freeze a SHA-256 digest of the actual predictions before scoring. For group 8, hold the upper readings fixed. Cross add, subtract and keep separate for the lower quantity with unknown subsidiary, add the earlier observation and subtract it. Use both signs as conditional alternatives, without attributing them to an observer absent evidence. Report the upper-only subtotal as a diagnostic outside the grid.
3. Report predictions minus intact total and all exact matches. Count hits and misses only for scalar predictions with complete inputs. Mark the separate interpretation unscored even when the subsidiary is also missing, and indicate that missingness independently. Mark the other missing cells indeterminate. Group 1 and 6 checks compare the published group sums with their recorded tops. For group 7 give the compatible set from the surviving digits and check membership under the published readings and sign alternatives, without credit for an exact hit.
4. Report the entire fixed grid once per distinct traceable reading. No post-score search, adjustment of boundaries, extra signs, imputation or optimization. No sampling, multiplicity test or population interval applies. If the controls disagree, report the discrepancy and limit the affected comparison. Withdraw conclusions depending on mistaken transcription or alignment. A separate account cannot be eliminated by its lack of a scalar prediction.

Run `python scripts/huando.py` to check the seal before scoring and write aggregate comparisons to `reports/huando.json`. Use `python experiments/check_huando.py` to recompute from the cited inputs by a second method. Only reproducibility of the calculation is at stake. Publish no scans or source tables.
