# Guide to the analysis database

The build creates `data/derived/corpus.sqlite` locally. Git ignores both `raw` and `derived`. [Source ledger](../SOURCES.md) · [Checksums](manifest.json) · [Inventory from the build](../reports/inventory.json)

| Table | Contents and keys |
| --- | --- |
| `objects` | 619 Open Khipu Repository (OKR) records. The KH identifier is in `kh` and the investigator’s code is in `alias`. Of these records, 612 have cord rows. |
| `cords` | 54,403 rows, keyed by `cord_id`. Level 1 accounts for 38,854 rows. At other levels, `pos` can repeat across different parents. The table retains group, attachment, fiber and twist information along with cord notes. |
| `knots` | All 110,677 rows. The `value` field holds the numerical contribution recorded in `knot_value_type`. It is zero in 212 rows. The `unmatched_knots` view isolates 526 rows pointing to 124 missing cord IDs. [E03](../experiments/E03.md) found none of those IDs among unmatched colors. The cause remains open. |
| `colors` | Cord color records with `PCORD_FLAG=0`. Join on both `khipu_id` and `cord_id`. One cord may have several color rows. Aggregate colors and knots separately before joining them to avoid inflating sums. For 416 color rows, the two keys together have no match in `cords`. |
| `summary` | The 2024 Khipu Field Guide (KFG) summary, keyed by `book`. Its 650 records contain 647 distinct `kh` values. KH0227, KH0267 and KH0350 each appear twice. We explicitly exclude the extra workbook `UR044.xlsx` because the summary omits it. |
| `kfg` | 57,752 rows from the 650 S02 workbooks and 143 rows from the three S03 workbooks. The key combines `edition`, `book` and `sheet_row`. Cord names can repeat. We retain columns A–I of the `Cords` sheet. Consult the original workbook for alternative readings, notes and geometry. |
| `changes` | The `ChangeLog` sheets from the three S03 workbooks. The author and reason for a correction can leak the answer to a prediction task. |
| `literature`, `mentions` | KBCR lists 745 publications and 4,749 references to objects across 442 of those publications. Join on `ref`. The 1,204 distinct text labels include groups and aliases. The `fields` column stores the complete original CSV row as JSON. |
| `prior` | Local index of the external S05 research log. The parser extracts 801 passages with 800 distinct numbers. G774 occurs twice. The unique key is `line`. The parser recognizes bold headings with a numbered Cyrillic prefix and renders the prefix as `G`. It can miss other formats or include adjacent notes. |

To look up a log entry from the project root, run `python scripts/find.py G750 --in prior`. Add `--original` to include excerpts in the original Russian. The search accepts both the original prefix and the Latin letter G.

## Missing references in S01

The 416 unmatched non-primary color rows refer to 330 distinct IDs absent even from the raw `cord` table. Joining them to the unmatched knots by ID yields zero links. [E03](../experiments/E03.md) also found five matches to primary cords on the same object. Preserve the original flags until a source check resolves their meaning. The [aggregate report](../reports/missing_cords.json) includes cluster checks and omissions by archive.

## Three cases to distinguish when reading zeros

1. **No knot record.** When `n_knots=0`, the importer leaves `raw_sum` as `NULL`. Of 17,321 cords in this category, 5,171 are marked as broken.
2. **A knot with a recorded value of zero.** The `zero_knots` field counts these knots on each cord.
3. **A meaningful total of zero.** Depending on the research question, a sum of zero may be a valid observation. Keep missing values distinct from zeros during import so each study can state its own rule.

A cord can have visible knots and still carry the code `B` (broken) or `C` (cut). The code `R` marks a fraying end. One E01 check excludes comparisons involving B or C. Other damage may remain, so we describe the subset as “excluding B/C” and avoid calling the cords fully intact.

## Example queries

```sql
SELECT kh, pos, termination, n_knots, raw_sum, zero_knots
FROM cords WHERE kh='KH0304' AND level=1 AND pos IN (13,24,28,29,31)
ORDER BY pos;

SELECT book, date, who, what, old, new, explanation
FROM changes WHERE book='KH0304' AND what LIKE '%p13%';

SELECT DISTINCT l.ref, l.title, json_extract(l.fields, '$."Link - Public"') AS url
FROM literature l JOIN mentions m USING(ref)
WHERE m.code LIKE '%KH0304%' ORDER BY l.ref;
```

Identifiers, museum holdings and provenance vary in reliability. For example, OKR lists `archive_num=0` for KH0304 but `301` for both KH0303 and KH0305. Splitting the data by archive number alone would separate related records in this family. Use a manually checked table of aliases and families with a source for each assignment.
