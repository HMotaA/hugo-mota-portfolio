# Censo 2002 (INE): extraction of the published report

> **In this repo:** the checked CSVs, the doubtful-cell readings and this README. The extraction tools, the page
> crops, the readers' raw answers and the pre-registration of the reading rules (amendments A1–A4) are kept in the
> owner's private extraction repository. `verificacion.log` is here as `verificacion.txt`.

**Source:** INE Guatemala, *Censos Nacionales XI de Población y VI de Habitación 2002: Características de la población y de los locales de habitación censados*, July 2003 (with UNFPA). Downloaded 2026-12-07 from
`https://www.ine.gob.gt/sistema/uploads/2014/02/20/jZqeGe1H9WdUDngYXkWt3GIhUUQCukcg.pdf`
(278 pages; the PDF is not redistributed here; SHA-256 begins `5ecb14a493961466`).

The PDF is a scan with no text layer. Everything here was read with macOS Vision OCR, then checked with arithmetic and, where needed, by eye against the page image. The terms of use were not checked: cite INE as the source.

## What the document contains

| Part | Pages | Contents |
|---|---|---|
| Report | 7–64 | Organisation of the census, political-administrative division, history of Guatemalan censuses (1778–2002), and Cuadros 1–69: national results, mostly compared with the **1981 and 1994 censuses** |
| Annex A: population | 65–162 | Cuadros A1–A12, by department (first page of each) and municipality (the next ~7 pages) |
| Annex B: housing situation | 163–194 | Cuadros B1–B4 |
| Annex C: household | 195–210 | Cuadros C1–C2 |
| Annex D: dwellings | 211–250 | Cuadros D1–D5 |
| Census form, glossary, e-documents | 251–278 | Boleta censal, Glosario censal, list of electronic tabulations |

## What is extracted

### Checked: `csv/`

| File | What | How it was checked |
|---|---|---|
| `cuadro_03_poblacion_1981_1994_2002.csv` | Population by department, **censuses 1981, 1994 and 2002** (p14) | 2002 equals A1 for all 22 departments and sums to A1's national total. The file holds no printed total for 1981 and 1994, so their sums can't be checked from it (corrected 2026-12-30) |
| `cuadro_12_migracion_toda_la_vida_1994_2002.csv` | Lifetime inter-departmental migration (birthplace ≠ residence), 1994 and 2002 (p25) | 8 columns sum to the total; balance = in − out on all 23 rows; 2002 equals A12 |
| `cuadro_13_migracion_reciente_1994_2002.csv` | Recent migration, 1994 (residence in 1990) and 2002 (residence in Dec 1996) (p26) | 1994 values were read by eye; their columns sum and every balance holds. 2002 values come from A12 |
| `cuadro_16_hogares_con_emigrante_1992_2002_departamentos.csv` | Households where, in 1992–2002, someone left to live in another country: percentage distribution by department and area (Cuadro 16, p29), plus the approximate count (share × 132,228; ± 66 households from rounding) and the department rate (count ÷ households of Cuadro C2) | Two readers (Vision OCR; a blind reader on crops) agree on 65 of 66 cells; Zacapa's total (OCR "23") is 2.3, the only value that passes. Each column sums to 100.0; every row's total agrees with its urban and rural parts within 0.085; the shares the report's text quotes match (`../../docs/rule-cuadros-16-17.md`) |
| `cuadro_17_hogares_con_emigrante_1992_2002_area.csv` | The same households by area: 132,228 in total, 64,508 urban, 67,720 rural (Cuadro 17, p29), 6.0% of the 2,200,608 households | Two readers agree; urban + rural = total; percentages match |
| `cuadro_A1…D5_departamentos.csv` (23 files) | The department page of every annex table, 2002 | Every count column: the 22 departments sum exactly to Total País (236 columns). Each cell was read up to three times (whole page at two resolutions, plus a crop of the cell alone). Averages (B2 ×2, C1 ×3) were checked by eye against the page |
| `censo2002_departamentos_formato_largo.csv` | All 23 annex tables in long format: table, department, variable, value, PDF page, check status | — |
| `cuadro_A1…D5_municipios.csv` (22 files; not A12) | The municipal pages of every annex table, 2002: one row per municipality as read, columns as in the department file | Per column within each department: the municipalities must sum exactly to the verified department value. Cells that could not be accepted are empty; the long file says why |
| `censo2002_municipios_formato_largo.csv` | The same in long format: table, department, municipality (OCR name), row, variable, value, PDF page, `estado`, `lectores` | — |
| `municipios_celdas_dudosas.jsonl` | The 74 cells still marked `dudoso`, with every reading (Vision, Qwen4, Claude's eye) | — |

Cross-checks that also pass:
- **A1:** men + women, urban + rural, and the six age groups each equal the total.
- **A2:** Indigenous + non-Indigenous equals the total.
- **A4:** men + women equals the total.
- **A3 and D1:** population in private dwellings is the same in both.
- **D1:** private + collective + no dwelling equals the A1 total.
- **B1, D1:** occupied dwellings agree.

`verificacion.log` lists the 10 cells that OCR missed or misread and how each was resolved.

### Municipal tables: what `estado` means

| `estado` | Cells | Meaning |
|---|---|---|
| `verificado: suma de municipios = departamento` (+ a note in brackets for 1,611 cells) | 70,567 | OCR reads; the column sums exactly to the department value. The bracket says when a cell was not a plain read: derived from a row identity (1,135), the department total minus the rest (107), the one reading variant that makes the column sum (321), copied from the same verified count in D2/D3 (27), or corrected after two blind re-reads and the row total (15, below) or the reader network (6, below) |
| `verificado A1: dos lectores + suma` | 4,824 | Two of three independent readers (Vision OCR, Qwen4 vision, Claude's blind eye) agree, and the column then sums exactly (pre-registered reading rules, amendment A1). `lectores` says which two. `(fila recuperada)` marks the 67 cells of the 5 rows recovered from the page (below); `(página 89, captura)` marks the 423 cells read from screenshots of A3's page 89 (below); `(lectura de Hugo, A2)` and `(relectura ciega)` mark the 314 cells in 16 columns closed by Hugo's own reading or a blind re-read (amendment A2); `(relectura con inclinación por fila)` marks the 253 cells in 15 columns re-read with a box fitted to each printed row's own tilt; `(lectura de Hugo, ronda 2, A3)` marks the 49 cells in 5 columns closed by Hugo's second manual round (amendment A3); `(recaja de columna D1, A3)` marks the 29 cells of D1 `poblacion_colectivos` (Retalhuleu, Suchitepéquez) re-read after their boxes were moved to the right column; `(A4: resto de la columna con dos lectores)` marks the 42 two-reader cells of the 3 columns closed under amendment A4 |
| `verificado A4: identidad de fila + suma de columna` | 3 | Amendment A4: the value the row's own identity gives (e.g. total = sum of the parts, a rule that holds on all 23 department rows), accepted only when the column then also sums exactly. The readers read another value (a damaged digit); their readings are in `lectores` |
| `dudoso: sin valor aceptado` | 74 | No value could be accepted; the column (8 of 5,016, all on page 89) does not sum. The value is left empty; every reading is in `municipios_celdas_dudosas.jsonl`, and the page is `pagina_pdf` |
| `promedio: no verificable por suma` | 1,655 | Averages (B2, C1); sums cannot check them |

In all, 5,008 of 5,016 department columns sum exactly (99.90% of the 75,468 count cells verified).

**Corrected rows (2026-12-25).** The first check added up columns, never rows. Adding the rows as well showed 15 that
missed a printed total, by 2 to 64, in A2, A5, A8, D1 and D5. Each held one misread cell (in 7 of them a 6 and a 9 confused), and another
wrong cell in the same column hid it. Two blind readers re-read every cell of those rows, and both gave the value that
makes the row add up. Old and new values: `correcciones_filas_2002.csv`; both readings:
`reports/extraction/relectura_filas_2002.csv`; rule: `docs/rule-row-totals.md`. Every row now meets all 41 sums that hold
in the printed department tables (`tests/test_row_totals_2002.py`), leaving out the rows with empty A3 cells.

**Columns without a row total (2026-12-26).** Nine count columns (2,979 cells) belong to no row sum, so two misreads that
cancel pass both checks there: `cuarto_exclusivo_cocinar` (B4), six on disability (C1) and two on household businesses (C2). A blind
re-read of all of them found nine cells of C2 that look misread. Six are corrected, because two blind readers and the study's reader
network agree: `actividad_economica_rural` in Chimaltenango rows 7 and 12 and Santa Rosa rows 5 and 6, and
`actividad_economica_urbana` in Jutiapa rows 12 and 15. Old and new values: `correcciones_columnas_2002.csv`; rule:
`docs/rule-row-totals.md`, Amendment 1. **Still published and probably wrong:** `actividad_economica_rural` in Suchitepéquez rows 11, 18 and 19
(published 0, 15 and 0; the blind readers saw 1, 6 and 8), because only one kind of reader backs them
(`docs/results-unchecked-columns.md`). No model uses these nine columns.

**Recovered rows.** The row rebuild had lost 5 municipality rows: Taxisco (A7, Santa Rosa), Rabinal (A4, Baja
Verapaz), and Santa María Visitación, Santa Catarina Ixtahuacán and San Lucas Tolimán (D1, Sololá, a skewed page
where their names had been merged into the row above). They were read from the page under the same A1 rule, and
the three merged names were corrected. The lost San Lucas Tolimán row had also hidden one wrong value: San Marcos
La Laguna, D1 column 4, had been filled as "department total minus the rest" (5); the page shows 0, and it now
reads 0 (Qwen4 + eye). That fill is safe only when no row is missing, and these were the only blocks with
missing rows.

**A3, page 89, from screenshots.** Cuadro A3's municipal rows for Izabal, Zacapa, Chiquimula, Jalapa and Jutiapa
(50 municipalities) are on PDF page 89, a JPEG 2000 scan no decoder on the extraction machine could read. They
were read from two screenshots taken in a viewer that decodes it, under the
same A1 rule. 39 of the 55 columns sum exactly; 16 stay `dudoso` (Jutiapa is complete). The eye was not blind to
the department totals here, so an eye value counts only when Vision or Qwen4 agrees (pre-registered rule). Page 90 is blank.
**Added on 2026-12-31:** ffmpeg's decoder does open page 89, with a warning that the end of the image does not match. Of its 476 published values, 431 were read again as ours by two blind readers, 45 stay unsettled and none was
found wrong ([the re-read](../../docs/checks/reread/README.md#round-seven-the-part-of-page-89-that-opens-sharp)). The page is blurred because the finest part of its first tile is empty in the PDF; the rest opens sharp.

Municipality names are the OCR text (`municipio_ocr`), not yet matched to official codes. Cuadro A12 (migration
between municipalities) is not extracted.

## Caveats for analysis

1. **"Urban" was defined differently in 1981, 1994 and 2002** (p17). Part of the urban share's jump (35.0% in 1994 to 46.1% in 2002) comes from the definition, not from people moving.
2. **The recent-migration windows differ.** 1994 covers 1990–1994 for people aged 3 and over; 2002 covers Dec 1996–2002 for people aged 6 and over. Don't compare the raw counts as if the periods were equal.
3. **The A12 and Cuadro 12/13 population totals exclude people born, or living, abroad.** That is why they don't match A1.
4. **INE's published persons per household (C1) is slightly above** population in private dwellings ÷ households from INE's own tables: 5.11 vs 5.09 nationally, and 0.02–0.03 higher in 9 of 22 departments. The extraction matches the page; the difference is in the source. Use the published figure as published, and don't mix it with a recomputed one.
5. **Department boundaries are comparable from 1981 to 2018 (22 departments). Municipal boundaries are not:** new municipalities were created after 2002, so municipal comparisons with 2018 need a crosswalk (`../crosswalk/`).

## Method

Vision OCR (whole page and single cells), a grid rebuilt from box positions with skew correction, three reads per
cell, and the column-sum check; later rounds used boxes fitted to each printed row's tilt and independent blind
readers with decoys. The scripts stay in the owner's private extraction repository.
