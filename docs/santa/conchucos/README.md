# Conchucos and the two tribute amounts in the 1591 return

31 December 2026 · Documentary review · [Scope fixed before review](scope.txt) · [Sources and limitations](sources.md) · [Previous archive search](https://github.com/storozhukkk/khipu-research/blob/4c0210596daadf48b1b74da7f26d8dd67656c231/docs/santa/archives/README.md)

**Catalina de Mori is on the line with 760 tributaries and 2,831 pesos 2 tomines.** This is the amount printed under Conchucos **B** in Miguel Ángel León Gómez's table 4. The same author lists Catalina under **A** in table 3. All seven local amounts for 1591 can be reconciled with the earlier sources. Carrying the letters from one table to the next would attach the wrong assessment to her.

## What the sources actually connect

The two units were both called Conchucos. An *encomienda* gave the holder rights to receive tribute. A letter used by a historian to distinguish the two grants is a separate piece of information from a name written on a fiscal return.

| Witness and named holder | Tributaries | Annual amount | [Table 3, p. 38](https://tarea.org.pe/old/wp-content/uploads/2018/11/Miguel_Leon_Entre-quebradas-y-montanas.pdf#page=39) by name within Conchucos | [Table 4, p. 44](https://tarea.org.pe/old/wp-content/uploads/2018/11/Miguel_Leon_Entre-quebradas-y-montanas.pdf#page=45) by amount in that year |
|---|---:|---:|:---:|:---:|
| [c. 1561 · Juan de Mori](https://revistas.cultura.gob.pe/index.php/historiaycultura/article/download/286/323#page=27) | — | 4,000 pesos | A | A |
| [c. 1561 · Valentín Pardavé](https://revistas.cultura.gob.pe/index.php/historiaycultura/article/download/286/323#page=26) | — | 3,200 pesos | B | B |
| [1591 return · Captain Estupiñán](https://idus.us.es/server/api/core/bitstreams/52aecfd6-9b94-4ca0-a137-cb295ae15de4/content#page=365) | 882 | 3,281 pesos 2 tomines | Unlisted | A |
| [1591 return · Catalina de Mori](https://idus.us.es/server/api/core/bitstreams/52aecfd6-9b94-4ca0-a137-cb295ae15de4/content#page=366) | 760 | 2,831 pesos 2 tomines | A | B |

The last column identifies the row with that amount. Table 4 supplies no holder names. Table 3 lists Juan de Mori for both Ichopincos and Conchucos. Within Conchucos, Juan, Catalina and Hernando de Chávez all carry A. The 1561 lines used here give no headcounts. The 1591 date identifies the return by the date of its initiating order. The individual assessments could be older.

**The discrepancy can be localized.** In the 1866 edition cited by León Gómez the two lines retain their original relative order but lose both names. Four other lines separate them. Reading the first Conchucos as A and the second as B produces exactly the published assignment. That is a possible explanation. The evidence cannot establish the author's procedure or rule out a different local convention. [Edition, p. 45](https://upload.wikimedia.org/wikipedia/commons/7/74/Colecci%C3%B3n_de_documentos_in%C3%A9ditos%2C_relativos_al_descubrimiento%2C_conquista_y_organizaci%C3%B3n_de_las_..._%28IA_coleccindedocum10ultrgoog%29.pdf#page=49) · [Source note under table 4](https://tarea.org.pe/old/wp-content/uploads/2018/11/Miguel_Leon_Entre-quebradas-y-montanas.pdf#page=45)

**A global exchange fails.** The earlier register independently names both holders for the 1561 comparison. Swapping the two letters for all years would turn both agreements into disagreements. For 1591, using table 3's convention would put **760 under A**. Assigning **882 to B** additionally requires that the grants form the same exhaustive pair across sources. The manuscript names Estupiñán on this line. Table 3 gives him no letter. We leave that link open.

## Two checks on the amounts

- All seven entries for 1591 agree with the manuscript and the edition when the figures after the comma represent tomines. The five other rows control for units and transcription. They supply no information about which Conchucos is A. [All seven transcriptions](assessments.csv)
- The royal fifth in each Conchucos line reproduces the annual amount exactly. Five times 656 pesos 2 tomines is 3,281 pesos 2 tomines, and five times 566 pesos 2 tomines is 2,831 pesos 2 tomines. The two assessments differ by **450 pesos**, with **6,112 pesos 4 tomines** combined. A label swap leaves this total unchanged. The fifth checks arithmetic within the same record.

## Consequence for the Santa research

Keep the manuscript names, counts, units, source marks and locations together. Store the book's labels separately by table and year. Counting both the manuscript and the printed copy would duplicate the evidence. A later editor's A/B convention cannot identify a community by itself.

The [1583 account](https://archive.org/download/juiciodelmitese02magoog/juiciodelmitese02magoog.pdf#page=258) also places 760 with Catalina and lists Corongo among several settlements. The [1594 records](https://perucatolico.com/wp-content/uploads/ey-libro-santo-toribio-visitas.pdf#page=321) distinguish the assessment from the count for one collection period. [Corongo itself](https://perucatolico.com/wp-content/uploads/ey-libro-santo-toribio-visitas.pdf#page=323) was then divided between two holders. **Neither 760 nor 882 isolates the Recuay population sought in Corongo.** No comparison with a khipu follows from this correction.

Reopen the label question if a table-specific key, erratum or working notes appear. To resolve the other grant, seek a dated title or reassessment tying the named holder to the settlements and the 882 line. For a local count the useful document is still a disaggregated [Pallasca assessment or Corongo roll](https://github.com/storozhukkk/khipu-research/blob/4c0210596daadf48b1b74da7f26d8dd67656c231/docs/santa/archives/holdings.md).

## Replay

Run `python -B docs/santa/conchucos/check.py` from the project root. The [script](check.py) reads only this folder. It compares the manuscript with the edition, checks the seven amounts and fifths, and matches the [four named observations](holders.csv) to the book within each year. It checks the supplied transcriptions, without inferring a succession or identifying a person from an amount alone. See the [reading notes](sources.md) for the records needed to verify the transcription itself.

The plain-text scope preserves the original local search plan byte for byte. Its relative paths refer to the research workspace. The links in this report point to the reviewed versions.
