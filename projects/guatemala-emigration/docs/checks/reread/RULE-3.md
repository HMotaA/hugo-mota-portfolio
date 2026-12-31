# Rule, round three: every cell that is left

Written 2026-12-30, before any cell of this round was read. Committed on the author's computer, not pushed. It changes no published value.
It keeps the terms of [RULE-2.md](RULE-2.md) except where this page says otherwise.

**Why.** Reading turned out cheap: one reader needs about 75 seconds for four batches. So the rest is read too.
**What was known when this was written:** round one's clean result; that round two's 40 batches had been read; and some remarks of its readers about slots that were hard to
read. No reading of round two had been compared with a published value.

## 1. What is read

- **All development cells that rounds one and two did not read:** 10,390, all in the stratum "confirmed twice". Not a sample.
- **Three are left out, so 10,387 are read.** On two pages, one of table B3 and one of C2, the rows of a set-aside department have no place in the index and cannot be painted white. The three cells
  are in the last row above theirs, where a crop could show the top of their first printed line. They are listed in `left_out3.csv` and reported as not read.
- **104 batches, numbered 101 to 204,** in one random order (Python `random`, seed 20261231). The list is `sample3.csv`, committed with this rule.
- **Set-aside departments:** as in round two. New here: the printed total line above each set-aside block is painted white as well. In round two only their municipal rows were, so a slot in the row
  above such a block could show the top edge of that total line; no reader was asked for it. One slot of round two is in the row left out here.

## 2. The batches

- 108 slots each: 100 new cells, 3 planted errors from round one's cells, and 5 cells of the other batch of its pair (101 and 102, 103 and 104, and so on).
- The last batch has 87 new cells and 18 cells of batch 203. In all: 312 planted errors and 533 cells read twice.
- New readers: none of them read a batch of round two. One reader never gets both halves of a pair. The instructions are the same, and again do not mention the additions.

## 3. Reading, second look and settling

- As in RULE-2.md, sections 3 to 5, with its amendments: `?` is looked at again before anything is compared, readings are committed first, `compare3.py` compares, unsettled counts as wrong.
- The bar is the same: one planted error missed for every 60, so at least 307 of 312 caught. Below it, this round's readings are not used.
- **Order:** round two is compared first, by itself, by its own rule, and its result is kept as it comes out. Round three is compared after all its batches are in. Round two's result does not change
  what round three reads, and does not stop it.

## 4. What is reported

- **A count, not a bound.** With all batches read, 15,425 of the 15,428 cells have been read again: how many published values were wrong, how many are unsettled, and the 3 not read. There is no
  sampling error left, so no interval is given for the count.
- **What it does not rest on:** the count is as good as the reading. Beside it stand the share of planted errors caught over the three rounds, with its exact interval (Clopper-Pearson), the
  share of cells that two readers read differently, and the number of cells settled as unsure.
- **If batches are missing at the end,** for lack of time or budget only, the finished ones are a random part of the rest, and the bound of RULE-2.md section 6 is given over all rounds.
- Every wrong value is listed with its effect on the share it feeds, for the author's decision. No figure for a department.

## 5. Limits known in advance

- **One model family.** All readers are Claude, like round one's and earlier readers. A number that all of them misread as we did is counted as right. Reading every cell does not lower that risk, and
  nothing here measures it.
- The planted errors are changed in our file, not on the image. They test the slots, the reading and the comparison, not that shared blind spot.
- "No wrong value found" would not mean "no wrong value".
- The set-aside departments, the averages, and the columns no model uses stay unread.

**Seen by the author of this rule:** one sheet of batch 204 (54 slots), to check the cutting. Nothing was typed or compared, and the author reads no batch.

## Amendment 1, 2026-12-30, after the comparison and before any verdict

- **What the comparison gave:** 13 cells of round three in disagreement. In 8 the second look stayed `?` (10 slots, two cells twice): 6 with two numbers at the brackets, 2 with a blotted digit. In 3 the brackets had been put
  on the number of a neighbouring column. In 2 the number is ours and only the name is not, because our file holds that name printed twice in a row.
- **The third cut.** For the crops of section 4 the brackets are placed from the rest of the block, not from the cell's own box: across, the median place of the column's other numbers; down, a
  plane through the other boxes (least squares). `sample3.py settle` does it, for the 13 cells and the 13 that agree alike. The new reader is told nothing of this.
- **Seen:** the author of this rule has seen the 13 cells, our values for them and the crops, and gives the verdicts with the row sums. The new reader has seen neither values nor sums.
