# Ready: six of the nine C2 cells (question 8)

Cost to undo: costly by the letter (it changes published numbers), but one revert restores every file; `tests/test_row_totals_2002.py` guards it.

**What changes:** six published values in table C2, household businesses: Chimaltenango rows 7 and 12, Santa Rosa rows 5 and 6, Jutiapa
rows 12 and 15. With them change the two 2002 files, the cell index, `dataset_dev.csv`, their hashes and the texts that said "9 cells look wrong".

**The exception to the rule** (`docs/rule-row-totals.md`, Amendment 1): where no row total exists, a value may change when two blind readers
and all three seeds of our reader network agree on it, and the column still adds up. Written after seeing the readings, and says so.

**Left out: the three cells of Suchitepéquez** (rows 11, 18, 19). The network trained on that page, so only two readers of one model family
back them. They look right to me on the scan. To add them, look at the scan yourself (PDF page 206, last column) and tell me what you read.

**Does a published result change? No.** No model uses these columns; the 8 themes' inputs are identical. The scan readers' scores
stay as published. On the corrected values the network would have 26 wrong of 2,500 (1.04%), still over its 1.0% bar.

**What "yes" does:** accepts the exception and merges this change.
**How to undo:** `git revert` the branch's commit.

**Checked on 2026-12-26:** index and dataset rebuilt byte for byte from the old values, then only 6 cells differ; every column still
meets its printed total; both scorers rerun on the new values. The full test suite passes; the 9 tests
that need the crop images were run apart, with the images linked in.
