# How often do the four Inkawasi series balance?

**35 of 105 scorable catalogue groups meet both conditions.** The opening equals
the sum of the other distinct cords, and the second cord carries the expected
amount for its series. Three more groups balance with another second amount,
67 fail the addition and nine of the 114 groups remain unscored.

For example, the familiar [N33](../../../catalog/numbers.csv) example in UR267A
at pendants 11–13 balances. At 7–9 the second amount is also as expected, but
the opening exceeds the other amounts by six. Both count under the same rule.
No series clears the planned majority threshold across **all** its groups.

This is a retrospective reproduction of four series from the
[Urton and Chu (2019) supplement](https://doi.org/10.1017/laq.2018.64).
The distinction between a cord and a printed line matters. In
[20 marked spans](different_sums.csv) the two ways of adding components
give different totals. The published annotation agrees with counting every
line in 12, with counting each cord once in four, and with neither in four.
This breakdown is exploratory. The supplement does not tell us how its sums
column was made.

## Catalogue groups

Keep the 114 boundaries from a prior structural
reconstruction. Count each cord path once in order of first appearance,
including branches. A group needs three distinct paths or more. Accept
nonnegative integers and correctly grouped thousands. A printed zero counts
literally here. A blank, bracketed or otherwise uncertain amount blocks use
of that path, as do conflicting known readings. Never infer an amount from
an annotation. Balance requires exact equality. A strict match also requires
the expected second amount. The last column gives the largest absolute
discrepancy with its sign, opening minus the remaining sum.

| Series | Expected | All | Scored | Balanced | Expected second | Strict / scored | Strict / all | Largest difference |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| UR267A | 15 | 29 | 26 | 15 | 22 | 14/26 | 14/29 | +97 in group 2 |
| UR267B | 10 | 26 | 25 | 11 | 22 | 10/25 | 10/26 | −2,002 in group 1 |
| UR275 | 47 | 26 | 26 | 11 | 22 | 10/26 | 10/26 | +2,000 in group 9 |
| UR268 | 208 | 33 | 28 | 1 | 16 | 1/28 | 1/33 | −8,868 in group 32 |
| **Total** | | **114** | **105** | **38** | **82** | **35/105** | **35/114** | |

Six groups are too short. Two contain disputed branches, UR267B group 11
and UR268 group 18. Both groups and any windows touching them are set aside
in the main counts. UR268 data row 2 contains a bracketed reading. See
[every group and marked span](outcomes.csv) for the individual decisions.
Blank score fields indicate abstention.

### Repeated paths

The 606 rows correspond to 513 paths, comprising 428 main pendants
and 85 branches. In the primary
traversal, visit each cord in preorder and list its entire subtree at each
visit. All 85 repeated paths agree across the 93 extra occurrences. Of the
single entries, 427 are readable and one remains uncertain.

An alternative traversal lists each pendant tree once, then groups its
remaining repeats by cord in preorder. This also reproduces the position
labels. It swaps assignments on UR267B rows 98–99 and UR268 rows 147–148,
giving four conflicts inside the two disputed groups. Two conflicting paths
are leaves. In the other two the immediate child is itself conflicted,
preventing a subtotal check. With the alternative traversal and the disputed
groups included, taking first versus last readings changes their respective
differences from −723 to −722 and +686 to +950. Neither balances.

### Sensitivity and comparisons

| Rule | Scored | Balanced | Strict |
|---|---:|---:|---:|
| Primary | 105 | 38 | 35 |
| Main pendants only | 105 | 39 | 36 |
| All printed lines | 105 | 36 | 33 |
| First or last reading on the primary traversal | 105 | 38 | 35 |
| Set aside the 40 scorable groups containing zero | 65 | 37 | 35 |
| Include disputes on the primary traversal | 107 | 38 | 35 |
| Include disputes on the alternative traversal, conflicts unresolved | 105 | 38 | 35 |
| Include disputes on the alternative traversal, first or last reading | 107 | 38 | 35 |
| Non-overlapping triples of main pendants | 135 | 21 | 20 |

Among 66 scorable groups without branches, 33 pass both conditions. Among
39 with branches, UR275 groups 3 and 4 pass only with their branches.
Removing the branches in those two groups changes the sum while leaving
the second cord in place. UR267B group 24 and UR275 groups 21 and 25 pass
only without their branches. In those three groups, removing a branch
also changes which cord comes second. The other 34 fail both ways.

Start triples at pendant 1 in each series and never restart after exclusions.
Of 141 complete triples, five touch disputed groups and one contains the
uncertain amount. Five trailing pendants remain. On **45 jointly scorable
starts**, catalogue groups and triples yield 20 and 21 balances (18 shared)
and 19 and 20 strict matches (17 shared). The components may differ even
when starts agree. The comparison gives no clear advantage to catalogue
boundaries.

Rotate only the openings over all nonzero offsets within each series'
scorable groups. Each remaining sum and second-amount test stays in place.

| Series | Offsets | Actual strict | Shifted strict mean / max | Shifted balanced mean / max |
|---|---:|---:|---:|---:|
| UR267A | 25 | 14 | 0.12 / 1 | 0.16 / 1 |
| UR267B | 24 | 10 | 0.125 / 1 | 0.125 / 1 |
| UR275 | 25 | 10 | 0 / 0 | 0 / 0 |
| UR268 | 27 | 1 | 0 / 0 | 0 / 0 |

The observed pairing matters in these selected series. The
[101 shifts](rotations.csv) reuse observations and cannot give a probability
of historical intent. Neither 17 nor 30 occurs as a second amount among the
scorable groups, so neither provides a matched comparison.

## Checking the marked spans separately

Under the [layout convention](segments.md), start at each blue opening and
close at the first nonempty sum before the next opening or series end.
Use the single yellow fixed marker even if it comes later than second.
The annotation itself plays no part in the addition.

| Series | Proposed | Scored | Strict with marked position | Annotation equals recomputed sum |
|---|---:|---:|---:|---:|
| UR267A | 24 | 22 | 15 | 20/21 |
| UR267B | 24 | 21 | 12 | 18/20 |
| UR275 | 25 | 25 | 10 | 21/25 |
| UR268 | 27 | 23 | 1 | 6/23 |
| **Total** | **100** | **91** | **38** | **65/89** |

Of 100 openings, 99 close. Against the catalogue, 98 starts, 88 closed ends
and 84 complete spans match. One span splits a repeated path. Of nine
unscored proposals, three touch disputed groups, two are short, two contain
unexplained grey cells, one has an uncertain amount and one remains open.
Of 103 annotations, eight are question marks. The 52 unclaimed rows contain
four annotations, including three question marks.

All 38 balanced spans have the expected marked amount. Requiring it in
second place leaves 36. On 90 jointly scorable starts the marked and catalogue
rules yield 38 versus 35 strict matches. On 82 identical scorable spans each
balances 37 times, with 37 versus 35 strict matches. The two extra matches
here place the fixed amount third. The remaining gain comes from UR267B
rows 126–128, where the catalogue group also includes row 129.

Counting all lines yields 36/91 strict. Keeping and omitting grey amounts
give 38/93 and 39/93. Including disputed areas gives 38/94 under the
primary traversal and 38/92 under the alternative. These counts overlap the
catalogue observations and cannot be added to them.

### Exploratory comparison of two ways to add repeated rows

Two scored spans have question marks. Among 89 numeric annotations, 37
equal both the opening and the distinct-path sum, 28 only that sum, seven
only the opening and 17 neither. The sole strict match in UR268 (rows
174–176) balances even though its annotation differs from the opening.

Comparing the same 89 annotations to the two component sums after reading
the amounts, 61 match both methods, 12 only printed lines, four only
distinct paths and 12 neither. The [20 cases with different totals](different_sums.csv)
are the ones where the two methods can be distinguished.

| Series | Different totals | Lines only | Distinct paths only | Neither |
|---|---:|---:|---:|---:|
| UR267A | 0 | 0 | 0 | 0 |
| UR267B | 2 | 2 | 0 | 0 |
| UR275 | 7 | 1 | 4 | 2 |
| UR268 | 11 | 9 | 0 | 2 |
| **Total** | **20** | **12** | **4** | **4** |

For example, UR275 rows 15–20 agree only with the distinct-path total
and UR268 rows 7–16 only with printed lines. Of the four remaining cases,
UR275 rows 116–120 and 130–134 agree with main pendants alone. The other
two are UR268 rows 55–60 and 77–87. Do not select a rule per span after
seeing the answer. A different convention, an earlier version or
transcription could explain the discrepancies. To distinguish them, look
for a documented formula, working sheet or earlier transcription. No author
error follows from this comparison.

## Provenance and replay

The [local protocol](protocol.md) and [layout refinement](segments.md)
remain as written on 30 December 2026. The local records date the
[protocol and input checksums](protocol.lock.json) to 23:53:07 and the
[layout checksums](layout.lock.json) to 23:54:16, UTC+02:00. The layout
step used colours and the locations of filled annotations before numerical
extraction for this audit. The checksums have no independent timestamp
authority. Earlier work had already exposed examples, the proposed amounts,
the deposit counts and the choice of series. Treat these as development
data. There was no blind forecast or independent validation.

The local audit recorded separate internal recalculations of the catalogue
and marked totals from the same source. After extraction it added the
annotation breakdown, completed the paired metrics, checked first and last
readings on conflicting alternate paths and corrected the labels of six
already-short groups in the zero sensitivity. The boundaries and main
classifications stayed fixed.

The four frozen structural files contain project-derived positions and
relationships from the supplement, the [Open Khipu Repository](https://github.com/khipulab/open-khipu-repository/tree/4039ca51f4de661d80d0160596309c983a62a9c7)
and the [archived Khipu Field Guide comparison](https://github.com/khipufieldguide/data-science-khipu-article/tree/167b8df031dc9b8f1819c7a1148e35836d02016b).
These related descriptions cover the same material. The crosswalks stay
local. See the [source ledger](../../../SOURCES.md). The historical path
`../structure/` maps to the ignored `dist/inkawasi-structure/` at the
repository root.

### Reproduce from the publisher's document

Use Python 3.11 and the standard library. Save the
[publisher's DOCX](https://static.cambridge.org/content/id/urn:cambridge.org:id:article:S1045663518000640/resource/name/S1045663518000640sup001.docx)
unchanged as `data/raw/S1045663518000640sup001.docx`. Its SHA-256 is
`add4e9b8d99128897b494d10ff267f9c88fa041d9552b10298a63aa1d62bc33a`.
This optional file stays local and outside the standard corpus download.

**Before the two contributions merge**, use separate checkouts of
`research/inkawasi-structure` and `research/inkawasi-arithmetic`. Place
the same DOCX in each. Run the first pair of commands at the root of the
structure checkout. This verifies the structural reconstruction before
exporting its tables. Copy `rows.csv`, `cords.csv`, `clusters.csv` and
`blocks.csv` unchanged from its `dist/inkawasi-structure/` into the same
local directory in the arithmetic checkout. Run the second pair there.

**After both merge**, run both pairs in order from one checkout of
`main`. The structural export creates its directory once. For subsequent
checks of the same export, omit `--export`.

```sh
python scripts/inputs.py --fetch S01 S02
python -m scripts.inkawasi.structure.reconstruct --export
```

```sh
python -m scripts.inkawasi.arithmetic.balance
python -m unittest discover -s tests -p 'test_inkawasi_arithmetic*.py' -v
```

The [layout reader](../../../scripts/inkawasi/arithmetic/boundaries.py)
checks all four local tables against their original SHA-256 values and
restores the original CRLF endings when hashing the two JSON records.
The archived program digest identifies the earlier local reader. This
adaptation verifies both of its layout outputs in memory against their
original hashes before reading amounts. The [arithmetic replay](../../../scripts/inkawasi/arithmetic/balance.py)
rebuilds [aggregate results](results.json), [outcomes](outcomes.csv),
[rotations](rotations.csv) and [the exploratory comparisons](different_sums.csv)
and compares them byte for byte. It writes no extracts. Data rows start
at one in each series. Add five to find a Word table row. The separate
[offline tests](../../../tests/test_inkawasi_arithmetic.py) check the
archived plans, summaries and synthetic cases without the DOCX or local
export. If the export directory exists, the tests require all four tables
and check their digests and row counts. The arithmetic replay always
requires both the DOCX and the complete set of four tables.

If the source, layout or output checks fail, withhold these counts until
the discrepancy is explained. Even a successful replay cannot identify
the direction of calculation, a commodity, a tax or a seed reserve.
