# T01 · Can we score a real correction yet?

**Seek better evidence before sizing the blind test.** In ten leads from the literature, we could verify **zero families with a real correction, zero with a confirmed unchanged reading and zero with both** under our [eligibility rules](t01-search.md). The number of families that actually have such evidence remains unknown. We have no eligible denominator for a correction rate.

[Issue #25](https://github.com/storozhukkk/khipu-research/issues/25) · [Frozen search](https://github.com/storozhukkk/khipu-research/commit/b13a5c563a04739d431f6d06740d7b2e45f6996c) · [Blind test design](../theories/current/README.md) · [Source ledger](../SOURCES.md)

## From publications to possible families

We looked for an earlier account linking physical objects and a later examination of a member. A co-mention starts the search. To count, a family needs a documented accounting link between distinct objects and an independent later check that identifies the same cord and explicitly confirms or revises the earlier reading.

| Stage | Count | What it measures |
| --- | ---: | --- |
| S02 summary | 650 rows, 647 codes | Different workbooks can name the same object. |
| S04 connections matched to S02 | 2,806 of 4,749 rows | 571 distinct codes in 263 references |
| Earlier references through 2023 with two to eight matched codes | 86 | Small groups to review |
| After initial development exclusions | 44 | 42 referenced known examples. |
| With a later reference to a member | 40 | 705 pairs of publications |
| Shortlist | 10 | Traversed 104 pairs, skipping 94 overlaps. The remaining 601 pairs were unexamined. |
| Earlier publications with relevant passages accessible | 2 of 10 | Eight had incomplete access. |
| Earlier groups with an established accounting link | 0 verified | The relationship remains unresolved where access or object identity is incomplete. |
| Later publications with relevant passages accessible | 6 of 10 | Four had only partial, bibliographic or indirect evidence. |
| Families meeting both the relationship and independent examination gates | 0 established | No family could enter scoring. |

The ten earlier groups contain 34 distinct codes. Only 18 recur in the selected later sources. All ten leads had an illustration flag, yet only three earlier titles matched our relationship vocabulary. Small publications, illustrations and recent dates favor some collections. This batch cannot estimate prevalence across archives.

## What stopped verification

We checked both sides of all ten leads against S04’s references, credits and locators, even when the earlier relationship remained uncertain. Where access was incomplete we used available excerpts, publisher records or bibliography entries and left the missing evidence unresolved. The access counts concern publications. They cannot be added to count families.

- **Relationship.** The earlier texts we could inspect discuss duplicate accounts or backups in general. We could not tie a specific accounting link to two distinct physical objects in the screened group. A title mentioning accounting and two illustrations in the same source are insufficient.
- **Source reuse.** A new diagram could be traced to a database. A photograph could illustrate an earlier observation. A disagreement between editions might arise from reformatting or relabeling. The [Khipu Field Guide’s construction notes](https://www.khipufieldguide.com/databook/DatabaseBuild.html) describe how measurements and notes from multiple sources were combined. We counted neither a repeated value nor a difference alone as verification.
- **Firsthand access.** The strongest apparent counterexample was an in-person study describing construction and preservation. Its accessible account did not explicitly recheck the same numerical reading against an earlier one. General observations of condition cannot validate a proposed repair.
- **Identity and dependence.** Some codes described parts of a joined assemblage or shared an accession. Some museum labels differed across sources. We kept such records together or unresolved. We found no basis to count separate observations merely because the identifiers differed.
- **Prior exposure.** The reviewer encountered answer-bearing descriptions and cannot make predictions on this material. Two earlier groups included codes already mentioned in study reports. We retained them in this audit and reserved familiar material for development. Eight of ten groups had at least one code appearing literally in the S05 log. A mention flags a need to check exposure. It does not prove anyone saw a particular answer.

As a sensitivity check, treat any shared S02 code anywhere in the two publications of different leads as a connection. All ten leads then form one connected component. This deliberately broad rule can join unrelated objects through surveys. It shows why ten disjoint search results cannot serve as ten independent trials.

## How to repeat the review

Use the [frozen procedure](t01-search.md) with revision `47590df` of the data manifest and study inventory. The protocol was committed separately before screening. The supplementary overlap checks above were added after selection and did not change it.

```sh
python scripts/inputs.py --fetch
python scripts/build.py
python scripts/find.py G712 --in prior
python scripts/find.py G750 --in prior
```

In the [local database](../data/README.md), use `summary.kh`, `mentions.code` and the JSON fields of `mentions` and `literature`, joined by `ref`. For a raw recount, use the ZIP member ending in `/data/khipu_summary.csv` and S04’s two data CSVs. Group repeated rows before joining. Apply the exclusion list to whole earlier references. At the stop, the two reserved reference sets together contain 20 distinct references.

For the exposure checks, search the E01–E16 study reports (`experiments/E[0-9][0-9].md`) and S05 separately for case-sensitive `KH[0-9]{4}` strings and intersect with each earlier group. For the dependency check, union the two full matched code sets within each lead, then merge intersecting sets to closure. Reviewers should keep the resulting crosswalk private.

**Access record, 2026-12-23 UTC.** We checked the [Medrano and Khosla companion record](https://zenodo.org/records/10472429) and [Thompson’s KBCR v6](https://doi.org/10.26188/25661322.v6), including the v09 column definitions. We followed S04 links, searched by title and author and tried alternative copies where links failed. The following pooled references document the source types examined. We omit object-to-source assignments and answer-bearing extracts.

- Earlier texts consulted include [Urton’s chapter, 2012](https://doi.org/10.1007/978-94-6091-921-3_2) ([Harvard copy](https://dash.harvard.edu/entities/publication/73120378-c698-6bd4-e053-0100007fdf3b)) and [Searle Hernández, June 2006](https://www.astic.es/wp-content/uploads/2017/03/Boletic38.pdf).
- Later articles include [Thompson, online 2024](https://doi.org/10.1080/00776297.2024.2411789), [Thompson, 2025](https://doi.org/10.1017/aap.2025.3), [Bongers and colleagues, 2025](https://doi.org/10.15184/aqy.2025.10237) and [Pierre Louis, Spring 2024](https://archaeology.harvard.edu/sites/g/files/omnuum7041/files/in_situ_spring_2024.pdf). We also checked the books by [Pancorvo, ed., 2020](https://www.ey.com/es_pe/insights/growth/la-historia-en-ey/quipus-quipicamayoc) and [Salas García, 2025](https://www.ey.com/es_pe/insights/growth/la-historia-en-ey/interpretacion-linguistica-quipus).
- Examples of partial access include the publisher’s [front matter, 2023](https://assets.cambridge.org/97810093/61248/frontmatter/9781009361248_frontmatter.pdf) and [chapter preview, 2025](https://doi.org/10.1007/978-3-031-83383-0_36). Titles, abstracts, catalogue matches and figure lists cannot establish that anyone examined a cord.

## What a future blind test needs

1. A separate evidence custodian should obtain permission for a fresh sample. Request dated, independent re-examinations that record confirmed unchanged readings alongside corrections, including uncertainty, broken cords and unresolved positions. Keep aliases, shared measurements and families together. Keep this review’s exposed material in development.
2. The custodian should seal the answer file outside Git and report only family counts and inspection coverage. Give predictors the earlier records with neutral identifiers and no later notes. Keep anyone who saw answers, including this reviewer, out of prediction.
3. Once eligible families exist, assess sample size, preregister the [three-slot comparison](../theories/current/README.md) and freeze predictions before the custodian scores them. Leave unassessed positions unresolved. Reopen this audit if source access, provenance or the screening counts change.

@storozhukkk with OpenAI Codex. The review agent screened the sources and repeated the selection from raw files. The coordinating agent separately checked the metadata counts in SQL. These checks use the same records. No physical examination or blind trial took place.
