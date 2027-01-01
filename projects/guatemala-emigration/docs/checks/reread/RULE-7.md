# Rule, round seven: the cells of page 89 that open sharp

Written 2026-12-31, before any reader opened a slot. Committed on the author's computer, not pushed. **It changes no published value.** It keeps the terms of [RULE-6.md](RULE-6.md) except where this page says otherwise.

**What was known when this was written**

- **Round five's readings of these cells exist** (`readings5/`), taken from a blurred picture. Two readings never agreed on a number for any of them; where one reader gave a number, it was ours. The readers of this round are new agents. They will not see those readings,
  nor be told of them, and no step below uses them.
- The writer of this rule, a Claude agent, has seen a part of the sharp picture (the block of Jalapa and the first rows of Jutiapa) while finding out why the page was blurred,
  and a small blurred picture of the whole page. It looked at one slot to check the cutting, and reads none.

## 1. What is read

- **50 cells of table A3:** of the 95 that round five left unsettled, those that lie wholly outside the page's first tile. The other 45 stay as they are: their sharpness is not in the file.
- **50 control cells,** drawn at random (seed 20270107) from the published cells of the same three tiles that round five settled.

## 2. The sharp picture, checked before it is cut

Leaving out the empty part must not alter the rest. `sample7.py tiles` writes `tiles7.json`. **If one of these fails, nothing is read.** It was run, and passed, before this rule was committed.

- **Bytes:** the parts of the other three tiles are the same, byte for byte, before and after.
- **Coarser levels:** decoded at half size, where the empty part plays no role, the file before and the file after give the same picture, pixel for pixel, in the three tiles. In the first tile they are the same at full size.
- **Two decoders:** ffmpeg's own and OpenJPEG (in Pillow) give the same full-size picture to within 1 grey level of 255.
- **A page that is whole:** the same part is taken out of page 88, which has no fault. Its other three tiles must not change by one pixel.

## 3. Reading

- As in RULE-6.md, section 3: two new readers, A and B, every cell and control once each, in two orders, nine larger crops on a sheet; a second look at each reader's own `?` cells mixed with as many others; the same rule for *a reader's number* and for *agreed*.
- All readings are committed before `compare7.py results` runs; the script stops if they are not.

## 4. Outcomes

- **Confirmed:** agreed on our number, and a printed total confirms it. The sums are made with the number that the readers agree on; the other cells of the row or column take the readers' agreed number where this round has one, and ours elsewhere.
  - **Row total,** where the row has no empty cell: the ten parts add up to the population in private dwellings of table D1. Our values were not chosen by it.
  - **Column total:** the municipalities add up to the department's number on page 83. Our values were once accepted by this sum, so it is the weaker of the two. Cells that have only this one are counted apart.
- **Looks wrong:** agreed on another number. It is reported with its sums and with whether a model uses it, and **it is never changed here**.
- **Unsettled:** everything else, also a cell that is agreed on our number while one of its totals breaks.

## 5. Planted errors and controls

- One digit of our value of each control is changed on our side to one that looks like it, as in RULE-6.md, section 5.
- **No cell counts as confirmed** if more than one planted error is missed, or if more than one control is misread.

## 6. Limits known in advance

- One model family, and no person has checked the readings.
- The controls are cells that two readers could read even when blurred. They are a little easier than the 50.
