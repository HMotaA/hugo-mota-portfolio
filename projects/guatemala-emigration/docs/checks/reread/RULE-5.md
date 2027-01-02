# Rule, round five: the 2002 values that had no box

Written 2026-12-31, before any cell of this round was read by a reader. Committed on the author's computer, not pushed. It changes no published value.
It keeps the terms of [RULE-4.md](RULE-4.md) except where this page says otherwise.

**Why.** Round four left 715 published values unread: no script had a place for them on the scan.
**What was known when this was written:** the results of rounds one to four (none found wrong, ten unsettled).

## 1. What is read

- **700 cells:** 476 of table A3 (page 89), 144 of B3 (page 180) and 80 of C2 (page 204).
- **15 stay unread** (`left_out5.csv`). They stand in the two rows right above a set-aside department, which rounds three and four left closed. Six had that reason in `left_out4.csv`. The other nine are in the same row of
  table B3 as a cell of `left_out3.csv`; they had no box either, and that reason was listed first.
- 74 cells of table A3 on page 89 have no published value. They are not read here.

## 2. Page 89

- The program that draws the other pages gives a blank page 89. Our values for it were read from screenshots. **ffmpeg's own JPEG 2000 decoder opens the page** from the same PDF, with a warning that the end of the image does not match.
- The result was looked at whole: the table, its names and its numbers are all there. Page 88, which both programs open, comes out the same from both, to one grey level of 255.
- No set-aside department is on page 89.

## 3. The places, set by hand

- `sample5.py` holds, for each page, measures taken by hand on the image: the first and last name of each department, the white gaps between the columns, and the tilt. From each name it walks along the row from number to number,
  and takes the line of print closest to the last one. The places are `boxes5.csv`.
- **All 700 boxes were drawn on the pages and looked at.** Each stood on one whole number, in its own row and column, and each row's box on its name. Two were wrong at first: the publisher's logo beside one number, and the dotted
  frame beside one name. The logo is now painted white and the strip of names is narrower.
- **Set-aside rows.** On pages 180 and 204 they were found from the strip of names alone, with no number in view. A white band covers them, and their total line, before anything else is drawn or looked at.

## 4. Reading

- **Every cell is read twice, by two different readers.** 14 batches, 801 to 814, of 108 slots: 100 cells and 8 planted errors. The second time the order is another one. Seed 20270105. The list is `sample5.csv`.
- **Three new readers, A, B and C:** Claude agents that see a page of instructions and their sheets, as in round four. The slots show no table, column or department. The instructions mention neither the planted errors nor the double reading.
- **Planted errors:** 112 cells of the same three tables, on the next pages, that earlier rounds read without doubt. One digit of our side is changed by the script. At most one may be missed. Below that, this round gives no count.
- **Third look, before anything is compared.** A cell with a `?`, or with two different numbers, is cut again, larger, and read by the reader who saw neither slot, mixed with as many cells that had no doubt.
- **The reading of a cell is the number that two readings give.** With no such number it is unsettled.
- All readings are committed before `compare5.py results` runs; the script stops if they are not.

## 5. Agreement and disagreement

- **Agreement:** the number is ours, and the name is closer to our name for that row than to any other in its department.
- **Disagreement:** the author of this rule looks at the larger crop and at the printed sums. **Published value wrong** needs two readings of the same other number, and a crop that shows it. **Reader wrong** needs a crop that plainly shows ours.
  Everything else is **unsettled**, and counts as not confirmed.
- **A published value that looks wrong is not changed.** It is listed for the author's decision.
- **Sums made from the blind readings alone** are reported beside the count: the 24 rows of A3 in Jalapa and Jutiapa (total = ten parts) and the 16 rows of B3 (with service = own + shared). They do not rest on our values. A number that all
  readers misread alike would break them, unless another error hides it.

## 6. What is reported

- A count, not a bound: read, wrong, unsettled, and the 15 left out. Beside it: first readings that were `?` or another number, cells whose two readings differ, planted errors caught, and the sums.

## 7. Limits known in advance

- **One model family.** All readers are Claude, like all earlier ones, and so is the author. A number that all of them misread as we did is counted as right, except where a sum of section 5 shows it.
- **The author saw the numbers on these pages** when setting the places, had not seen our values for them, and reads no batch.
- The planted errors are changed on our side, not on the image, and come from pages that print a little more sharply than page 89. They test the chain more than the reading of page 89. The double reading and the sums are the better test there.

## Amendment 1, 2026-12-31, after the sheets were cut and before any reader opened one

- **Page 89 is much blurrier than the pages of the planted errors,** not a little, as section 7 says. One sheet of 54 slots was looked at to check the cutting. So the planted errors say almost nothing about how well page 89 is read. For
  page 89 the result gives, apart from the other two pages: how many first readings were `?` or another number than ours, and how many cells the two readers read differently. No term changes.

## Amendment 2, 2026-12-31, after the 14 batches were read and before any third look or any comparison

- **What the readings gave, with no published value opened:** in no cell did the two readers write two different numbers. In 546 both wrote the same one; in 67 one wrote `?`; in 87 both did, all of them on page 89.
- **Two looks at the larger crop for a cell with two `?`.** Section 4 settles a cell by two readings that agree. With one third look those 87 could never be settled. So the larger crop is also read by one of the first two readers,
  who has seen no value and is told nothing. The two do not see each other's answers. Everything else stays.
- The author looked at one sheet of larger crops, nine cells, to see whether they read better. No answer was written down.
