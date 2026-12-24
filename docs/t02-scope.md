# T02 · Can the 54 unmatched labels supply a separate sample?

Frozen source review, 2026-12-24 UTC · [Issue #48](https://github.com/storozhukkk/khipu-research/issues/48) · base `1e5fe95` · @storozhukkk (owner), OpenAI Codex (review and recount) · **Claim** assigned

## Decision before inspecting identities

[E23](../experiments/E23.md) selected color as a promising single feature on S01. Its permutation test concerned a combined vote. [E10](../experiments/E10.md) also found a second catalogue can reuse the same observations. Extra labels could represent independent fieldwork, another edition of familiar objects, or distinct objects from a familiar archive.

The decision here is whether to send **at least one** plausible new family to a separate reviewer. One verified overlap changes the eligible set. The resolution is one record out of 54, then one family after grouping. There are 0 verified independent families at entry, at most 54 if every record is independent. Additional families needed for prediction are unknown until the family count, coverage, meaningful improvement over layout and preservation controls, and power are settled separately. No scoring, sampling, or new experiment.

## Search in order and stop

1. Verify the [manifest](../data/manifest.json) and rebuild locally. Reproduce the issue's exact anti-join in workbook order, independently from raw S02 `okr_name` against S01 `khipu_main.OKR_NUM`. Require agreement on all 54 keys. Check the issue's prefix distribution and nonempty literal museum-number matches. Stop on a discrepancy. No additions, substitutions or expansion to later editions.
2. Compare these 54 against all S01 records and one another. Use identity fields only (catalogue, workbook, investigator and accession identifiers, museum, region, provenance, archive, ownership or observation history). Check [E10's registry and supplement](../SOURCES.md#e10--open-quipu-and-neighboring-ids), [E23's family rules](../scripts/subsidiary_links.py), then S05 and earlier project use. Follow only identity leads for these records in the source catalogues and their cited documentation available by 2026-12-24. Inspect S05 and previous reports through identifier searches without returning readings. Distinguish exposure of an identity from use of its outcomes.
3. Check the two formats using schema, headers and publisher documentation only. Require support for ordered full color, group and ordinal position, direct parent reference within the object, damage and the distinction between an absent link and missing recording. Leave unknown coverage open. End after the 54 and this schema check, even if access or coverage is incomplete.

## Exclusions in priority order

- **Repeat.** Require documented equivalence, or agreeing investigator identity and accession within a compatible collection. Preserve conflicting evidence. A prefix, normalized token, bare accession or coincident numeric database key alone cannot prove identity.
- **Related or exposed.** Hold back possible fragments, common field records, known family links and prior analytical use. Extend E23's conservative links by shared collection and provenance where archive is missing, alias stems and accession stems. Treat these as risk flags. Check the series namespace before equating labels. Keep editions and connected relatives together.
- **Unresolved.** Hold back conflicts, uncertain origin, insufficient identity or uncertain separation from development observations. Count separately from a demonstrated repeat.
- **Candidate.** Require traceable object and observation provenance, no remaining overlap flag and no known answer exposure. Group by linked archive or recording series if finer independence is unverified. Report families separately from labels. Schema support alone cannot establish completeness.

Published decisions, the issue's aggregate leads and schema names are known at freeze. This is development work under the [data policy](data-use.md). Do not inspect individual colors, link fields, counts, notes or profiles, or publish lookup keys or crosswalks. A separate custodian must verify any candidate's independence, rights, completeness and exposure before sizing a test. If none survive, park the comparison until new independent records or authoritative identity and recording evidence change an exclusion. A failed search concerns these labels only.
