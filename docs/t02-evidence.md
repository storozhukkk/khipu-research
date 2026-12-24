# T02 · What remains of 54 unmatched catalogue labels?

**Send three candidate recording series for independent review. No family is cleared for prediction.** Nineteen labels merit follow-up. The other 35 have a catalogue overlap, a possible family link or an identity problem. The biggest practical risk is counting a missing entry as a recorded absence when the original observer did not document all subsidiaries.

[Issue #48](https://github.com/storozhukkk/khipu-research/issues/48) · [Frozen scope](t02-scope.md) at [ec9a926](https://github.com/storozhukkk/khipu-research/commit/ec9a9261b12f05b68e790a42e88335f2fbe1be70) · [Source ledger](../SOURCES.md) · 2026-12-24 UTC, all sources accessed this date · @storozhukkk with OpenAI Codex

## What matched?

The [S02 summary](https://github.com/khipufieldguide/data-science-khipu-article/tree/167b8df031dc9b8f1819c7a1148e35836d02016b/data) contains 650 rows and 647 distinct labels. Comparing them literally with the 619 S01 objects leaves 54 rows and 54 distinct labels. Two calculations, from raw inputs and the rebuilt database, agreed in workbook order. The [OKR registry](https://github.com/khipulab/open-khipu-repository/blob/4039ca51f4de661d80d0160596309c983a62a9c7/data/okr-kh-numbers.csv) resolves these to 54 distinct catalogue entries via alternate names. The S02 column called `okr_name` holds investigator labels here. The 22 QU labels are Kylie Quave's series. The QU units in [Open Quipu](../experiments/E10.md#what-open-quipu-preserves) are a separate numbering system.

| S02 series | Rows | Literal nonempty museum number in S01 | Registry KH in S01 | Held back | For review |
| --- | ---: | ---: | ---: | ---: | ---: |
| AS | 9 | 0 | 0 | 0 | 9 |
| MM | 22 | 0 | 1 | 15 | 7 |
| QU | 22 | 15 | 18 | 19 | 3 |
| UR | 1 | 0 | 1 | 1 | 0 |
| Total | 54 | 15 | 20 | 35 | 19 |

**None of the 15 literal matches led to the same S01 row as the registry alias.** Fourteen match within Dallas. One crosses to a different museum in Peru. Removing non-alphanumeric characters and dropping the word “and” gives 16 same-museum matches in Dallas. These screens overlap. They cannot be added or used as a key to transfer readings.

### Exclusions in order

1. **One documented catalogue repeat leaves 53.** In Basel the registry pairs the MM alias with an Ascher alias already in S01. The older museum name differs but the city and numeric accession core agree. Two investigators may have examined one object separately. They cannot supply two independent objects.
2. **Twenty further overlap risks leave 33.** In Berlin the registry connects both investigator names to a familiar KH, also present as a separate S02 entry. The two S02 entries disagree on the accession and the KH entry agrees with S01. Keep the conflict open. In Dallas 18 registry keys already occur in S01, and the remaining entry shares a Dallas accession string with S01. The registry describes a numbering correction and an omitted entry. [Khosla's source history](https://www.khipufieldguide.com/databook/DatabaseBuild.html) documents reassembly from Quave's files. This supports withholding the Dallas group without deciding which individual S01 accessions to correct.
3. **Twelve possible relatives leave 21.** Ten Basel labels share one accession and name Gaffron. Two Detmold provenance fields also identify his estate. S01 already names the Gaffron collection in a different museum. Hold these together as a precaution against fragments and dispersed lots. Common ownership alone cannot establish a common archaeological origin.
4. **Two unresolved identities leave 19.** The third Detmold label explicitly distinguishes its provenance from Gaffron but has no usable accession. One Hamburg entry has a provisional number and a fragment warning in the publisher's format example. Require a stable inventory and reconciliation of associated pieces. The two other Hamburg entries carry dual investigator aliases in the registry. Count each once and keep them together.

The 20 registry hits fall in **two** of the existing [E23 blocks](../scripts/subsidiary_links.py) using `families` on all S01 objects. The 18 Dallas entries and Berlin belong to one large connected component. Basel belongs to another. This shows how far the grouping rule reaches. Historical kinship is unknown. The extra Dallas risk joins through collection and unknown provenance. Empty accessions and the literal placeholder `Unknown` supply no identifying digits.

## What the three series can establish

- **Aschers, 9.** Seven Heye entries and two at Pitt Rivers match the [separate supplement](https://github.com/open-quipu/quipus/blob/3c8745c0cf2ff827ee1140acff843e38a3c84fd2/large/csv/as1_as9_khipu_main.csv) on investigator number, museum and accession after stripping the initial “No.” and punctuation. Khosla credits the [Ascher databooks](https://courses.cit.cornell.edu/quipu/). Count those editions once. [E10](../experiments/E10-plan.md) checked supplemental ID collisions only. Their registered KH keys are absent from the S01 main file. The [E23 plan](../experiments/E23-plan.md#forecast-and-exposure) reports seeing a format example from this series, and E10 mentions another entry. Check what the future predictor saw. If exposure disqualifies the whole series, only two leads and ten labels remain. Check earlier collecting lots and whether the original descriptions recorded missing features consistently.
- **Medrano, 7.** The remaining accessions lead to five cities. Khosla credits Medrano's original spreadsheets. Keep this one series pending checks of the paired Hamburg descriptions, provenance uncertainty, possible shared fragments and the relation to earlier records by other observers. In particular a tentative Huacho attribution overlaps a known S01 place.
- **Quave, 3.** [Quave's project record](https://www.kyliequave.com/research-projects) credits field data from both Dallas and the Logan Museum at Beloit. Three distinct Beloit accessions have registry keys absent from the S01 main table. Separate holdings support a lead, while shared submission and observer remain a dependence risk. Require separate object and recording histories before retaining Beloit. Withholding all Quave material would leave two leads and 16 labels.

We grouped the leads by recording series as planned. The exact number of independent archives is unknown. A second copy of a field observation contributes no replication. The risk judgements about collectors and provisional numbers apply the frozen criteria after seeing metadata. They are not checks of physical identity.

## Can the fields support the same target?

All 54 S02 workbooks have a `Clusters` sheet and the same twelve `Cords` headers. We checked these against [KFG's specification, §§4–5](https://www.khipufieldguide.com/databook/KFGExcelSpecification.html) and the [S01 contract used by E23](../experiments/E23-plan.md). Current documentation can differ from the 2024 conversion.

| Field | S01 | S02 and unresolved checks |
| --- | --- | --- |
| Full color | One non-primary `FULL_COLOR` row joined on object and cord. E23 preserves component order. | `Color` supports operators, sections, ranges and other palettes. Check ordering, vocabulary and unknowns before any mapping. A single dominant shade discards information. |
| Direct parent | Level +2 `PENDANT_FROM` resolves to a level +1 cord on that object. | Resolve exactly one subsidiary suffix of a unique pendant name in the workbook. Further suffixes indicate deeper levels. Check top cords separately by attachment. A missing, ambiguous or invalid path is unassessed. |
| Layout | Positive cluster with consecutive ordinals, width measured before filtering. | Reconstruct from `Clusters` and pendant numbering. `Position` concerns subsidiary placement. The [local import](../scripts/build.py) retains only A–I of `Cords`, insufficient to certify groups. |
| Preservation | `termination_dc` distinguishes B (broken) and C (cut). E23 keeps damaged children. | `Termination` defines both codes. Other or blank endings cannot guarantee preservation. Verify coding by recorder. |

No header certifies that all direct links were surveyed. An empty child list can arise from incomplete recording or damage. Require documentation of complete inspection for any negative and track unassessed cases separately. This review establishes no per-record coverage, prevalence or sample size.

## Exposure and reopening

[Earlier work](../experiments/README.md) includes S01-wide searches. A registry-linked Dallas object occurs in both [E02](../reports/color_transfer.json) and [E11](../reports/reading_repair.json). The S02 checks in E04 and E06 selected existing KH entries. Importing all 650 workbooks is distinct from predicting on them. A case-insensitive whole-label search in raw S05 found mentions of 39 of the 54 labels (7 AS, 14 MM, 17 QU, 1 UR). [G458](https://github.com/VladimirMoor/khipu-links/blob/7a5e8393cf1f630aff8b1b5484c1f7bb425048f2/docs/project_log_ru.md#L2613) points to Quave originals. [G560](https://github.com/VladimirMoor/khipu-links/blob/7a5e8393cf1f630aff8b1b5484c1f7bb425048f2/docs/project_log_ru.md#L3007) raises Dallas grouping. A mention alone cannot establish identity or outcome exposure.

The reviewer saw public aggregate findings, identities and schema. **Incidental exposure** during documentation lookup included the publisher's Hamburg example with preservation and incomplete recording notes, and examples of missing non-target fields. That entry is held back. No candidate color–link comparisons, per-cord results or forecasts were requested or scored. Treat the review as development. No crosswalk, raw file or new analysis input is published.

A separate custodian should check permission to use the records, collection transfers, accessions, fragments, original examination dates, shared observers, earlier use and actual link coverage. Keep the most exposed relatives together. Only after these checks should a separate team define a useful gain over layout and preservation controls and assess power from independent families, allowing for exclusions and ties. If none survive, park the test until independently recorded families or corrected primary evidence arrive. Withdraw these counts on a failed recount or changed identity evidence. [E23](../experiments/E23.md) remains unchanged.

## Reproduce the aggregate screen

Run `python scripts/inputs.py` and `python scripts/build.py` from the project root. Save [the registry at the S01 revision](https://raw.githubusercontent.com/khipulab/open-khipu-repository/4039ca51f4de661d80d0160596309c983a62a9c7/data/okr-kh-numbers.csv) as `okr-kh-numbers.csv` in a separate local folder. Save the following as a local script and pass that folder as its only argument with Python 3.11+. It reproduces the decisions for these pinned sources only. The labels below are aggregate categories. A museum or a substring alone would be an unsafe general rule.

```python
import csv, hashlib, io, re, sqlite3, sys, zipfile
from collections import Counter
from pathlib import Path

folder = Path(sys.argv[1])
raw = Path("data/raw")
registry = (folder / "okr-kh-numbers.csv").read_bytes()
assert hashlib.sha256(registry).hexdigest() == "d0453883762b2511f72bf48672a7c018084d67d59fe12a4a11bc3ab6b9708e5e"
reg = list(csv.DictReader(io.StringIO(registry.decode("utf-8-sig"))))
db = sqlite3.connect("file:data/raw/khipu.db?mode=ro", uri=True)
objects = dict(db.execute("SELECT okr_num,museum_num FROM khipu_main"))
with zipfile.ZipFile(raw / "kfg-2024.zip") as z:
    entry, = [f for f in z.namelist() if f.endswith("/data/khipu_summary.csv")]
    rows = csv.DictReader(io.TextIOWrapper(z.open(entry), encoding="utf-8-sig"))
    keys = "legal_filename okr_name kfg_name original_name museum_name museum_num provenance".split()
    items = sorted(tuple(r[k] for k in keys) for r in rows if r["okr_name"] not in objects)
local = sqlite3.connect("file:data/derived/corpus.sqlite?mode=ro", uri=True)
assert [r[:2] for r in items] == local.execute("""
    SELECT s.book,s.kh FROM summary s
    WHERE NOT EXISTS (SELECT 1 FROM objects o WHERE o.kh=s.kh) ORDER BY s.book
""").fetchall()
assert len(items) == len({r[1] for r in items}) == 54

def tags(text):
    return {(p, int(n)) for p, n in re.findall(r"([A-Z]{2})[ -]?(\d+)", text.upper())}

prior = (raw / "khipu-links.md").read_text(encoding="utf8")
literal, linked, mentions, left, excluded = (Counter() for _ in range(5))
seen = set()
for book, label, current, original, museum, num, origin in items:
    group = book[:2]
    aliases = tags(current + " " + original)
    kh, = [t["OKR Number"] for t in reg if aliases & tags(t["Other Names"])]
    seen.add(kh)
    if num and num in objects.values():
        literal[group] += 1
        assert objects.get(kh) != num
    if kh in objects:
        linked[group] += 1
    if re.search(r"(?<!\w)" + re.escape(label) + r"(?!\w)", prior, re.I):
        mentions[group] += 1
    if kh in objects and "Basel" in museum:
        excluded["repeat"] += 1
    elif kh in objects or "Dallas" in museum:
        excluded["overlap"] += 1
    elif "gaffron" in origin.lower() and "not from" not in origin.lower():
        excluded["collector"] += 1
    elif num.lower() == "unknown" or "provisional" in num.lower():
        excluded["unresolved"] += 1
    else:
        left[group] += 1
assert len(seen) == 54
print(literal, linked, mentions, excluded, left, sep="\n")
```

For the edition check compare the [Large source manifest](https://github.com/open-quipu/quipus/blob/3c8745c0cf2ff827ee1140acff843e38a3c84fd2/large/csv/source_manifest.csv) with the two SHA-256 values for S01 and the registry. Join [its registry](https://github.com/open-quipu/quipus/blob/3c8745c0cf2ff827ee1140acff843e38a3c84fd2/large/csv/okr_registry.csv) on KH and compare other names, collection location and number. All 702 agree on these fields, including all 54 under review. A second count used this edition, splitting alternate names on commas and matching the first investigator code in the rebuilt summary after removing zero padding. It gave the same 20 S01 links and 9, 7 and 3 remaining records by series. The [source record table](https://github.com/open-quipu/quipus/blob/3c8745c0cf2ff827ee1140acff843e38a3c84fd2/large/csv/source_record.csv) includes 16 of the 20 S01 registry hits and the nine supplement entries. Its omissions do not establish novelty. To check the two-block count, group the 20 shared KH values by the second return value of `families(db)` from `scripts/subsidiary_links.py`. No extraction or prediction is needed.
