# How many misread 2002 values could remain in the study's inputs

A random sample of the scanned report, read again blind. Rule: [RULE.md](RULE.md), commit 7fd8ecc7, made before any cell was read; the readings
were committed (0684fbc7) before the script that compares them ran. Local commits, not pushed first. It changes no published value.

## Answer

**No error was found in 1,038 cells.** At most about 0.9% of the 15,428 municipal values the study uses could be wrong (95%).

| Stratum | Cells | Read | Wrong | Unsettled | 95% interval of the share wrong |
|---|---|---|---|---|---|
| Confirmed twice: by its column and by a row sum | 14,495 | 500 | 0 | 0 | 0% to 0.74% |
| Column only: in none of the project's row sums | 795 | 400 | 0 | 0 | 0% to 0.92% |
| Filled by arithmetic or picked to fit the column | 138 | 138 (all) | 0 | 0 | read in full |
| **All inputs** | **15,428** | **1,038** | **0** | **0** | at most 135 cells, 0.88% |

- **By the rule, no problem:** both upper bounds are under 1%, no value is proposed for correction, and nothing needs a rerun.
- **The reader could find errors.** 16 cells with a value known to be wrong were mixed in: 10 with the value from before the correction of 2026-12-25,
  and 6 of C2 that were still published and wrong then (corrected since, D-44). The reading differed from the wrong value in 16 of 16.
- **Rows and columns are the right ones.** In every cell the printed name is closer to our name for that row than to any other in its
  department. The 58 columns sit under the printed heading they are named after, on one page per table. A8 and A9 print numbers for headings;
  the meaning of those numbers was not checked here.

## What it means for the findings

- No input changes, so no finding changes.
- The bound is on **how many** values could be wrong, not on how far off they are. It does not show that every finding would survive 135 errors.
- Zero found is not zero errors. In the first stratum an error must also hide from both a column and a row sum, which no error found so far has done;
  that makes the true share likely lower than the bound, but this sample does not measure it.

## Earlier emigration, the input of the baseline (added 2026-12-29)

Table 16 gives one share per department, not per municipality. All of it was read for the 18 development departments, blind, under Amendment 2 (commit 8b35d1de; readings
committed in 87419628 before they were compared). The rows of the 4 set-aside departments were cut out by script and never shown.

- **No error in 72 cells:** 54 shares, and the 18 household totals that turn a share into a rate. Every cell was read, so nothing is left to sampling; as a measure of the
  reading alone, the exact 95% interval is 0% to 5.0%. 12 of 12 planted wrong values were caught, and 12 of 12 cells read twice gave the same value.
- **Row checks, with no national figure:** each total lies between its urban and rural shares (18 of 18), and each household total is the sum of its municipalities (18 of 18).
- **How large an error would matter.** One department's share changed at a time, the baseline's 3.45 points computed again:

| Error in one share | Lowest change | Highest change |
|---|---|---|
| Last printed digit, 0.1 up or down (36 tried) | -0.01 | +0.01 |
| Any one digit read as another (347 tried) | -0.34 | +9.42 |
| The same, when the total still lies between its parts (136 tried) | -0.30 | +0.19 |
| Decimal point lost (18 tried) | +0.61 | +9.47 |

- **To move the 3.45 by 0.05 points, one share must be wrong by at least 0.4; to move it by 0.5, the study's smallest gain that counts, by at least 2.6.** In 63 of the 347 one-digit
  errors it moves that far, and the row check above catches all 63. No one-digit error lowers it by 0.5.
- **The national household count was not read.** It multiplies every rate alike, and the baseline's predictions do not change with it.
- **Not tried:** errors in two departments at once, and the other models, which also use this input, were not fitted again.

## Not covered

- The 4 set-aside departments, averages, and published columns no model uses. Of the nine misread cells of C2, six are corrected since and three are still published (D-44).
- Errors in the report itself: this compares our values with the print.

## Limits

- **One reader, of the same family as earlier readers** (Claude Opus 5.6). A worn digit that all of them misread the same way would not show.
- **The reader knew that errors were planted,** and had read the list of the six C2 cells and their values in the project's pages. The slots carried no table or
  place in the order, but the test of 16 is easier than a fully blind one.
- **Two pages were seen whole in part.** 24 cells had no box and were measured on the page (RULE.md, Amendment 1).
- The interval treats the strata as endless, which makes it slightly wide.

## Methods

Stratified simple random sampling without replacement (Python `random.sample`, seed 20261228); exact two-sided binomial intervals (Clopper-Pearson, `scipy.stats.beta`); for all
inputs, both sampled bounds at 97.5% (Bonferroni), times their cells; names matched with `difflib.SequenceMatcher`.

## Files

`sample.py` draws the sample and cuts the sheets (it needs the PDF, SHA-256 `5ecb14a4`). `sample.csv`: slot, cell, stratum, page, box. `readings.tsv`: the
name and number read. `compare.py` writes `cells.csv` (reading beside our value) and `summary.json`. `tests/test_reread_check.py` recomputes the table.
`table16.py` does the same for table 16 (`table16_sample.csv`, `table16_readings.tsv`, `table16_summary.json`): seed 20261229, the study's own baseline (binomial GLM, one department left out).
