# T01 · What survives of the 2012 recordings?

**One object clears the documentary threshold for a separate review.** Two investigators describe their own work on the same museum object in different periods. A second lead has institutional corroboration but the later field record was unavailable for inspection. This review establishes neither a correct reading nor a family eligible for scoring.

[Issue #47](https://github.com/storozhukkk/khipu-research/issues/47) · [Frozen search](t01-legacy-search.md) · [First source review](t01-evidence.md) · [Blind protocol](../theories/current/README.md)

## Where the 17 records went

The 2012 Khipu Database has 548 distinct keys and [S01](../SOURCES.md) has 619. They share 531 keys, leaving 17 only in 2012 and 88 only in S01. We stopped at the 17. A key identifies a database row. Even a match on a museum number may be ambiguous.

| Disjoint result for the legacy keys | Keys | Evidence |
| --- | ---: | --- |
| A name in S01 combines the old label with at least one additional alias | 13 | Possible separate recordings. Each has cord rows in both editions. |
| The same compound name, with different zero padding | 1 | Two already populated records coexist in 2012. The labels alone cannot distinguish another observation from another transcription. |
| Same single label and compatible accession under a different key | 1 | Consistent with rekeying. No separate observer established. |
| Empty provenance duplicate | 1 | Neither a primary cord nor a cord row. The archive README describes the ambiguity. Another accession match conflicts with the name. |
| No corresponding row located in S01 | 1 | The label occurs in the separate numbering register. A number assignment alone supplies no comparison. |
| **Total** | **17** | **16 with cord rows, 2,569 rows in all.** |

The first two rows reproduce [A26's corrected count](https://github.com/Fibinachi/khipu/blob/16176691c05fc68bf6e93816c1d02152a1786803/structural-spec/07_kdb_corpus_findings.md#L56-L75) of **14 records and 2,323 cord rows**. In 13 of the 14, the key now carrying the compound label already had cord rows in 2012. This supports the existence of parallel entries. It does not establish which observations or individual readings an editor retained. One of the 14 already carried both aliases. Treating every missing key under a compound label as an independent assessment would overstate the evidence.

Only 3 of the 14 have matching accession strings after removing punctuation and spacing and folding case. The [OKR numbering register](https://github.com/khipulab/open-khipu-repository/blob/4039ca51f4de661d80d0160596309c983a62a9c7/data/okr-kh-numbers.csv) preserves earlier numbers and changes of collection. It also associates one old number with two different modern accessions. We kept those objects separate and their identities uncertain. No positive duplicate pointer in either direction or primary-cord attachment tied the screened keys or their counterparts to another key in the checked fields. Empty flags cannot rule out physical joins.

## Evidence for the 14

| Strongest evidence reached | Records | What remains |
| --- | ---: | --- |
| Both firsthand accounts located | 1 | Verify the lineage of the two database entries and align positions under separate custody. |
| Museum credit and a published reference to dated field notes | 1 | Obtain the manuscript and check the inspection and transfer history. |
| One traceable catalogue tradition, unresolved counterpart | 9 | Check original field documentation and accession chains. A second author code can describe reused material. |
| Two labels within the same investigator series | 2 | Establish whether there were separate visits or only relabelling. |
| Compound label already present | 1 | Determine whether the two entries derive from the same notes. |

These are evidence grades for the keys, with **one** reaching the [predeclared gate](t01-legacy-search.md). The two accounts date the earlier collection work to 1910–11 and the later visits to 1995 and 1997. The later author identifies the earlier transcription and distinguishes his own. The dates bound campaigns, not the day of handling a particular cord. Prior knowledge of the earlier work remains possible. The other well-supported lead has an earlier catalogue with a documented fieldwork interval and a later archival citation dated 2001. We did not promote it on the strength of a citation.

**Pooled source trail, checked 2026-12-24 UTC.** These are entry points for an evidence custodian. We omit the crosswalk, individual readings and any classification of changes.

- Marcia and Robert Ascher's [Databooks](https://courses.cit.cornell.edu/quipu/contents.htm) and [second introduction, Table 1 and recording conventions](https://courses.cit.cornell.edu/quipu/data/intro-2.pdf) distinguish their personal examinations from references to others. S04 points to these volumes for 11 of the 14.
- L. Leland Locke, [1912 article](https://www.jstor.org/stable/659935) and [1928 AMNH supplement](https://hdl.handle.net/2246/73), contents, p. 43 and pp. 47–52. The illustrated specimen and the main example in the earlier paper must be distinguished. The museum's [scan](https://digitallibrary.amnh.org/server/api/core/bitstreams/3cd0fdfa-a879-47fb-9a20-bc531c227655/content) supplied the contents and collection dates when the catalogue viewer was insufficient.
- Gary Urton, [*Narrative Threads*, chapter 8](https://www.academia.edu/55510504/Narrative_Threads_Accounting_and_Recounting_in_Andean_Khipu_Quilter_and_Urton_eds_UTPRESS), pp. 186–194, especially notes 8, 10 and 11. Compare the first-person account with the museum visit dates. [*Quipus de Pachacamac*](https://www.academia.edu/12638794/Quipus_de_Pachacamac), p. 44, and the S04 references to *Inka History in Knots*, pp. 261–264, help trace labels. Collection lists alone cannot date separate visits.
- [Museo Chileno de Arte Precolombino exhibition](https://precolombino.cl/mods/expo_temporales/detalle/43/html/007c.htm) and Karen Thompson's [2024 online article](https://doi.org/10.1080/00776297.2024.2411789), p. 91, identify observation credits and the location of handwritten material. The archive itself was not inspected.
- For Hugo Pereyra Sánchez's 2011 MNAAHP catalogue, S04 provides page and accession locators. The [2020 account of Proyecto Quipu](https://www.ccincagarcilaso.gob.pe/wp-content/uploads/2023/01/ey-libro-quipus-y-quipucamayoc-codificacion-administracion-antiguo-peru-v2.pdf#page=18) documents the project. We could not check the original field credits for the relevant entries. The [A26 file inventory](https://github.com/Fibinachi/khipu/blob/16176691c05fc68bf6e93816c1d02152a1786803/structural-spec/MANIFEST.csv) dates captures. It cannot supply missing observation dates.

## Reproduce the selection

Run `python scripts/inputs.py --fetch` for the [pinned inputs](../data/manifest.json). Keep the [A26 ZIP](https://github.com/Fibinachi/khipu/blob/16176691c05fc68bf6e93816c1d02152a1786803/structural-spec/KhipuDB_SQL.zip) outside the checkout. The archive README dates the upload to 22 January 2012. Its 3,763,224 bytes and SHA-256 below match the manifest's 2015-09-10 capture. Save the following Python outside the checkout. It runs from the project root with the archive path as its first argument. It parses only text and emits pooled counts.

```python
import csv, hashlib, pathlib, re, sqlite3, sys, zipfile

path = pathlib.Path(sys.argv[1])
assert hashlib.sha256(path.read_bytes()).hexdigest() == (
    "08c62b81441f4e1f11d690f82abb9a8422ac5af98c5000f56a5cd63d8f7ef073"
)
archive = zipfile.ZipFile(path)

def inserts(table):
    data = archive.read(f"KhipuDB_22_01_12/collca_{table}.sql").decode("utf8")
    return [s for s in data.splitlines() if s.startswith("INSERT INTO ")]

lines = inserts("KHIPU_MAIN")
assert len(lines) == 1
body = lines[0].split(" VALUES ", 1)[1][1:-2]
rows = list(csv.reader(body.split("),("), quotechar="'", escapechar="\\"))
assert all(len(r) == 22 for r in rows)
old = {int(r[0]): r[12] for r in rows}
db = sqlite3.connect("file:data/raw/khipu.db?mode=ro", uri=True)
new = dict(db.execute("SELECT KHIPU_ID, INVESTIGATOR_NUM FROM khipu_main"))
missing = sorted(old.keys() - new.keys())

def keys(lines):
    return [int(n) for s in lines for n in re.findall(r"(?:VALUES |\),)\(([0-9]+),", s)]

db.execute("CREATE TEMP TABLE archived(k INTEGER PRIMARY KEY)")
db.executemany("INSERT INTO archived VALUES (?)", [(k,) for k in keys(lines)])
check = db.execute("SELECT k FROM archived EXCEPT SELECT KHIPU_ID FROM khipu_main ORDER BY 1")
assert missing == [k for k, in check]
print(len(old), len(new), len(old.keys() & new.keys()), len(missing))
merged = {k for k in missing if any(
    "/" in label and set(old[k].split("/")) & set(label.split("/"))
    for label in new.values() if label
)}
cords = keys(inserts("cord"))
print(len(merged), sum(k in merged for k in cords), sum(k in missing for k in cords))
```

Expected lines are `548 619 531 17` and `14 2323 2569`. The delimiters are specific to this dump. We also recounted the cord rows with a CSV reader. The second calculation checks selection on the same data.

For provenance, compare slash-separated aliases with `orig_inv_num` and the numbering register, preserving suffixes. Check `DUPLICATE_FLAG`, `DUPLICATE_ID`, both ends of `PRIMARY_CORD_ATTACH` and S01 `primary_cord.ATTACHED_TO_ID`. Inspect `MUSEUM_NAME` and `MUSEUM_NUM` together. Only 10 of the 14 S01 `OKR_NUM` codes occur literally in S02 summary `okr_name`. In the other four cases the accession matches a different label in S02. Do not shift the codes or treat those rows as corroboration.

Match each of the 14 S01 codes independently to the leading `KH` and four digits of stripped S04 `KFG_Khipu_Code`, with a word boundary. All 14 occur, with 138 connections to 79 distinct `LitREF` entries. Review author codes, accession and error flags, references to earlier work, dates and credits before following relevant originals. A flagged identification remains uncertain. We checked likely observers, not every publication citing these objects. Repeating the metadata lookup supplies no new observation.

## What the custodian should verify

Check source permissions and trace which field record each edition actually transcribes. Use the primary cord's orientation, group boundaries, attachment distances, subsidiary paths and drawings to align positions independently of values. Keep ambiguous, moved, missing and damaged cords unresolved. Withdraw the lead if the accession, observation history or attribution fails. Revisit the other records only with new field documentation, a corrected inventory or a reproducible selection error.

As a supplementary exposure check, five of the 14 S01 codes occur literally in E01–E23 study pages (the available files matching `experiments/E[0-9][0-9].md` at `1e5fe95`), and ten occur in the pinned S05 log. These counts overlap. A mention alone cannot establish what someone saw. This check did not affect selection. The reviewer encountered published comparison material and must stay out of prediction. Treat all screened material as development for this team. Before any future trial a separate custodian must check exposure across whole families, establish an earlier accounting relationship between distinct objects and document both changed and explicitly confirmed unchanged readings. No answers were scored. Sample size remains unknown.

@storozhukkk with OpenAI Codex. The review agent selected and recounted the records, checked the sources and wrote this note. No objects were examined by the project.
