# Could the Santa Valley khipus record the 1670 levy?

**Keep the link to the 1670 register open and disputed.** Four identifiable samples all look too early for fibre grown in 1670. A record could have been made on older cords. No date in this review fixes when a knot was tied, changed or last used. We should stop short of assigning the names and tax obligations in that document to specific cords.

This reassessment of one archive records no new physical observations. See the [decision record](scope.md), [source notes and search limits](sources.md), [data](objects.csv) and [reproducible calculations](audit.json).

![Four khipus have two disjoint date ranges each. All eight ranges end before 1670. Two objects have no linked result in the 2014 table.](timeline.svg)

## What we could date

The historical reference is the Christmas **1670** instalment in San Pedro de Corongo. The instructions call for recording obligations on khipu. They do not identify these particular survivors. The six objects have a reported common provenance, without secure independent dates of deposition. [Urton, chapter 12, notes 6–7](https://www.academia.edu/55511858/Urton_La_Historia_Inka_en_Nudos) and [Medrano, pp. 116–117](https://research-repository.st-andrews.ac.uk/bitstream/handle/10023/28761/Thesis-Manuel-Medrano-complete-version.pdf?isAllowed=y&sequence=2#page=127).

| OKR | UR | Radicati no. | Groups | Laboratory | Age in ¹⁴C yr BP ± 1σ | Published 2σ calendar ranges, CE | Gap to 1670 |
|---|---|---:|---:|---|---:|---|---:|
| KH0323 | UR087 | 6 | 48 | UGAMS-11798 | 353 ± 15 | 1468–1524 or 1558–1631 | 39 yr |
| KH0324 | UR088 | 1 | 9 | — | — | No linked 2014 row | — |
| KH0325 | UR089 | 5 | 34 | UGAMS-11799 | 316 ± 14 | 1514–1600 or 1617–1643 | 27 yr |
| KH0326 | UR090 | 3 | 17 | — | — | No linked 2014 row | — |
| KH0327 | UR091 | 2 | 15 | UGAMS-11800 | 321 ± 21 | 1490–1602 or 1612–1643 | 27 yr |
| KH0328 | UR092 | 4 | 10 | UGAMS-11801 | 364 ± 15 | 1455–1522 or 1574–1625 | 45 yr |

Ages and endpoints come from [Cherkinsky and Urton (2014), table 1, p. 34](https://journals.pagepress.net/arc/article/download/arc.2014.5260/4190#page=3). Identities and group counts follow [FitzPatrick (2024), table 1 and §2.1](https://www.academia.edu/125218171/New_Insights_on_Cord_Attachment_and_Social_Hierarchy_in_Six_Khipus_from_the_Santa_Valley_Peru). BP uses 1950 as the reference year. Subtracting a conventional radiocarbon age from 1950 does not give a calibrated year.

- **Coverage.** Four of six objects have identifiable 2014 measurements. They carry 107 of 133 reconstructed groups. This gives four material observations in one collection. We cannot assign a sample's age to every cord on that object.
- **Gaps.** For each union of published ranges, the closest endpoint lies 27–45 years before 1670. Those gaps depend on the chosen ranges. They are neither measured storage times nor hard lower bounds on the ages of the finished khipus.
- **One shared year?** If all four samples had formed in the same calendar year, the printed ranges overlap in three separate windows, 1514–1522, 1574–1600 and 1617–1625. The intersection has no assigned probability. There is no evidence here that the samples share a year. Picking the latest window would discard two alternatives.
- **Two other museum dates.** The [Museo de Arte de Lima](https://artsandculture.google.com/story/TwURueXdUOqKzA) gives 1609–1640 and 1608–1624. It does not unambiguously map those two results to laboratory and object IDs. Either could overlap a previously sampled object. We cannot assign them to the two blank rows by elimination.

## Does the calibration choice change the narrow result?

The 2014 paper names IntCal09. We checked one specific alternative explanation for the mismatch. Would the conventional measurements be close to the atmospheric ages expected in **1670** on either modern reference curve?

| Object | SHCal20 distance in σ | Latest earlier point within 2σ | IntCal20 distance in σ | Latest earlier point within 2σ |
|---|---:|---:|---:|---:|
| KH0323 | 6.86 | 1641 | 9.21 | 1632 |
| KH0325 | 4.99 | 1650 | 7.50 | 1641 |
| KH0327 | 3.85 | 1653 | 5.76 | 1642 |
| KH0328 | 7.49 | 1634 | 9.82 | 1629 |

At 280 calendar years BP the [SHCal20](https://intcal.org/curves/shcal20.14c) and [IntCal20](https://intcal.org/curves/intcal20.14c) means are 233 ± 9 and 187 ± 10 radiocarbon years BP respectively. We divided the absolute sample–curve difference by the square root of the sum of the two quoted variances. For example, the smallest distance is 88 / √(21² + 9²) = 3.85 for KH0327 on SHCal20.

**None of the four measurements passes the two-standard-deviation check at 1670 on either curve.** The earlier columns give the last qualifying annual point in the fixed 1570–1669 search. They illustrate how much the edge moves with curve choice. They do not estimate dates of manufacture, identify an earlier census, or replace the published intervals.

The calculation treats quoted errors as independent for each point. It does not model local atmospheric offsets, different growth seasons, reservoirs, contamination, or the interval between harvest and use. The growing locations of the sampled fibres remain uncertain. A regionally justified calibration could require a mixture. Both columns use the same four ages. [Hogg et al. (2020), §4](https://www.cambridge.org/core/journals/radiocarbon/article/shcal20-southern-hemisphere-calibration-055000-years-cal-bp/2C20CF55E1251FD2822B009EB795C080).

## Which previous conclusions change?

| Earlier work | Decision after checking chronology |
|---|---|
| [M25](../../../catalog/meaning.csv) and [N36](../../../catalog/numbers.csv) · identification with the register | Keep **contested**. The evidence weighs against the narrow version requiring newly grown fibre in 1670. A similar earlier assessment, use of older material in 1670 and a different account all remain possible. Use the register as a comparison, with no presumption of a match. |
| M26 · attachment and social divisions | Keep **contested**. Attachment patterns can be described independently of the register. Using its groups as verified labels would assume the very correspondence being tested. |
| M27 · colour and personal names | Keep **open**. Neither a person's identity nor the order of the names follows from chronology. Require an independently linked record before testing name predictions. |
| [E08](../../../experiments/E08.md) · matching an inventory to cords | **Arithmetic unchanged.** With one added branch, 2,330 of 2,862 synthetic lists fixed at least 50 of 53 addresses. Only 17 of 54 possible omissions did so at every edit position. |
| [E17](../../../experiments/E17.md) · undetected inventory errors | **Arithmetic unchanged.** With two added branches and one disagreement allowed, 1,118 of 74,412 lists retained a map. Every surviving case fixed at least one wrong address. Of those, 1,109 still fixed at least 50 addresses. Allowing two disagreements includes the true map by construction. |

Both experiments used **the same object, Radicati no. 1 (KH0324 / UR088)**. It has no linked row in the 2014 table. The algorithms read its 54 parent positions and 48 immediate child links. They never use the register, the year or the monetary totals. Rechecking the two experiments therefore supports their conclusions about inventory alignment only. It adds no independent support for the historical identification. A separate check still needs an independent transcription of [FTR-002](https://khipus.up.edu.pe/archivo-radicati/ftr-002/) before revealing the proposed matches.

The numerical case itself has limits. There are **133 reconstructed groups, 132 assessed people and competing counts of names**. The reported sum on surviving first cords is 359. Completing two broken entries changes it to 367 or 368. The revised reading of the levy is **367 pesos, 4 reales and 1 cuartillo**. The correspondence relies on reconstruction and the choice of units. [Documentary evidence and discrepancies](sources.md#which-historical-claims-survive).

## What could change this decision?

1. **Locate the Santa-specific report.** Peru's [2023 resolution, articles 1 and 4](https://transparencia.cultura.gob.pe/sites/default/files/transparencia/2023/07/resoluciones-del-viceministerio-de-patrimonio-cultural-e-industrias-culturales/rvm000175-2023-vmpcic-mc.pdf) and [annex](https://cdn.www.gob.pe/uploads/document/file/4918485/RVM%20000175-2023-VMPCIC-MC%20-%20ANEXO.pdf?v=1690814931) give a concrete trail for six cotton samples. Check for a filing with the Dirección General de Patrimonio Arqueológico Inmueble. Request the sample-to-object key, material location on each object, conventional measurements, lab IDs and full calibration assumptions. Keep repeated samples of an object together.
2. **Separate long use from an earlier account.** A securely identified repair or newer attachment could test prolonged use. Dating the original carrier alone cannot do that. Look for independent evidence that a particular earlier or later record refers to these objects.
3. **Compare like with like.** The Corongo records discussed for 1543 and 1594 are leads. First establish which communities, exemptions, assessment periods and currencies each source covers. Freeze the eligible comparisons, missing-value alternatives and penalties for reordering before scoring. Never select the nearest year or headcount after inspecting the results. [Chirinos, pp. 222 and 225–229](https://oai.e-spacio.uned.es/server/api/core/bitstreams/f20d4157-d45b-4660-934e-df50a27cbf53/content#page=222).

Until one of these steps supplies new evidence, further rearrangements of the same lists cannot settle the date.

## Reproduce locally

Use Python 3.11 or later. From the repository root, download the two [official calibration curves](https://intcal.org/curves.html) once into the ignored `dist/curves` directory. In Windows PowerShell use `curl.exe` for `curl`. If you already have both files, skip the downloads and pass their directory to `--curves`.

```sh
curl -fL --create-dirs https://intcal.org/curves/shcal20.14c -o dist/curves/shcal20.14c
curl -fL --create-dirs https://intcal.org/curves/intcal20.14c -o dist/curves/intcal20.14c
python -B docs/santa/chronology/audit.py --curves dist/curves
```

The audit runs offline. It checks the two CSVs and the selected curve values against fixed SHA-256 digests, reproduces [audit.json](audit.json) and [timeline.svg](timeline.svg) in memory and compares them with the saved files. It also reconciles the archived E08 and E17 CSV and JSON totals.

We verified every annual row from 280 through 380 cal BP (1570–1670 CE), 101 per curve. Direct downloads timed out during the publication check, so we tested the audit on those rows retrieved from the official files through a web reader. That check covered all inputs to the calculation. Reading the complete downloads remains untested. See the [curve credits, checks and source terms](sources.md#reproducibility-and-source-boundaries).

For the optional identifier check and both raw recounts, first fetch the pinned S01 and S04 files if needed.

```sh
python -B scripts/inputs.py S01 S04
python -B docs/santa/chronology/audit.py --curves dist/curves --raw data/raw
python -B experiments/check_santa_alignment.py
python -B experiments/check_santa_errors.py
```

The optional `--write` flag on [audit.py](audit.py) refreshes the two generated files only. Recheck the underlying records, digests, tables and source links before changing an input.

31 December 2026 · The maintainer requested this review at `112591e`. Codex reviewed the literature, linked records and prepared the memo. Separate agents checked the search, earlier work and numerical transcription. This is a reanalysis of public evidence from a single archive.
