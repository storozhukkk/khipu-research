# Could the shorter Inkawasi khipus contain every entry on their companions?

**Neither pair works as a complete summary in the same units in the 2024 workbooks.**
In the corridor pair, one input of 116 exceeds all 13 recorded outputs combined (31).
In the hall pair, two inputs of 180 each exceed all 14 outputs combined (30).
Regrouping the entries cannot resolve either contradiction. Damage leaves the
question open for the original objects.

This is a retrospective audit of four familiar records at Inkawasi, Cañete.
The [selection and reading rules](method.md) and [fingerprints](fingerprints.json)
document what the earlier local analysis fixed and what the public replay checks.

## Which comparison does a physical join support?

[Urton and Chu's field inventory, Appendix I, p. 1, rows 6–7 and 11–12][inventory]
describes two joins between khipus with very different numbers of pendants.
These joins and the size contrast determined the pairs. The arithmetic played
no part in choosing them. A *root* is a cord attached directly to the primary
cord. A *subsidiary* branches off another cord. Here *shorter* means fewer roots.

| Find context | Proposed inputs | Proposed outputs | Physical connection |
| --- | --- | --- | --- |
| Sector C, corridor, unit 19K | UR260 · KH0496 | UR259 · KH0495 | The primary of UR260 encircled that of UR259. |
| Sector A, hall U.A. 2, unit 21K | UR264 · KH0500 | UR265 · KH0501 | A shared pendant joined the objects. Its position is unknown. |

The proposed transfer uses **every ordinary root of the longer record exactly
once**. Each contributes its entire nonnegative integer to a single output.
The shorter record contains only these sums, with zero allowed. This allows
any order or grouping. It implies that no input can exceed the largest output
and that the two totals must agree. Passing both checks would still leave the
allocation unproven. Three inputs of 2, for example, cannot make two outputs of 3.

### What the structure permits

The [Open Khipu Repository (OKR)][okr] and the [archived Khipu Field Guide
(KFG) workbooks][kfg] agree on every root path and all 51 ordered group ranges,
including one marker group. They disagree on some branches. The sources share
cataloguing history, so agreement gives an internal check only.

| Record | Inventory cords | Roots | OKR children / grandchildren | KFG children / grandchildren | Broken root ends in OKR |
| --- | ---: | ---: | ---: | ---: | ---: |
| UR260 | 24 | 24 | 19 / 4 | 18 / 5 | 1 |
| UR259 | 13 | 13 | 2 / 0 | 2 / 0 | 1 |
| UR264 | 226 | 211 | 2 / 0 | 0 / 0 | 87 |
| UR265 | 14 | 14 | 10 / 1 | 0 / 0 | 1 |

**Corridor.** UR260 has two groups of 12. One output per group would require
two slots. Combining corresponding positions across the rows would require 12.
UR259 has 13 in a single group. None carries a marker classification. A lone
different color also occurs on UR260, so it provides no independent reason
to remove one of the 13. The two rows have four and 15 immediate subsidiaries
in OKR. At root 16 the path recorded as `p16s2` in OKR appears as `p16s1s2`
in the workbook, a difference in recorded parentage.

**Hall.** UR264 has 42 ordinary groups of 1–11 roots. Neither one output per
group nor repeated rows of width 14 fit UR265, whose group sizes are 2, 1, 1,
9 and 1. The only marker is UR264 root 199. The attractive ratios of 42 groups
or 210 ordinary roots to 14 outputs emerged **after** inspection. The marker
falls after 38 groups and 198 roots. If it separates sections, neither successive
triples of groups nor blocks of 15 roots respect it. The marker's role and the
identity of the shared pendant remain separate questions.

UR264's primary begins with a break. Even counting both subsidiaries in OKR
leaves the inventory's 226 unexplained. The editions may count cords differently,
so subtraction cannot establish losses. UR265 has ten direct subsidiaries on
its first three roots in OKR, seven on the third alone. The shorter object may
carry detail of its own. Completeness is unspecified in OKR for all four objects.

## Three readings of the evidence

### 1. Take column I as recorded

Of 262 roots, one marker stays in the structural record with its amount unread.
All 261 ordinary roots have a whole-number value, including 65 written zeros.
All alternative readings are blank. The two sources agree on the termination
codes of these 261 roots. Subsidiary amounts play no part.

| Check | Corridor · UR260 → UR259 | Hall · UR264 → UR265 |
| --- | ---: | ---: |
| Ordinary inputs / outputs | 24 / 13 | 210 / 14 |
| Input sum / output sum | 694 / 31 | 4,677 / 30 |
| Difference | 663 | 4,647 |
| Largest input / output | 116 / 4 | 180 / 7 |
| Inputs above every output | 12 of 24 | 118 of 210 |

The examples in the opening paragraph are UR260 root 22 (Cords row 42)
and UR264 roots 55 and 60 (rows 56 and 61). All three pass the conservative
filter below. The first output maxima occur at UR259 root 4 and UR265 root 1.
Both equal the [published ceilings][inventory].

### 2. Leave uncertain positions unknown

For a conservative comparison, retain positive readings with a knotted end
in both sources, at least one OKR knot row and no conflicting alternative.
Leave all other positions unknown, including zeros. A retained reading can
still be wrong. Both short records have a broken root end, and the other
unknown outputs include ravelled ends and written zeros.

| Check | Corridor | Hall |
| --- | ---: | ---: |
| Retained inputs and subtotal | 17 of 24 · 424 | 68 of 210 · 2,142 |
| Retained outputs and subtotal | 7 of 13 · 18 | 11 of 14 · 27 |
| Unknown outputs | 6 | 3 |
| Minimum they would have to carry together | 406 | 2,115 |

Even if every uncertain corridor input contributed zero, the six unknown
outputs would have to contain at least 424 − 18 = 406. That is a requirement
of the hypothesis. It gives no estimate of lost material. **Without an upper
bound on the unknown outputs, both comparisons remain unresolved.**

### 3. Suppose the field ceilings apply to every original output in this roster

This extra assumption caps the short totals at 13 × 4 = **52** and 14 × 7 = **98**.
The unknown outputs alone could carry at most 24 and 21 respectively, far below
the requirements above. The inventory cannot establish a ceiling for lost material.

| Inputs retained | Corridor · count / subtotal / above 4 | Hall · count / subtotal / above 7 |
| --- | ---: | ---: |
| Recorded | 24 / 694 / 12 | 210 / 4,677 / 118 |
| Conservative | 17 / 424 / 9 | 68 / 2,142 / 54 |
| Conservative with empty note cells | 17 / 424 / 9 | 67 / 2,140 / 54 |
| Recorded, allow one connector | — | 209 / 4,497 / 117 |
| Conservative, allow one connector | — | 67 / 1,962 / 53 |
| Empty note cells, conservative, allow one connector | — | 66 / 1,960 / 53 |

Only the hall join involved a shared pendant. Allowing any one input to be
purely a connector helps the hypothesis most if we remove a largest value.
A second 180 remains. This bound cannot identify the actual connector.

## Decision and limits

Stop looking for partitions of these recorded roots under the stated rule.
Two joined pairs cannot establish a site-wide practice or the direction of
accounting. Selection, scaling, deductions, allocation, parallel records and
different roles for parents and subsidiaries each need separate evidence.
The [source review](method.md#precedents-and-search-limits) explains why the
published analogies supply no position key for these four objects.

Reopen the comparison if a corrected transcription or membership record changes
the inputs or outputs. A numbered field diagram for 12703-2014 could reconcile
the hall count and distinguish the marker from the join. An independent key
to the roles of the 13 corridor positions could motivate a different test.
Withdraw any numerical conclusion whose source identification or readings
fail verification, then repeat both inequalities on the corrected evidence.

## Reproduce

From the repository root with Python 3.11, use the two existing
[manifest](../../../data/manifest.json) inputs. The first command fetches
missing files and checks their hashes. The replay uses only the standard library.

```sh
python scripts/inputs.py --fetch S01 S02
python -m scripts.inkawasi.summaries.check
python -m unittest discover -s tests -p test_inkawasi_summaries.py -v
```

The replay verifies both sources and four derived files in memory. Add
`--details` to the second command to save the files under the ignored
`data/derived/inkawasi-summaries/` directory. It must be absent before export.
The tests also run offline, skipping only the full replay if either input is
absent. See [methods and source history](method.md) for file contents and limits.

[inventory]: https://static.cambridge.org/content/id/urn%3Acambridge.org%3Aid%3Aarticle%3AS1045663500008786/resource/name/S1045663500008786sup001.pdf#page=1
[okr]: https://github.com/khipulab/open-khipu-repository/tree/4039ca51f4de661d80d0160596309c983a62a9c7
[kfg]: https://github.com/khipufieldguide/data-science-khipu-article/tree/167b8df031dc9b8f1819c7a1148e35836d02016b
