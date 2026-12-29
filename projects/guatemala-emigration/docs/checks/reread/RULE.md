# Rule: how many misread 2002 values could remain in the study's inputs

Written 2026-12-28, before any cell was read for this check. Committed locally, not pushed. It changes no published value.

**Why.** On 2026-12-25, 15 misread values were corrected (D-41). Nine more, in columns no model uses, are listed and not corrected
(D-42). Nobody has measured how many could remain in the values the study does use.

**Earlier work does not answer this.** The reader evaluation (`docs/results-extraction.md`) drew 2,500 random cells and used our value
as the truth. It came from test pages only, with the set-aside departments in it, and its review of the mismatches missed its own quality
bar. The later re-reads took chosen rows and chosen columns.

## 1. Population

- The municipal cells of the 58 count columns named in `config/themes.json`, in the 18 development departments: 15,428 cells of 266
  municipalities, from `data/ine2002/censo2002_municipios_formato_largo.csv`.
- **Left out:** the 4 set-aside departments, whose pages are not opened. Table 16 (households with an emigrant, 1992 to 2002) is out too:
  its shares are of a national total that includes those departments. So nothing here speaks for the "earlier emigration" input.
- Averages, and columns no model uses, are out.

## 2. Strata

Every cell sits in a column that adds up to its department's printed total. The strata differ in what else confirms the cell.

| Stratum | Cells | What it is | Sample |
|---|---|---|---|
| Confirmed twice | the rest | also inside one of the row sums of `tests/test_row_totals_2002.py` | 500 at random |
| Column only | those left of `b3__total_hogares`, `b3__no_disponen` and `d1__poblacion_particulares` | in none of those row sums | 400 at random |
| Filled by arithmetic | `estado` contains "derivado" or "lectura que cuadra" | the value was worked out, or picked because it made the column add up | all |

- The third stratum takes its cells first, so no cell is in two. `sample.py` counts them.
- "Column only" is the weakest stratum there is among the inputs, not an unchecked one: its columns also agree with other tables (B3 with B1,
  D1 with A3).
- Seed 20261228, one draw per stratum without replacement, from sorted cell ids.
- **Why these sizes:** with no error, the 95% upper bound is 0.74% for 500 cells and 0.92% for 400.

## 3. Reading

1. One reader, a Claude context (Opus 5.6), the family that did earlier reads. Crops are cut from the PDF at scale 8.
2. A slot shows an id, the row's printed name at the left of the page, and the cell with some of its surroundings; small marks show the cell.
   No table, column, department, value of ours or other reading is shown. The order is shuffled over all strata.
3. The reader types the name as printed and the number, or `?`. A printed dash is 0.
4. **Placement.** The typed name is compared with the name in our file, so a value given to the wrong row is found. For the columns, one
   header strip per table is looked at, with the place of each sampled column marked.
5. Cells marked `?` are cut again, wider, and read again before anything is compared. A sampled cell with no box gets one measured on the page.
6. The readings are committed **before** the script that compares them runs.
7. **Planted errors.** 16 cells whose published value was or is wrong are mixed in: the corrected ones (compared with their old value) and those of
   C2, outside the set-aside departments. They are in no stratum. The reader must differ from the wrong value on at least 15 of 16;
   if not, the check cannot find errors and gives no rate.

## 4. Settling a disagreement

For each cell where the reading and our value differ, a larger crop, the printed row sum or matching table, and the column total are looked at.

- **Published value wrong:** the scan clearly shows another number.
- **Reader wrong:** the scan clearly shows ours, or the crop had cut or hidden a digit.
- **Unsettled:** the scan does not decide. Counted as wrong in the bound.

If the printed number itself misses a printed total, that is the report's own error and is listed apart. No sampled cell is dropped or replaced.

## 5. What is reported

- Per stratum: cells read, wrong, unsettled, and the exact two-sided 95% interval (Clopper-Pearson). It ignores that the strata are finite, so
  it is slightly wide. For the third stratum, read in full, the count is the answer and the interval is not needed.
- For all inputs: the two sampled strata's upper bounds, each at 97.5% two-sided so that both hold together at 95%, times their
  cells, plus the count found in the third.
- Each proposed correction with its effect on the share it feeds, in percentage points. No rate is given for a department.

## 6. What would count as a problem

- An upper bound above 1% in a sampled stratum: "not shown to be clean".
- A wrong value that moves a model input by 0.5 percentage points or more: a rerun of the models is proposed.
- Any wrong value at all is listed for the author's decision.

## 7. Limits known in advance

The reader is of the same family as earlier readers, so both can misread the same worn digit in the same way. A random sample
bounds how many errors there are, not how large each one is.

## Amendment 1, 2026-12-28, after reading and before any comparison

**Rows and page 204.** 24 sampled cells had no box: 21 of table B3 in one department and 3 of table C2 in another. Their places were measured
on two page images with the numbers in view, so on these two pages more was seen than single cells. Both images were cut to leave out the
set-aside department that shares the pages. Our values were not seen. No cell was marked `?`, so nothing was cut again.

## Amendment 2, 2026-12-29, after the first results and before any cell of table 16 is read

**What changes.** Table 16 is the input of the baseline of finding 1 (the department's earlier emigration), so section 1 no longer leaves it
out. It has no municipal cells: it prints one row per department, with three shares (total, urban, rural).
1. **Population:** the 3 shares of each of the 18 development departments (54 cells), and the 18 department totals of households in C2 that turn a
   share into a rate. All 72 are read, so there is no sampling error. The exact interval is still given, as a measure of the reading.
2. **Not opened:** the rows of the 4 set-aside departments, and the national row. A script finds the rows from the printed names and shows only cells of
   the 18. The national number of households with an emigrant, by which every rate is multiplied, is not read.
3. **Reading:** as in section 3: crops with an id and the printed name, in a shuffled order (seed 20261229), readings committed before they are compared.
4. **Planted errors:** 12 of the 72 cells, drawn by the seed, are shown a second time, and their second reading is held against our value with one digit changed.
   The changed values are made by the script and are not looked at. All 12 must differ, and both readings of a cell must agree.
5. **Row checks, without any national figure:** a department's total share lies between its urban and its rural share; its households in C2 equal the sum of its
   municipalities.
6. **How large an error would matter.** The baseline misses by 3.45 points (mean absolute error, each department predicted without itself). It is computed again
   after changing one department's value at a time, for all 18: by the last printed digit (0.1), by any one digit read as another, by a lost decimal point. Reported: the
   largest change of the 3.45 over the 18, and the smallest error in one share that moves it by 0.05 and by 0.5 points (the study's smallest gain that counts). Never which department.
7. **What would count as a problem:** any wrong value, or a one-digit misread that could move the 3.45 by 0.5 points or more and that no check of this rule would catch.

**Already known:** the 15,428 cells gave no error. Seen before this was written: two of the 18 household totals, on pages opened for Amendment 1; the text of
`data/ine2002/README.md`, which says that one share is 2.3 where the first reader had read 23.
