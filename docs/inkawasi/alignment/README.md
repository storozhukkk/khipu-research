# Can physical structure identify further matching groups at Inkawasi?

**Stop before comparing amounts.** In one pair of khipus, 4,368 different arrangements fit the recorded structure equally well. In the other, two links recur in every best arrangement in catalogue order. Both depend on how a match is defined. Across the planned checks, neither pair yields even one stable link, whichever direction we grant in advance.

This retrospective feasibility audit asks whether two published comparisons can support a later question about recurring discrepancies in accounts. [Urton and Chu (2015), pp. 521–523, tables 1–3](https://doi.org/10.7183/1045-6635.26.4.512) already discussed a possible correction. To look for recurrence, we would first need defensible links between additional entries without using the amounts to choose the links.

The comparisons run **across finds**. UR267A and UR267B were found together in a basket. UR255 and UR256 were tied together in a corridor. We keep the two comparisons separate, including the weaker published association between UR267B and UR256. We set aside UR266 and UR275 because a comparison of selected large values does not establish the boundaries of complete entries.

## What the records can identify

A group is a first-level catalogue cluster of pendants, called roots here. Each root may have subsidiary cords, which can themselves carry branches. The main rule matches a group only to another with exactly the same ordered sequence of branching shapes. A solution can skip groups on either side. It must keep the remaining groups in order and use each at most once.

We count every distinct set of links attaining the largest possible number of matches. A link is **forced** under a rule if it occurs in every such solution. Even a single possible partner can be ambiguous if the group can be skipped. The counts describe alternatives under a model and carry no probability interpretation.

The main comparison removes whole groups touched by the printed examples on **both** sides before matching. The left khipu stays fixed. Reversing the right khipu reverses both the groups and the roots inside each group, preserving the local order of branches from each parent outwards. Equal ranks pair the first retained groups together, then the second, and so on to the end of the shorter list.

| Pair | Right order | Retained left / right | Links per best solution | Best solutions | Forced links | Compatible at equal ranks |
|---|---|---:|---:|---:|---:|---:|
| 1 · UR267A ↔ UR255 | Catalogue | 20 / 17 | 11 | 4,368 | 0 | 8/17 |
| 1 · UR267A ↔ UR255 | Reversed | 20 / 17 | 11 | 4,368 | 0 | 7/17 |
| 2 · UR267B ↔ UR256 | Catalogue | 20 / 5 | 4 | 36 | 2 | 0/5 |
| 2 · UR267B ↔ UR256 | Reversed | 20 / 5 | 3 | 3 | 1 | 2/5 |

**Why 4,368?** Only one shape occurs on both sides of pair 1 after exclusions. Sixteen groups on the left and eleven on the right have three unbranched roots each. Any eleven of those sixteen left groups will do. Once selected, their order determines the links. Choosing 11 out of 16 gives exactly 4,368 solutions. Having 26 ordinary groups on each object before exclusions cannot establish which groups correspond.

**Why do the two links in pair 2 fail?** The following links occur in all 36 best solutions in catalogue order. Numbers refer to Open Khipu Repository (OKR) clusters and inclusive root positions.

| UR267B | UR256 | What limits the match |
|---|---|---|
| Group 3, p12–15 | Group 12, p79–82 | Both groups have four unbranched roots. Four retained groups on the left have this shape. The left colour sequence repeats the first label and then uses two other labels. All four labels on the right are identical. |
| Group 4, p16–20 | Group 13, p83–87 | The five unbranched roots form a shape found only once on each side, even ignoring group order. On two left roots, the catalogues disagree on the order of the components in the colour code. The colour comparison abstains. |

Both links also occur in every best catalogue-order solution with the full records and with OKR trees alone. Comparing only root counts on the same eligible groups gives 324 best solutions. The two links occur in just 108 and 72 of them respectively. With the printed examples excluded, all three best reversed solutions link UR267B group 15 to UR256 group 12. When the full records are restored, none of the 1,716 best reversed solutions uses UR267B group 15. Broken tips in both left groups and in the right four-root group limit what the observed trees can tell us about the original objects.

## Coverage and disagreements

For the main comparison in catalogue order, apply exclusions once from left to right. The last three columns partition retained groups. An unmatched group appears in no best solution. Ambiguous groups include those with optional assignments.

| Side | All | Landmarks | Printed window | Different spans | Different trees | Retained | Forced | Ambiguous | Unmatched |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| L1 · UR267A | 29 | 3 | 6 | 0 | 0 | 20 | 0 | 16 | 4 |
| R1 · UR255 | 29 | 3 | 6 | 2 | 1 | 17 | 0 | 11 | 6 |
| L2 · UR267B | 26 | 0 | 5 | 0 | 1 | 20 | 2 | 9 | 9 |
| R2 · UR256 | 24 | 0 | 5 | 0 | 14 | 5 | 2 | 2 | 1 |

With reversal, the three assignment counts stay the same for pair 1. UR267B has 1 forced, 3 ambiguous and 16 unmatched groups. UR256 has 1 forced, 2 ambiguous and 2 unmatched groups.

We used only the pinned [OKR snapshot](https://github.com/khipulab/open-khipu-repository/tree/4039ca51f4de661d80d0160596309c983a62a9c7) and [Khipu Field Guide (KFG) 2024 archive](https://github.com/khipufieldguide/data-science-khipu-article/tree/167b8df031dc9b8f1819c7a1148e35836d02016b) for these four objects. Their shared recording history limits what agreement can establish. Coordinates link descriptions of the **same object** by physical cluster start. Across objects we never use a coordinate to select a partner.

| Object | OKR ID | OKR / KFG roots | OKR / KFG subsidiary paths | OKR / KFG clusters | Root attachment | Printed mask |
|---|---|---:|---:|---:|---|---|
| UR267A | KH0503 | 82 / 82 | 6 / 6 | 29 / 29 | Verso | 44–58 |
| UR255 | KH0491 | 86 / 89 | 4 / 0 | 29 / 28 | Recto | 50–65 |
| UR267B | KH0504 | 103 / 103 | 28 / 28 | 26 / 26 | Recto | 86–100 |
| UR256 | KH0492 | 118 / 118 | 58 / 0 | 24 / 24 | Verso | 104–118 |

- Each record has a constant root attachment face and twist. Neither feature locates a group. Primary-cord endpoint descriptions supply no documented common starting point. A special-class cluster serves as a landmark and stays outside the pool of ordinary entries.
- UR255 has a class K landmark at position 66 that owns no root. Matching by group index would shift later groups. The last two physical starts agree, yet OKR gives ranges 81–83 and 84–86 where KFG gives 81–85 and 86–89. Ordinary groups 22 and 25 also have different branch records. The printed window already removes group 22.
- UR267B group 11 differs in nested paths. The UR256 workbook lists only roots, while OKR records branches in 14 groups. Agreement elsewhere cannot independently establish that branches were absent. A missing row is never imputed as a bare root.
- The printed ordinals are a provisional crosswalk. The article's UR255 wrapper at 62 and the catalogue's special top loop at 63 cannot be confidently identified with each other. No shift is fitted. The UR256 mask includes the incomplete positions. The wider exclusion extends only UR255 to 47–73 because earlier discussion also covered 47–50 and 67–73. Masked gaps impose no constraint on where the other side must resume.

## Which assumptions change the answer?

Each cell gives **links per best solution / number of best solutions / forced links** in catalogue order. The [full table](alignments.csv) covers two pairs, three masks, eight rules and both directions. These 96 settings reuse the same observations. No sampling test, significance claim or choice of the most favourable rule follows from them.

| Rule | Pair 1 | Pair 2 |
|---|---:|---:|
| Full records, tree | 15 / 170,544 / 0 | 9 / 1,716 / 2 |
| Outside printed windows, tree | 11 / 4,368 / 0 | 4 / 36 / 2 |
| Wider exclusion, tree | 10 / 8,008 / 0 | 4 / 36 / 2 |
| Outside, root count only on tree-eligible groups | 12 / 495 / 0 | 4 / 324 / 0 |
| Outside, tree and within-group colour pattern | 4 / 330 / 0 | 2 / 10 / 0 |
| Outside, tree and literal colour codes | 0 / 1 / 0 | 0 / 1 / 0 |
| Outside, positive adjacent intervals | 5 / 4,368 / 0 | 4 / 36 / 2 |
| Outside, alternative spacing convention | 11 / 1 / 11 | 4 / 36 / 2 |
| Outside, OKR trees alone | 13 / 560 / 0 | 4 / 36 / 2 |
| Outside, root counts with span agreement alone | 12 / 504 / 0 | 12 / 220 / 2 |

- The main rule (`tree`) requires identical root spans and complete sets of ordinal paths across descriptions of each group. A disagreement at any depth excludes the entire group. Groups stay intact, with no split, merge, substitution or fitted offset. Each root's ordered tree can be written as parentheses enclosing its children's trees. An unbranched root is `()`. The `count` rule compares only root counts, retaining the same eligibility test.
- `pattern` uses the tree and the pattern of repeated root colour labels within a group. For example, AAB and BBC both give 001. `literal` instead requires identical labels across objects and is descriptive because the pigments may differ. Both rules require a complete and identical root colour reading across the two catalogues of each object. If nothing matches, the empty set counts as one solution.
- `edges` requires positive intervals on both sides of a cluster where neighbours exist. Each interval is the next start minus the preceding end, using the original neighbours even if excluded. The OKR spacing field equals end minus start for these records. Treating it as a following gap instead (`spacing`) produces **eleven forced links** for pair 1 in each direction under the narrow mask. Under the full and wider masks it gives none. This sensitivity to a disputed convention prevents using it to choose an alignment.
- Two further diagnostics relax source agreement. `okr` uses just the OKR tree. `spans` requires the two descriptions to agree on root ranges but compares only root counts even when branches differ. On disputed spans a path belongs to its own description. Its ordinal alone need not denote the same physical cord.

The [KFG recording guide, §§3.2–3.4](https://www.khipufieldguide.com/databook/ReadingKhipu.html), [workbook specification](https://www.khipufieldguide.com/databook/KFGExcelSpecification.html) and [historical database reader](https://projects.csail.mit.edu/khipu/apidocs/KhipuDB-pysrc.html#Cord.position) provide context for positions, within-group spacing, root indexing and interpolation. They do not establish that these group boundaries were recorded independently of numerical interpretations or guarantee common measurement conventions.

## What was decided when

The local assessment was dated 31 December 2026. Pair identities, selected published sections and examples from one side of each comparison were already known. Preliminary checks covered schema, counts, attribute coverage and direction codes, including the constant faces and unequal group counts. The pairs themselves had been identified partly through numerical similarity. All four objects are [development material](../../data-use.md), including the portions outside the masks. There are no independent validation cases here.

The [fingerprints](fingerprints.json) preserve the original local plan, question and lock digests, the recorded creation time, the subsequent extraction note's digest and the file checksums. The plan was recorded locally before extraction of the sequences. There was no external timestamp. This section summarizes the local record. The published replay is retrospective.

1. **Local plan.** Keep each pair separate. Use full, printed and wider masks, compare both directions, and evaluate tree, count, colour pattern, literal colour and separation. Report rank compatibility, mutual uniqueness without group order and omissions. For a later comparison require at least two stable additional links within one pair, credible support for direction, group boundaries and accounting correspondence, and a meaningful alternative arrangement. A single link cannot establish recurrence.
2. **After structural preflight, before matching.** Use common physical starts within each object, preserve the zero-root landmark, record disagreements and apply the interval definition above. Add spacing, OKR-only and span-only diagnostics. Flag the wrapper ambiguity without realigning. The primary stability check intersects tree, count, colour pattern and positive intervals across all masks.
3. **Correction after review.** Two distinct links preserving order cannot both persist through reversal. If the left groups are increasing, the corresponding right groups would have to be both increasing and decreasing. Applying a two-link threshold to the intersection of directions would make success impossible. The [stability results](stability.json) therefore also show each direction separately. Even granting either direction in advance, the intersection across masks and the four primary rules is empty for each pair. Allowing one fewer match also always permits dropping any given link. Its zero count follows mathematically.

**What could change this decision?** Seek oriented drawings or field photographs of both partners showing group starts, separators and subsidiary attachments, especially the UR255 wrapper and final clusters and the UR256 branches. A nonnumeric key linking sections and documentation of how groups were assigned could establish a basis for a new review. Revisit these results if a source correction changes the crosswalk or paths. Repeating reader trials on the same descriptions cannot supply missing physical evidence. No reader trial or arithmetic test was conducted. The historical relationship, sequence of copying and possible corrections remain open.

## Replay and checks

Use Python 3.11 and the standard library from the repository root. The first command obtains missing pinned inputs and verifies their SHA-256 digests against the [manifest](../../../data/manifest.json). With both files already present, all checks run offline.

```sh
python scripts/inputs.py --fetch S01 S02
python -B -m scripts.inkawasi.alignment.replay
python -B -m unittest discover -s tests -p "test_inkawasi_alignment*.py" -v
```

The [extractor](../../../scripts/inkawasi/alignment/extract.py) uses read-only SQL projections and the four named workbooks. It resolves cluster labels and cord names, attachment and colour fields from the workbook XML. Container hashing and XML parsing operate on files that include other fields. No knot values or inferred arithmetic roles enter the extracted tables or the [matcher](../../../scripts/inkawasi/alignment/align.py).

The [replay](../../../scripts/inkawasi/alignment/replay.py) checks all seven derived tables against the original digests and compares both published summaries byte for byte. Append `--show groups.csv` to the replay command for the group crosswalk, geometry, damage and masks. Other local views are `records.json` for coverage and endpoints, `paths.csv` for worksheet rows and differences, `structure.json` for the matcher's input and `partners.csv` for each group's state, omissions and possible partners. Each partner is written as its cluster number followed by `@` and the number of best solutions containing the link.

The matcher counts chains ending at each compatible link. Each nonempty matching has one final link, so skipping in different orders never inflates the count. For a link on a longest chain, multiplying its best prefix and suffix counts gives the number of solutions containing it. The [tests](../../../tests/test_inkawasi_alignment.py) compare every link count with direct enumeration for 961 short synthetic sequence pairs and include a positive example with known direction. A second calculation rebuilds keys from path sets and partitions solutions by the last left group's assignment or omission. It checks retained counts, maximum sizes, solution counts and forced links for all 96 settings. Both calculations use the same structural extraction. The three source-dependent tests skip only when inputs are absent.
