# UR068 · Can a reader check the four pendants independently?

**All four positions can be located in the catalogues. We could independently verify 0 of 4 from the sources inspected.** The photographs identify the object, but the attachments overlap and the route to each end and knot area is unclear. Leave the [observation sheet](../experiments/E14-inspection.md) blank.

[Issue #26](https://github.com/storozhukkk/khipu-research/issues/26) · [Review protocol](ur068-review-plan.md) · All searches and access attempts on 2026-12-23 UTC. We knew E14 and E16. This review covers one object and makes no assessment of its physical condition.

## Which object?

The [Khipu Field Guide record][kfg] connects KH0305 with UR068, Brezine and the older number 2. Urton and Brezine identify Mackey's No. 2 as UR68 and describe the 2004 re-examination in [their 2007 chapter, pp. 364–365][chapter]. The Open Khipu Repository ([S01](../SOURCES.md), `khipu_main` 1000262) records `cbrezine`, 23 August 2004.

Two official records supply a way to find the object outside those catalogues.

- Peru's [Dirección General de Museos, 2020, item 28, PDF p. 6][registry] lists T-3467, national registration 147550, at the Museo de Sitio Arturo Jiménez Borja – Puruchuco.
- [Alvarez Vera, 2025, §8, pp. 21–22, Table 3, rows 2–3][sampling] links T3467 and 147550 to KH0305 and UR68. Both samples concern one object. Neither row documents a target pendant.

## Coverage by primary pendant

The catalogue addresses below use [S01–S03](../SOURCES.md) under MIT terms. The photographs are cited for inspection only. S01 records a tassel as the beginning (`primary_cord.beginning` = `TL`). This does not establish left or right in a photograph. The [2020 plate][plate] shows a rolled primary cord and overlapping strands. Its text describes 18 groups where S01 lists 17 clusters. A group number alone cannot establish correspondence.

| Pendant | S01 cluster and slot · S02/S03 cell | Object and direction in [Yoshii, p. 359][plate] | Can the end and knot area be assigned? | Attachment detail needed in addition to the common views below |
| --- | --- | --- | --- | --- |
| p34 | 9, first · A35 | UR68 identified, count from origin unclear | Neither can be assigned to p34 | Show the transition from p33 into cluster 9. |
| p38 | 10, first · A39 | UR68 identified, count from origin unclear | Neither can be assigned to p38 | Trace the preceding cluster through p37 to the next attachment. |
| p64 | 15, third · A65 | UR68 identified, count from origin unclear | Neither can be assigned to p64 | Separate p62–p65 and identify the third primary attachment. |
| p68 | 16, third · A69 | UR68 identified, count from origin unclear | Neither can be assigned to p68 | Establish the boundary after p65 and follow p66–p69. |

**Most useful next check.** Look for authorized access to the Puruchuco photographs listed in [Alvarez Vera, §11, p. 25][archive] under *Muestreo 19-9-23*. The archive link returned HTTP 403 on this attempt. Its contents remain unassessed. The report's Fig. 7 shows KH0300, a different object.

For any row, require an identified view with a documented counting direction, overlapping views from the origin that distinguish primaries from subsidiaries, and a continuous trace to scaled details of the end and knot area. An independent firsthand description with a reliable numbering key covering both areas would also warrant reopening that row. Give a future observer the blank sheet alone.

## Which sources are independent?

- **Earlier observation.** Mackey's 1970 dissertation, *Knot Records in Ancient and Modern Peru*, No. 2, pp. 65–82, Fig. 4 (pp. 243–246) and plate 2 (p. 294), is a priority lead. We could not inspect the originals. S04 traces Mackey 1990, Fig. 1, p. 139 to that work. [Urton 2005, pp. 155–158, Fig. 7][urton] compares the earlier records. A correspondence between those drawings and the four modern addresses remains unverified.
- **Catalogue family.** S02 and S03 reuse the Puruchuco documentation. The [S06 Science diagram, Fig. 1, p. 1065][science] (indexed in S04) and [2007 chapter, Figs. 5–7, pp. 365–369][chapter] give analytical representations. [Khosla, §3.3][khosla] and [Farfán and Koile][pairs] work from catalogued records. None supplies an independent view of both areas.
- **One inspected photo series.** [Pancorvo Salicetti, ed., 2020, Quipu 32, pp. 358–359][plate] gives an overview and detail. [Credits, PDF p. 4][credits] name Yutaka Yoshii and the Puruchuco museum. [Salas García, 2025, Photo 8, p. 260][reuse] reproduces both images and credits the 2020 volume. We checked both editions visually and counted the series once.
- **Caption only.** [Brezine and Villacorta, 2020, p. 65, Fig. 46][mali] identifies UR68 by RN 0000147550. Fig. 43 is a comparison. The text points to Fig. 44, whose caption identifies other objects. We checked indexed captions. The image was unavailable at the linked PDF on this attempt.
- **Unresolved photos.** S04 flags identification problems for Arellano Hoffmann 1999, p. 224, Urton 2003, p. 34 and Artzi 2009, appendix 26. Artzi follows Arellano, as does the related text in Artzi 2010, p. 197. Check the inventory numbers first. For Mann 2005, p. 1009, Urton 2015, pp. 155, 157 and Urton 2017, Fig. 5.8, p. 93, we could not verify the image detail or independence. Urton 2017, Figs. 5.10–11, pp. 96–97 are diagrams. These gaps do not imply that the originals lack useful detail.

## Recheck the evidence

Run `python scripts/inputs.py --fetch` and `python scripts/build.py` as in the [reproduction guide](../README.md#reproduce-the-results). Search both identifiers with `python scripts/find.py UR068 --limit 30` and `python scripts/find.py KH0305 --limit 30`. The local catalogue and S05 yielded no additional independent view. We followed Puruchuco, UR68, Mackey No. 2, T-3467 and the registration number in English and Spanish searches.

1. In S04 (Thompson, KBCR v09, Figshare v6), filter `connections.csv` on `KFG_Khipu_Code` = `KH0305 = UR068`. The same 25 works appear under either identifier. Three full and nine partial photo flags overlap in two works, leaving ten leads. Each flag records a bibliographic lead. Several can point to the same photograph.
2. In S01, filter `cord` to `khipu_id=1000262`, `cord_level=1`. Join `cord_cluster` by object and cluster ID. Compare `cord_ordinal` and `cluster_ordinal` against the cluster bounds. We cross-checked the four addresses in the original `Cords` sheets of S02 `UR068.xlsx` (2024) and S03 `KH0305.xlsx` (2026) and in the local index.

The [source ledger](../SOURCES.md) records versions, contributors and licenses. S01–S03 data are MIT licensed. Thompson's S04 is CC BY-NC-SA 4.0. No permission to reproduce the photographs or other third-party materials is assumed.

Prepared for @storozhukkk by OpenAI Codex. The coordinating agent identified the MALI, EY and ministry leads and cross-checked catalogue positions. The reviewing agent traced the sources, inspected accessible images and wrote this review.

[kfg]: https://www.khipufieldguide.com/catalog/KH0305.html
[chapter]: https://www.academia.edu/12559815/Information_Control_in_the_Palace_of_Puruchuco_An_Accounting_Hierarchy_in_a_Khipu_Archive_from_Coastal_Peru
[registry]: https://transparencia.cultura.gob.pe/sites/default/files/transparencia/2020/03/resoluciones-directorales/resoluciondirectoral-000022-2020-dgm-mcaccesible.pdf#page=6
[sampling]: https://museos.cultura.pe/sites/default/files/publicaciones/pdf/Alvarez%20%282025%29%20Informe%20proyecto%20Dataci%C3%B3n%20de%20Alta%20Precisi%C3%B3n%20de%20Khipus%20Inca%20Mediante%20el%20Modelamiento%20Bayesiano%20de%20Fechados%20Radiocarb%C3%B3nicos.pdf#page=22
[archive]: https://museos.cultura.pe/sites/default/files/publicaciones/pdf/Alvarez%20%282025%29%20Informe%20proyecto%20Dataci%C3%B3n%20de%20Alta%20Precisi%C3%B3n%20de%20Khipus%20Inca%20Mediante%20el%20Modelamiento%20Bayesiano%20de%20Fechados%20Radiocarb%C3%B3nicos.pdf#page=25
[urton]: https://dash.harvard.edu/server/api/core/bitstreams/7312037e-6b09-6bd4-e053-0100007fdf3b/content#page=12
[science]: https://doi.org/10.1126/science.1113426
[khosla]: https://www.khipufieldguide.com/notebook/appendix/notebooks/12%20-%20Replicating%20Purucucho.html
[pairs]: https://github.com/JokerSF5/khipu-repeated-runs
[plate]: https://www.ey.com/content/dam/ey-unified-site/ey-com/es-pe/insights/growth/documents/ey-libro-quipus-y-quipucamayoc-codificacion-administracion-antiguo-peru-v2.pdf#page=181
[credits]: https://www.ey.com/content/dam/ey-unified-site/ey-com/es-pe/insights/growth/documents/ey-libro-quipus-y-quipucamayoc-codificacion-administracion-antiguo-peru-v2.pdf#page=4
[reuse]: https://www.ey.com/content/dam/ey-unified-site/ey-com/es-pe/insights/growth/documents/ey-interpretacion-linguistica-quipus.pdf#page=263
[mali]: https://mali.pe/wp-content/uploads/2020/11/Coleccion-de-khipus-del-museo-de-Puruchuco.pdf#page=4
