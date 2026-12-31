# Selection, comparison rules and source history

[Findings and replay commands](README.md) · [SHA-256 fingerprints](fingerprints.json)

## Status and sequence

This public adaptation reproduces a local source audit dated 31 December 2026.
The results were known before publication. Both pairs and all their editions
count as development material. No unseen observations enter the replay.

1. The site inventory, earlier comparisons, published sizes, short-side
   ceilings and initial literature search were familiar before the structural
   review. The local scope fixed the objects and layout checks before extracting
   the four structures. No numerical fit determined admission.
2. The arithmetic protocol followed the structural review. At that point the
   joins, counts, classifications, preservation, workbook headers and failed
   layouts were known. The local record dates the lock to
   `2026-12-31T00:45:39.220579+02:00`, before consulting the selected amount
   cells for this comparison. The timestamp has no external attestation.
   After the first read the database lookup was tightened to require a unique
   identifier match. The population and decision rules stayed fixed.
3. The public scripts use repository paths, pass the structural results in
   memory and make detailed output optional. The methods here restate the local
   rules. The original lock digest and seven entries are preserved by basename
   in `fingerprints.json`. The hashes for the original local scope, protocol and
   structural script describe earlier files. They cannot authenticate this
   rewritten text or date the analysis. The two arithmetic output hashes were
   added **after** analysis for replay.

## Objects and structure

Use [Urton and Chu (2015), Appendix I, p. 1][inventory], rows 6–7 and 11–12,
for the two explicit long/short ties. The other two ties, between longer
records already examined in the earlier work, were outside this screen.
No replacement pairs were sought. Use UR identifiers and the physical joins
to distinguish the objects. The appendix gives 9228-2013 for the corridor
pair. A [later rendering, chapter 9 appendix, pp. 175–176][book], gives
9238-2013. Resolving the discrepancy requires the field register.

The [structural script](../../../scripts/inkawasi/summaries/structure.py)
matches the exact UR and KH identifiers at `Incahuasi` in S01 and checks all
first-level cluster ranges, ordinal assignments and parent paths against the
root roster. It compares column A of the S02 Clusters and Cords sheets,
retaining differences in subsidiary paths. The archived workbooks provide
the path evidence. A catalogue summary count cannot establish that a workbook
lacks those paths.

Keep every short root once in recorded order. For one output per ordinary
long group, require equal group and output counts. For one output per recurring
position across rows, require at least two ordinary groups each spanning all
short positions. Check divisibility separately as a weaker prerequisite.
Even a compatible shape needs an independent key to order, units and membership.
Do not reverse, merge, skip or infer groups from amounts. No layout qualified.
The next comparison works without choosing a layout.

## Readings and fixed populations

| Pair | Long roots | Short roots | Short ceiling H |
| --- | --- | --- | ---: |
| Corridor | UR260 p1–p24 | UR259 p1–p13 | 4 |
| Hall | UR264 p1–p211 except p199 | UR265 p1–p14 | 7 |

“Ordinary” means an empty classification in S01, without an inferred
accounting role. Keep p199 as a marker in the roster. Resolve no amount
for it or for any subsidiary. Including children with parents could count
the same quantity twice. Keep broken, differently colored and unusually
large entries in the population.

The [reader](../../../scripts/inkawasi/summaries/extract.py) checks the roster,
group boundaries and marker. It identifies positions by cord path in A, since
subsidiaries interrupt worksheet row numbering. For ordinary roots it reads
F (termination), I (value) and J (alternative), retaining the row and whether
L is populated. It does not resolve the note text. See the [KFG specification,
§§5.1, 5.6 and 5.9–5.10](https://www.khipufieldguide.com/databook/KFGExcelSpecification.html).
OKR supplies termination and a yes/no indicator of a knot row on the same
cord. This indicator cannot verify a numerical reading.

Accept unsigned decimal digits, optionally with surrounding whitespace and
a decimal fraction consisting entirely of zeros. Reject signs, scientific
notation, formulas, brackets, uncertainty marks and nonzero fractions.
Missing I stays unknown even when J is present. Keep zero and blank distinct.

## Decisions fixed for each pair

- **Recorded.** Use each readable I, including written zeros and damaged
  positions. Flag any alternative without substituting it. With missing
  inputs, the known subtotal is a lower bound. If any output is missing,
  leave the full output total and maximum unknown. Otherwise list every
  input above the output maximum and check whether known inputs exceed
  the output sum. With both series complete, reject unequal sums in either
  direction. Report all violations together. Incomplete evidence without
  a contradiction is unresolved.
- **Conservative.** Apply the same tests with all positions unknown except
  positive I readings with absent or identical J, a knotted end (`K`) in
  both sources and at least one OKR knot row. A distinct or unreadable
  populated alternative blocks retention. If outputs remain unknown, the
  least they must carry together is the positive part of the difference
  between retained input and output subtotals.
- **Conditional.** Compare every clean short I with H, reporting breach,
  incomplete or within. A clean I or J above H suspends this test. Otherwise
  assume the ceiling extends to every short position in the fixed roster.
  Reject if any known input exceeds H or if their subtotal exceeds the number
  of outputs times H. Repeat for all readable inputs, conservative inputs and
  conservative inputs with empty note cells. In the hall alone, repeat each
  bound allowing one arbitrary connector. Removing the largest known input
  minimizes both the remaining subtotal and maximum. Resolve ties by the
  earliest ordinal for reproducibility.

The [calculation](../../../scripts/inkawasi/summaries/check.py) uses exact
integer comparisons with no tolerance, allocation search or significance test.
The two find contexts are the limits of the claim. Cords, recorded groups
and multiple catalogues of the same object supply no extra independent cases.

## Precedents and search limits

The local review used English and Spanish variants of Inkawasi, Incawasi,
Inkahuasi, Incahuasi and Cañete, the four UR and KH codes, and terms for
paired khipus, summaries and totals, including *atados*, *vinculados*,
*suma*, *resumen* and *totalizador*. It followed excavation publications,
the [KFG bibliography](https://www.khipufieldguide.com/guidebook/Bibliography.html)
and comparisons of accounting hierarchies. Relevant distinctions include these.

- [Urton and Chu (2015), pp. 518–524](https://doi.org/10.7183/1045-6635.26.4.512)
  and their [inventory][inventory] describe numerical parallels across other
  ties. A physical link alone cannot identify an arithmetic counterpart.
- [Urton (2017), pp. 166–169, table 9.3][book] discusses partial sums across
  UR266 and UR275 for selected large values. These records came from another
  hall. A selected match gives no rule for covering either pair here.
- [Urton and Brezine (2005)](https://doi.org/10.1126/science.1113426) and
  [their expanded comparison, figures 5–7](https://www.academia.edu/12559815/Information_Control_in_the_Palace_of_Puruchuco_An_Accounting_Hierarchy_in_a_Khipu_Archive_from_Coastal_Peru)
  motivate checking repeated positions at Puruchuco. Even a match can leave
  the direction of pooling or allocation open.
- [Clindaniel (2019), p. 54](https://www.academia.edu/98159668/Toward_a_Grammar_of_the_Inka_Khipu_Investigating_the_Production_of_Non_numerical_Signs)
  considers summaries in sector B. The focal contexts are in A and C.
  [Urton and Chu (2019)](https://doi.org/10.1017/laq.2018.64) discuss another
  operation involving deductions. Neither provides a whole-record map here.

No independent description of which roots to combine for these two pairs
emerged from this bounded search. Unpublished field sheets and unindexed
materials could change that assessment.

## Sources and verification

The [source ledger](../../../SOURCES.md) and
[notices](../../../THIRD_PARTY_NOTICES.md) credit the Open Khipu Repository
Team (S01) and Manuel Medrano and Ashok Khosla's 2024 archive (S02). The
two pinned files, the inventory and the workbook specification were checked
on 31 December 2026. No source collection is redistributed.

The replay checks the SHA-256 of both source containers before parsing.
It verifies the reconstructed `groups.csv` (ordered boundaries, preservation,
direct children) and `audit.json` (structures, path differences, layout tests)
against pre-arithmetic fingerprints before extracting amounts. Then it verifies
`positions.csv` (selected fields, flags, worksheet rows) and `results.json`
(denominators, missing and excess positions, first maxima, subtotals and
decisions) against the later output hashes.

A separate calculation read the same sheet XML with a DOM parser and joined
the selected cords to knot records in SQL. It agreed on coverage, totals,
maxima, excess counts and retained subtotals. Enumerating all single removals
confirmed the three hall bounds. This checks arithmetic on shared sources.
Independent replication would require new observations. The
[automated cases](../../../tests/test_inkawasi_summaries.py) exercise reading
and decision rules with invented examples and verify the reported figures
when both pinned files are available.

[inventory]: https://static.cambridge.org/content/id/urn%3Acambridge.org%3Aid%3Aarticle%3AS1045663500008786/resource/name/S1045663500008786sup001.pdf#page=1
[book]: https://www.academia.edu/42714530/Inka_History_in_Knots_Reading_Khipus_as_Primary_Sources_Gary_Urton_libro_
