# Rule, round four: the 2002 values the study does not use

Written 2026-12-30, before any cell of this round was read. Committed on the author's computer, not pushed. It changes no published value.
It keeps the terms of [RULE-3.md](RULE-3.md) except where this page says otherwise.

**Why.** Rounds one to three read the 15,428 municipal values the study uses. The project also publishes 45,146 others for the same 18 development departments. Nobody has read those again as a whole.
**What was known when this was written:** the results of rounds one to three (none found wrong, two unsettled), and the 15 and 6 values corrected in December. No reading of this round exists.

## 1. What is read

- **44,431 cells:** every published municipal value of the 18 departments that no model uses and that has a box in the index of cells.
- **Left out, with the reason** (`left_out4.csv`), and never counted as read:

| Cells | Why |
|---|---|
| 682 | No box: the script that rebuilt the pages (T-102) could not parse the block. 153 cells of table B3 on page 180, 80 of table C2 on page 204, and 449 of table A3 on page 89 |
| 27 | No box on the scan: they were read from a screenshot of page 89 |
| 6 | The row right above a set-aside department whose rows cannot be painted out |

- 74 more cells of table A3 have no published value, so there is nothing to compare. The averages are not in the index of cells.
- **No value of a set-aside department** is drawn, cut or compared. The three cells of page 206 that wait for the author's decision are among those.
- 16 of the cells were planted errors in round one. They are read here like any other.

## 2. Waves, and when to stop

- **One random order of all the cells** (Python `random`, seed 20270101), cut into batches of 100 and into waves of 100 batches. Waves 1 to 4 have 10,000 cells each, wave 5 has 4,431. The list is `sample4.csv.gz`, committed with this rule.
- Batches are numbered from 301. Wave 1 is 301 to 400, wave 5 is 701 to 745.
- **So the waves finished at any time are a random sample** of the 44,431, and each wave is one by itself.
- **It may stop only between waves, and only for lack of Claude usage or time,** never because of a result. Each wave is compared when it is complete. The page then says why it stopped.
- **If it stops early, the answer is a bound:** "of the 44,431 values, N were read; at most M could be wrong (95%)", by the exact hypergeometric distribution of RULE-2.md section 6, with 2.5% in the upper tail. If nothing is found,
  M is 14 after wave 1, then 6, 3 and 1. The bound holds for the waves read at the stop. The bounds given after earlier waves are steps on the way, not separate claims.
- **If it finishes, the answer is a count:** wrong, unsettled, and the 715 left out, with no interval.

## 3. Where the brackets go (new)

In round three our script put the brackets in the wrong place in 9 of 13 slots that disagreed. `place.py` replaces it, for the first cut and for every later one:

1. **Row:** a plane through the block's boxes of normal height (least squares), then moved to the line of print closest to it (median over the row).
2. **Column:** in the rows that show as many printed numbers as the table has columns, the numbers are counted from the left. A column's place is the median over those rows, with the tilt of the page. When a block has
   too few such rows, it takes the columns of the nearest block of the same table on the page.
3. **Name:** the first words from the left edge of the page, on the same row. The publisher's logo is taken out of the ink first.
4. A crop is one row high. It never reaches the next line of print.

**Tried before this rule, by its author:**

- In 375 of the 390 blocks the columns could be counted. The other 15, tables B3 and D3 among them, were looked at whole, with the place of every number drawn on them: each was in its own column.
- 108 cells read in earlier rounds were cut, half of them from the kinds that had failed. 106 gave the published number and row. The other two are the two blotted digits, read as `?`.
- **The first version took a number for the name** in all of table C1 and in one block of table C2, whose first columns are not in the index. A check of the width of every name found it. After the repair, 52 crops of those tables were looked at: all right.
- 324 crops of this round's own cells were looked at, only to see that each shows one whole number and one name: all the cells where the new place is not the old one, 60 with a box of double height, 60 from last rows, and others at
  random. 322 were right. Two were spoiled by the logo; it is now taken out. One of the two, on page 103, touches the logo: its number is whole but not centred.
- **None of these crops of this round's cells was compared with its published value.**

## 4. The batches, the reading and the settling

- 108 slots: 100 new cells, 3 planted errors, 5 cells of the other batch of its pair (301 and 302, 303 and 304, and so on). Batch 745 has no pair, so it repeats cells of 744; its last places are filled with repeats.
- **Planted errors:** cells read without disagreement in rounds one to three, with one digit of our side changed. In all 1,335. The bar is the same, one missed for every 60. A wave set that does not meet it gives no bound and no count.
- **New readers** for each wave, ids from R41. One reader never gets both halves of a pair. The instructions are the same and mention neither addition.
- `?`, second look, commits before the comparison, and settling: as in RULE-2.md sections 3 and 4 and RULE-3.md. `compare4.py` compares; it refuses an incomplete wave. Names that our file holds twice in a row are compared once.
- A blotted digit that no reader can read stays unsettled and counts as wrong in the bound, also when the printed sums agree with ours. The page says so when they do.
- **A published value that looks wrong** is not changed. It is listed for the author's decision. No model uses these values, so no finding can change.

## 5. Set-aside departments

- Their rows and the total line above each block are painted white on the page image before anything is cut, as in round three.
- **Checked by script for all slots of this round,** on the 131 pages: no crop, at its widest, reaches any of 31,068 printed places of a set-aside row, its name or its total line; and no ink is left there after the painting. On two pages the
  set-aside rows have no box, so the script cannot see them; there the row above them is left out (the 6 cells of section 1), and every other crop is one row high on a row of another department.
- The first run of this check found names of set-aside rows in table C1 that round three's painting did not cover. No crop reached them. They are now painted too.

## 6. Limits known in advance

- **One model family.** All readers are Claude, like all earlier ones of this check. A number that all of them misread as we did is counted as right.
- **Nine of the columns belong to no row sum,** so an error there has less to stop it than elsewhere. Six wrong values were found in them in December, and corrected. The answer is given for all the cells together, and beside it the count for these nine
  columns.
- The planted errors are changed on our side, not on the image.
- The author of this rule saw the crops and blocks of section 3, and reads no batch.

## Amendment 1 (2026-12-30, after wave 1 was read, before any of it was compared)

- **Section 4 said "No model uses these values, so no finding can change". That is true of the emigration models only.** 4,046 of the 44,431 cells are also in the list that the project's reading systems were scored on
  (`data/eval/read_list.jsonl`; 920 of them in wave 1). There the published value is the answer key. A wrong value could change a printed reader score or an error count, so the page checks each wrong cell against that list and says what it would touch.
- No term of the comparison changes. When this was written, no reading of wave 1 had been held against a published value; 25 of its 10,800 slots were `?` and wait for the second look.

## Amendment 2 (2026-12-31, after all waves were read and compared)

- **Amendment 1 left out a use.** 29,328 of the 44,431 cells were also training labels of the project's reader network, and 2,772 more were its validation cells (`src/reader_data.py`). With the test list of Amendment 1, this is the whole use of these values
  that was found in the project. No model of emigration uses them.
- This was noticed when the page was written, with the results known. It changes no term and no figure of the comparison.
