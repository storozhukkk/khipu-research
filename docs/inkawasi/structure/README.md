# Inkawasi · Why 606 rows can describe 513 cords

[Source ledger](sources.md) · [Results](summary.json) · [Disagreements](differences.json)

**Counting the rows of a published khipu table can count the same cord more than once.** One rule for listing branches reproduces every printed position in four series. It gives 428 main pendants, 85 branches and 93 further references. Reading positions alone cannot establish whether the repeated amounts should also be counted again.

## Which records belong together?

[Urton and Chu (2015)](https://doi.org/10.7183/1045-6635.26.4.512) described 34 finds. We linked the 29 entries in their [detailed appendix](sources.md#excavations-and-inventory) to catalogue records by identifier. A further 23 entries from the later campaign bring the site register to **52 records**. Seventeen early entries share just three food contexts. A basket containing two khipus provides one context, and the association alone cannot identify a commodity on a given cord. Twelve appendix cord counts differ from the archived pendant counts. The [source ledger](sources.md) records disagreements over definitions, field numbers and room labels.

For the reconstruction we took all four series in the [2019 supplement](https://doi.org/10.1017/laq.2018.64). The position columns, cord hierarchies and catalogue group boundaries supply the evidence. No amount is needed for the mapping. The two catalogue versions share recording history.

## What the rows appear to do

Consider UR267A, pendant 22. The supplement prints the local positions **22, 1, 2, 1, 2** in data rows 24–28. Both catalogues show a pendant with two children. A compact way to reproduce these five labels is to list all three cords, then visit the two children separately.

| Data row | Printed position | Part being listed | Proposed cord |
|---:|---:|---|---|
| 24 | 22 | Pendant and its branches | p22 |
| 25 | 1 | Pendant and its branches | p22s1 |
| 26 | 2 | Pendant and its branches | p22s2 |
| 27 | 1 | First branch | p22s1 |
| 28 | 2 | Second branch | p22s2 |

Apply that principle at every level. Walk through the tree with each parent before its children, and siblings in their recorded order. At each visit print the whole subtree beginning there. A branch two levels below a pendant appears once with its pendant, once with its parent and once on its own. That is a testable description of the published ordering. The original export code and author intent remain unverified.

## Reconstruction by series

| Series | KH | Printed rows | Pendants | Branches at all deeper levels | Paths | Extra references | Clusters |
|---|---|---:|---:|---:|---:|---:|---:|
| UR267A | KH0503 | 94 | 82 | 6 | 88 | 6 | 29 |
| UR267B | KH0504 | 164 | 103 | 28 | 131 | 33 | 26 |
| UR275 | KH0514 | 138 | 112 | 13 | 125 | 13 | 26 |
| UR268 | KH0505 | 210 | 131 | 38 | 169 | 41 | 33 |
| **Total** | | **606** | **428** | **85** | **513** | **93** | **114** |

The 178 rows beyond the first appearances of the 428 pendant labels split into 85 branch paths and 93 further occurrences. Under the OKR hierarchy, there are 79 second-level cords, four third-level cords and two fourth-level cords. The check on total printed rows is 428 + 2 × 79 + 3 × 4 + 4 × 2 = 606. A matching total is insufficient. Printing each path once fails on every series. Repeating each path consecutively by depth preserves the totals but fails the order on all four.

## What is uniquely recoverable

During development two internal AI readers received the same masked position lists and instructions in separate sessions. Both proposed the same 606 paths and 114 projected cluster ends. They were not given values, sum annotations, role colours, source names or fixed amounts. They were given the two catalogue structures and their spans. This checks reproducibility on shared evidence. It does not independently confirm the archaeological record.

An additional inverse check used only the ordered position labels and the number of pendants in each series. Exactly one ascending subsequence contains all required pendant numbers in each case. Cutting there, we enumerated the ordered trees that could produce each segment under the proposed rule. Every one of 428 segments had exactly one compatible tree, and all matched OKR. The reader agreement and inversion depend on the chosen printing rule. We derived that rule on these examples. There is no out-of-sample accuracy claim.

## Where the two catalogues disagree

Both copies agree on 426 of 428 complete pendant trees, covering 562 printed rows. The two exceptions contain the same number of paths in both copies but assign some branches differently.

| Series | Pendant | Catalogue cluster | Data rows | Printed / OKR expansion | 2024 KFG expansion | First different row |
|---|---:|---:|---|---:|---:|---:|
| UR267B | 52 | 11 | 74–105 | 32 | 47 | 84 |
| UR268 | 88 | 18 | 140–151 | 12 | 14 | 148 |

In the first case OKR gives the pendant nine immediate branches. The archived spreadsheet gives it one, placing the remaining branches below it. In the second case OKR has two immediate branches while the spreadsheet places the second deeper in the first branch. The published ordinals favour the OKR arrangement under this rule. This is a compatibility finding about these specific digital versions. It does not establish a catalogue error or the correct physical attachment.

### A counterexample to overconfidence

After the readers finished, an independent code reviewer proposed an alternative order. List the entire tree once, then group each remaining repetition by cord in preorder. This reproduces **all 606 labels** with the same counts per path. It changes four assignments.

| Series | Data rows | Paths whose order switches |
|---|---|---|
| UR267B | 98–99 | p52s5s1s1 and p52s5s1 |
| UR268 | 147–148 | p88s1s1s1 and p88s1s1 |

All four ordinals are 1. If the first full pass is retained but the later repeats may be reordered freely among matching ordinals, 16 repeated rows have multiple possible targets. With the order assumption removed altogether, 24 rows have a label shared by several paths in the same pendant block. These counts measure sensitivity to the ordering rule on a fixed tree. They all lie in the two disputed branches. A documented export convention or independently labelled source positions would resolve more than another run on the same input.

## What can be used in an arithmetic check?

Both catalogues give the same 114 cluster spans. Their boundaries could represent physical grouping alone. The printed positions provide no separate accounting breaks. With the two disputed clusters set aside in full (UR267B rows 74–116 and UR268 rows 132–154), 112 clusters remain with 416 pendants, 478 paths and 540 printed rows. Retain the full denominator, distinguish repeated lines from distinct paths, and report exclusions. Nothing in the mapping identifies a tax or seed allowance.

## Reproduce the check

The [search scope](scope.md), [structural plan](plan.md) and [exploratory method](method.md) describe the local work on 30 December 2026. Their restrictions describe that stage. This publication is retrospective. No public preregistration or new independent observations are claimed. @storozhukkk commissioned the work with OpenAI Codex assistance.

From the repository root, use Python 3.11 or later and the [pinned inputs](../../../SOURCES.md). Download the [original Cambridge supplement](https://static.cambridge.org/content/id/urn:cambridge.org:id:article:S1045663518000640/resource/name/S1045663518000640sup001.docx) separately to `data/raw/S1045663518000640sup001.docx`. Its SHA-256 is `add4e9b8d99128897b494d10ff267f9c88fa041d9552b10298a63aa1d62bc33a`. The publisher's file, images and source databases are excluded from this contribution. The site crosswalk and manual transcription remain local. See [source credits and terms](../../../THIRD_PARTY_NOTICES.md).

```sh
python scripts/inputs.py --fetch S01 S02
python -m scripts.inkawasi.structure.reconstruct --export
python -m unittest discover -s tests -p "test_inkawasi_structure.py" -v
```

The [replay](../../../scripts/inkawasi/structure/reconstruct.py) checks the 52 shared digital identities, the archived masked input digest, both JSON results and [five table digests](tables.json). The optional export creates `dist/inkawasi-structure` once, including the row map, paths, alternative assignments, cluster ranges and pendant blocks. Omit `--export` to repeat the checks without writing files.

The 2015 excavation comparison and the two readers’ agreement are historical checks. To audit the field counts, match the 29 appendix entries by UR identifier to the S02 summary, compare its pendant column to the appendix cord column, and count contexts by shared find, keeping the chili basket, peanut pile and bean find separate. The replay does not rebuild that transcription or the readers’ reports.

Without the supplement, `python -m scripts.inkawasi.structure.reconstruct --catalogues-only` generates candidate labels from OKR and checks the result against the archived structural digest. This exercises internal consistency. Only the full replay reads the original printed labels. A different export specification, corrected field crosswalk or authoritative attachment record would justify revisiting the mapping.
