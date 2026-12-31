# Conchucos tribute and the disputed 3,821 pesos

31 December 2026 · Source review · [Scope](scope.txt) · [Evidence and retrieval notes](sources.md) · [Earlier attribution review](https://github.com/storozhukkk/khipu-research/blob/51a4374ab96a76b250eb1b045061e0bbddc2fcdf/docs/santa/conchucos/README.md)

**Two different amounts survive in Seville. Both pass the checks available in their own accounts.** The summary of Toledo's assessments gives **3,251 pesos 2 tomines**. The return associated with the 1591 order gives **3,281 pesos 2 tomines**. The second Conchucos line remains **2,831 pesos 2 tomines** in both documents.

The search did not recover a securely dated 1571 schedule with **3,821**. Preserve that figure as a published reading. We cannot yet correct it or use it to calculate a historical decline.

## Where the figures come from

| Witness | Larger Conchucos entry | Smaller Conchucos entry | Evidence for the date and identity |
|---|---:|---:|---|
| [León Gómez, table 4, p. 44](https://tarea.org.pe/old/wp-content/uploads/2018/11/Miguel_Leon_Entre-quebradas-y-montanas.pdf#page=45) | 3,821 | 2,831 | 1571 in the table. Letters A and B only. No specific folio for either cell. |
| [Cook, p. 28, n. 10](https://revistas.cultura.gob.pe/index.php/historiaycultura/article/download/269/297#page=6) | 3,281 | 2,831 | Attributes the pair to 1571. Names Estupiñán and Catalina de Mori. Cites the Risco volume. |
| [Toledo summary, Guánuco, PDF 956](https://idus.us.es/server/api/core/bitstreams/52aecfd6-9b94-4ca0-a137-cb295ae15de4/content#page=956) | 3,251 + 2 t | 2,831 + 2 t | Extract from two books of assessments ordered in 1575. The compiler refers to 1603. No personal names on these lines. |
| [Morales, PDF 365](https://idus.us.es/server/api/core/bitstreams/52aecfd6-9b94-4ca0-a137-cb295ae15de4/content#page=365) and [366](https://idus.us.es/server/api/core/bitstreams/52aecfd6-9b94-4ca0-a137-cb295ae15de4/content#page=366) | 3,281 + 2 t | 2,831 + 2 t | Order dated 1591. Captain Estupiñán with 882 tributaries, Catalina de Mori with 760. The underlying counts may be older. |
| [Vázquez de Espinosa, §1839, p. 647](https://anaforas.fic.edu.uy/jspui/bitstream/123456789/105735/1/vasquezEspinosa.pdf#page=664) | 3,251 + 2 t | 2,831 + 2 t | Later compilation. Gross tribute for the former Pardavé grant with 867 tributaries and Mori with 755. |

Amounts are in pesos. One tomín (t) is one eighth of a peso. The first two sources print whole pesos here. No fractional part has been supplied for them. The table compares entries within documents. It does not assume that the same individuals, boundaries or payment periods recur.

## Recovering the disputed line without reading its tens digit

In [Seville A 330/122](https://hdl.handle.net/11441/120120) the Guánuco rows start near the bottom of [image 956](https://idus.us.es/server/api/core/bitstreams/52aecfd6-9b94-4ca0-a137-cb295ae15de4/content#page=956) after the total for Los Reyes. The first Conchucos is the sixth Guánuco row, between Tarama and Ichohuari. The other is the eleventh and last row on that image. The adjacent numbers 271 and 282 appear to be references. The number 282 recurs beside Piscobamba. We do not use them as taxpayer counts or unique identifiers.

| Gross assessment | Pesos | Tomines |
|---|---:|---:|
| First 11 rows, subtotal also carried to the next image | 40,689 | 6 |
| Other ten rows on this image | 37,438 | 4 |
| **First Conchucos by subtraction** | **3,251** | **2** |
| Remaining 26 rows on [image 957](https://idus.us.es/server/api/core/bitstreams/52aecfd6-9b94-4ca0-a137-cb295ae15de4/content#page=957) | 25,965 | 0 |
| All 37 rows, also on the [provincial summary, image 926](https://idus.us.es/server/api/core/bitstreams/52aecfd6-9b94-4ca0-a137-cb295ae15de4/content#page=926) | 66,654 | 6 |

Replacing 3,251 with 3,281 while keeping the two tomines would overshoot the subtotal by 30 pesos. For 3,821 the excess would already exceed 569 pesos even with no tomines added. The ledger check fixes the 1575 summary's reading. It cannot identify a missing amount from 1571.

In the Morales return the king's fifth is 656 pesos 2 tomines. Multiplying by five recovers 3,281 pesos 2 tomines exactly. The fifth on the other line likewise reproduces 2,831 pesos 2 tomines. These are checks within a source, not additional surveys.

## What could explain the difference?

**The two manuscript amounts differ by exactly 30 pesos.** In the later gross table, dividing 3,251 pesos 2 tomines by 867 and 2,831 pesos 2 tomines by 755 gives **30 tomines per taxpayer** in both cases. At this effective rate, the difference corresponds to eight taxpayers. The larger Morales amount would require 875 payers, seven fewer than the 882 listed.

There is a reason to consider exemptions. On the Mori side, a [certificate of 5 October 1594](https://perucatolico.com/wp-content/uploads/ey-libro-santo-toribio-visitas.pdf#page=321) explicitly deducts five caciques from 760, leaving 755. On the other side no verified document deducts seven from 882. The general tariff in §1839 also differs from the rate implied by these two lines. Treat the eight-person calculation as an explanation to test. It does not establish a tax rule or a population change.

**The book's 3,821 remains a separate problem.** Exchanging the two middle digits of Cook's 3,281 produces 3,821 and preserves the smaller figure. A transcription error is plausible. A different assessment remains possible. Neither the summaries nor the book's collective source list identify the exact line used for 1571.

## Decision

Keep the [five pairs](pair.csv) separate. Exclude the disputed 1571 cell from quantitative trends. Neither regional line identifies the Recuay community of Corongo. The most useful next evidence is the 1571 folio or the author's cell-specific source. The [archive notes](sources.md) give the exact references and the limits of the search.

Run `python -B docs/santa/toledo/check.py` from the project root. The [offline check](check.py) reads only this folder. It replays [37 gross assessments](guanuco.csv), [eight later gross entries](espinosa.csv) and the two royal fifths. Names, dates and provenance require reading the sources.

The plain-text scope preserves the original local search plan byte for byte. Its relative paths refer to the research workspace. The links in this report point to the reviewed versions.
