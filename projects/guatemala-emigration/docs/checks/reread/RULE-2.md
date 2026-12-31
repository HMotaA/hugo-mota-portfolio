# Rule, round two: 4,000 more cells, read by several readers

Written 2026-12-30, before any cell of this round was read. Committed on the author's computer, not pushed. It changes no published value.
It keeps the terms of [RULE.md](RULE.md) except where this page says otherwise.

**Why.** Round one read 1,038 of the 15,428 values, found no error, and so bounds the wrong ones at 135 (95%). A bound that size leaves room
for doubt. Only more cells make it smaller. The result of round one was known when this was written.

## 1. Population and sample

- **The same 15,428 cells** of the 18 development departments, in the same three strata. Only cells not read in round one can be drawn: 14,390
  (13,995 confirmed twice, 395 column only). The third stratum was read in full in round one.
- **4,000 cells:** all 395 that are left of "column only", and 3,605 drawn at random from "confirmed twice". Python `random`, seed 20261230. The list is
  `sample2.csv`, committed with this rule.
- **The 4,000 are put in one random order** and cut into 40 batches of 100. So the cells of any group of batches are, inside each stratum, a random sample of
  that stratum, and with round one's cells a larger one. The reading can stop after any batch.
- **When it may stop:** for lack of time or budget only, never for what was found; nothing is compared before the last batch that will be read is in. A
  batch counts when it is complete. A batch that was started and not finished is named.
- **The set-aside departments:** none of their cells is drawn. Many pages hold rows of a set-aside department beside rows of the others, as in round one. A script
  paints every indexed cell and name of a set-aside row white on the page image before it cuts anything, and no whole page is saved or shown. On two pages, one of table B3 and one
  of C2, those rows have no place in the index and are not painted; the crops there are of other rows.
- **The three cells on page 206** that wait for the author's decision belong to a set-aside department and to a column no model uses. They stay out.

## 2. What is added to each batch

A batch has 108 slots in a shuffled order. The instructions to the readers mention neither of these additions.

- **3 planted errors, 120 in all.** Cells of round one, shown like any other. Our side of the comparison is made wrong on purpose: a script changes one digit
  for one that looks like it (3 and 8, 1 and 7, 5 and 6, and so on).
- **5 cells of another batch, 200 in all (5%).** Batches 1 and 2 share cells, 3 and 4 share cells, and so on. One reader never gets both halves of a pair.

## 3. Reading

1. The readers are Claude agents that see only a page of instructions and the sheets of their batches. A slot shows its number, the printed name of the row, and the cell between red
   brackets. It shows no table, column, department, value of ours or other reading.
2. The place of the number in its slot is set by its ink: the script takes the printed number that lies most under the box of the index.
3. The reader types the name and the number, or `?` when not sure. A printed dash is 0. A script checks the form of the file, never the answers.
4. **`?`:** the slot is cut again, larger and wider, and read by another reader before anything is compared. A second `?` is unsettled, and counts as wrong.
5. The readings are committed **before** the comparison runs. `compare2.py` stops if they are not.

## 4. Settling a disagreement

- A cell is in disagreement when a number or a name read for it, in either batch, is not ours.
- It is cut again, larger and wider, mixed with as many cells that agree, and read by a reader who has not seen it and is not told why it is asked.
- Then the larger crop, the printed row sum or matching table, and the column total are looked at. The verdicts are those of RULE.md section 4: published value wrong,
  reader wrong, or unsettled. Unsettled counts as wrong. No cell is dropped or replaced.
- If more than 3 cells of one batch turn out "reader wrong", the whole batch is read again by another reader, and both readings are kept and reported.

## 5. Bars for the readers

- **Planted errors:** at most one missed for every 60 planted, so 118 of 120 caught. A `?` that stays is a miss. Below the bar, this round gives no bound.
- **Cells read twice:** how many of the pairs differ, with the exact interval (Clopper-Pearson). It has no bar: every difference is settled as in section 4.

## 6. What is reported

- **The bound over both rounds,** the main figure. Round one's cells and this round's are one random sample of each stratum, without replacement. The bound is the largest number of wrong cells that
  would still give as few as were found with a chance of 2.5% or more, from the exact **hypergeometric** distribution. It counts the finite stratum, which round one's interval ignored.
- A stratum read in full has no bound, only its count. If both sampled strata are still open when the reading stops, each gets 1.25% (Bonferroni). The parts are added up.
- **What it will be, if nothing is found:** 11 cells (0.07%) with all 40 batches, about 28 with 20 and about 47 with 10. With one wrong value, at most 17; with two, 22; with
  three, 27. By this method round one alone gives 130, not 135.
- **This round alone,** by the same method: 12 of the 14,390 cells not read before, if nothing is found. It is there because round one's clean result was known.
- Per stratum: cells read, wrong, unsettled. Every wrong value, with its effect on the share it feeds, for the author's decision. No figure for a department.
- What counts as a problem is as in RULE.md section 6. It is judged on the bound over both rounds.

## 7. Limits known in advance

- **All readers are of one model family** (Claude), the family of round one and of earlier readers. A worn digit that all of them misread the same way is not
  found here, and nothing in this check measures how often that happens. Two readers who agree are not independent proof.
- The bound treats a wrong value in a cell that was read as found. The planted errors test that chain, but the reader who misreads as we did is the case above.
- The planted errors are changed in our file, not on the image.
- The slots were tried on 108 cells of round one, by the author of this rule: 108 of 108 numbers and names as in round one, at 54 slots per sheet.
- It bounds how many errors there are, not how large each one is.

## Amendment 1, 2026-12-30, after the sheets were cut and before any cell is read

- **Two numbers between the brackets.** For one cell of the 4,000, which is also a repeat, the box of the index lies between two printed numbers and touches neither. The slot shows
  both, and the reader is told to answer `?`. If a second look also gives `?` because of where the brackets are, and not because of the print, the cell is settled as in
  section 4 and is not counted as unsettled at once.
- **Slots seen.** The author of this rule saw 41 slots of the batches, picked by a script for an odd place or width of the number, to check the cutting. Their values were not
  compared with anything. The author of this rule reads no batch.

## Amendment 2, 2026-12-30, after the 40 batches were read and before anything is compared

- **One changed answer goes back to `?`.** The reader of batches 10, 20, 30 and 40 first wrote `?` for slot 84 of batch 20, and changed it to a number after seeing batch 40, without opening the sheet of
  batch 20 again. In `readings2/batch_20.tsv` that slot is `?` again, so it gets the second look of section 3. It is the only answer changed by hand.
- **Names the readers doubted.** Two readers noted, for slot 66 of batch 11 and slot 27 of batch 7, that the number is clear and the name less certain. Their answers stay as typed. If the name is not
  ours, the cell is settled as in section 4.
- **Round three** ([RULE-3.md](RULE-3.md)) was written before this round was compared. The script changes that came with it let batch numbers have three digits and paint more of a page white.
  They change no slot of this round.
