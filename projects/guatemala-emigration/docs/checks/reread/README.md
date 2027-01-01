# How many misread 2002 values remain in the study's inputs

The scanned report read again, blind, in three rounds: a random sample of 1,038 values (2026-12-28), 4,000 more, and then every one that was left (both 2026-12-30).
It changes no published value. Two more rounds read the published values the study does not use: [round four](#round-four-the-published-values-the-study-does-not-use), and [round five](#round-five-the-values-that-had-no-box) for those that had no box.
[Round six](#round-six-the-74-cells-that-were-never-published) tried the 74 cells that have no published value.
[Round seven](#round-seven-the-part-of-page-89-that-opens-sharp) read 50 of round five's unsettled cells again, from a sharper picture.
**All rounds:** 60,556 of 60,574 published municipal values of the 18 development departments were read again. None was found wrong, 55 are unsettled, 18 were not read.

## Answer, after three rounds

**No published value was found wrong.** 15,425 of the 15,428 municipal values used for the 18 development departments were read again; two of them have a digit that nobody could read. Three were not opened. The inputs of the 4 test departments were not part of this check.

| Round | Cells read | Wrong | Unsettled | Planted errors caught | Cells read twice that differ |
|---|---|---|---|---|---|
| One, random | 1,038 | 0 | 0 | 16 of 16 | none read twice |
| Two, random | 4,000 | 0 | 0 | 120 of 120 | 0 of 200 |
| Three, all the rest | 10,387 | 0 | 2 | 312 of 312 | 0 of 533 |
| **All** | **15,425** | **0** | **2** | **448 of 448** (99.2% to 100%) | **0 of 733** |

- **This is a count, not an estimate.** With all but three values read, no sampling error is left. The count is only as good as the reading.
- **Two values are unsettled.** Each has one blotted digit that no reader could read, not even in a larger crop. By the rule they count as unsettled, not as right. Our values for them rest
  on the printed sums, not on a reading: both rows and both columns add up with them, and four other tables print the same total for one of the two.
- **Three values were not read.** They stand right above rows of a set-aside department that could not be painted out.
- **The main limit: all readers are of one model family** (Claude), and so are earlier readers. A number that all of them misread as we did is counted here as right, and this check cannot
  measure how often that happens. "None found" is not "none there".

## How rounds two and three were read

- **Rules:** [RULE-2.md](RULE-2.md) and [RULE-3.md](RULE-3.md), each committed on the author's computer before any cell of its round was read; the readings were committed before they were compared. The public history
  does not show that order.
- **Readers:** 36 Claude agents, 10 and 26, each with four batches of 108 slots, saw only a page of instructions and their sheets. Three more read the crops that were cut again. A script went through the tool logs of all 39: none opened anything
  but its instructions, its sheets and its own answers. The instructions said nothing of planted errors or of cells read twice.
- **`?` answers:** 13 slots in round two and 56 in round three were cut again, larger, for a new reader. In seven of the 13, two rows showed, and the reader took the one nearest the middle; name and number were ours in all seven. Ten
  of the 56 stayed `?`.
- **Thirteen cells of round three did not agree at first.** None showed a wrong published value; two stay unsettled:

| Cells | What happened | Settled by |
|---|---|---|
| 9 | **Our cutting script put the brackets in the wrong place:** on or beside a neighbouring column (7), or over two rows (2) | Cut again with the brackets placed from the rest of the table, mixed with 13 cells that agreed; a new reader read our value in all 9 |
| 2 | The number was ours at once. The printed name stands twice in a row in our file, so the script took it for another row | The new reader read the same name and number |
| 2 | One digit is blotted | Not settled; the sums agree |

- **The bracket errors are ours, not the readers'.** The boxes of the index sit too far to one side in some rows of tables B3 and D3, and are twice as high as a row in others. In some other slots a wrong
  place may have gone unseen only because the reader chose the right number.
- **Round two alone,** compared first as its rule says, bounded the wrong values at 11 of 15,428 (95%, exact hypergeometric). Round three replaces that bound with the count.
  By itself, without round one, it bounds them at 12 of the 14,390 values it drew from. Of its 200 cells read twice none differed, so at most 1.8% would (95%, exact). By stratum: `summary2.json` (added 2026-12-31).
- **One answer was changed by hand:** a reader had turned a `?` into a number without opening the sheet again. It went back to `?`.
- **The same Claude agent** wrote the two rules and the scripts, compared the readings and gave the verdicts. The coordinating Claude session counted round two again and found the same.

# Round one

A random sample of the scanned report, read again blind. Rule: [RULE.md](RULE.md), commit 7fd8ecc7 on the author's computer, made before any cell was read; the readings
were committed (0684fbc7) before the script that compares them ran. The public copies of the rule, its amendments and the readings were made on 2026-12-29. The public
history was condensed, so it cannot show that order ([why](../../../CHANGELOG.md#2026-12-27-about-this-days-history)). It changes no published value.

## Answer of round one

**No error was found in 1,038 cells.** At most about 0.9% of the 15,428 municipal values used for the 18 development departments could be wrong (95%).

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
  **Added 2026-12-30:** [a later check](../misread-stress/README.md) planted 135 realistic errors and computed the findings again. The four it tested survive; the urban share's interval to quote, which ends at −0.01, is not settled.
- **After round one only:** zero found is not zero errors. In the first stratum an error must also hide from both a column and a row sum, which no error found so far has done;
  that makes the true share likely lower than the bound, but this sample does not measure it.

## Earlier emigration, the input of the baseline (added 2026-12-29)

Table 16 gives one share per department, not per municipality. All of it was read for the 18 development departments, blind, under Amendment 2 (commit 8b35d1de; readings
committed in 87419628 before they were compared, a commit that is only on the author's computer). The rows of the 4 set-aside departments were cut out by script and never shown.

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

## Round four: the published values the study does not use

**44,431 of 45,146 values were read again (2026-12-30 and 31). None was found wrong; 8 have a digit that nobody could read.**

| Wave | Cells read | Found wrong | Unsettled | Planted errors caught | Cells read twice that differ |
|---|---|---|---|---|---|
| 1 | 10,000 | 0 | 2 | 300 of 300 | 1 of 500 |
| 2 | 10,000 | 0 | 3 | 300 of 300 | 1 of 500 |
| 3 | 10,000 | 0 | 0 | 300 of 300 | 0 of 500 |
| 4 | 10,000 | 0 | 2 | 300 of 300 | 0 of 500 |
| 5 | 4,431 | 0 | 1 | 135 of 135 | 0 of 294 |
| **All** | **44,431** | **0** | **8** | **1,335 of 1,335** (99.7% to 100%) | **2 of 2,294** |

- **Among the 44,431 values read, how many could be wrong: at most 8, if every number that the readers read as ours is right.** That is an assumption, not a result. No sampling error is left for them, so
  [RULE-4.md](RULE-4.md) gives no interval. The 715 values that this round did not read are outside this.
- **What would break the assumption:** all readers are of one model family (Claude), like earlier readers of this report. A mistake that they share with us would not show, and this check cannot measure how often that happens.
- **No person has checked these readings.**
- **What the values are used for:** no model of emigration uses them, so no finding rests on them. They are published, and they are used to read the scan: 29,328 were training labels of the project's own reader network, 2,772 its
  validation cells, and 4,046 are in the list on which the reading systems were tried. A wrong value there could change a reader's score, not a finding.
- **The two pairs that differ** are our number in one reading and a `?` in the other. No reading gave a number different from ours.

### The eight unsettled values

They count as unsettled, not as right, and stay as published. The printed sums fit our value in all eight; in one, only one sum can be checked.

| Value | Print | Sums |
|---|---|---|
| D1, Tucurú, occupied dwellings | two digits blurred | its parts, the printed total and the column add up |
| D4, Santa Bárbara (Huehuetenango), straw or palm roof | one digit blurred | row and column add up; D2, D3 and D5 print the same total |
| B3, Santa Catarina Ixtahuacán, own toilet with septic tank | one digit blotted | row and column add up |
| C2, San Martín Sacatepéquez, rubbish buried | one digit blurred | row and column add up |
| C2, Concepción (Sololá), rubbish buried | two digits blotted | row and column add up, but **our value was set from the row**: earlier readers had read another number. In the test list |
| D4, Panajachel, tile roof | one digit blotted | row and column add up; D2, D3 and D5 print the same total. **Our value was set from the row** here too. In the test list |
| A9, Palencia, craft workers | one digit blurred | row and column add up |
| C1, San Manuel Chaparrón, households with blindness | one digit blotted | only the column can be checked, and it adds up: this table has no row sum |

### What was not read

- **715 published values:** 682 in blocks the page script could not parse (449 of table A3 on page 89, 153 of B3 on page 180, 80 of C2 on page 204), 27 taken from a screenshot, and 6 right above rows of a set-aside department that could
  not be painted out. `left_out4.csv` lists them, with 74 cells that have no published value.
- With rounds one to three, 59,856 of the 60,574 published municipal values of the 18 departments had been read again by then.
- **Round five read 700 of the 715 later** ([below](#round-five-the-values-that-had-no-box)). 15 stay unread.

### How it was read

- **Rule first:** RULE-4 was committed on the author's computer before any cell of this round was read; each wave's readings were committed before they were compared. The public history does not show that order. Two dated amendments
  correct what the rule says of the values' use; the second was written with the results known.
- **Readers:** 112 Claude agents, each with three or four batches of 108 slots, and 8 more for crops cut again. A script went through the tool logs of all 120: none opened anything but its instructions, its own sheets and answers, the form
  check, and small scripts of its own to write the answers.
- **`?` answers:** 99 slots. A new reader read 85 of them in a larger crop. The other 14, one cell each, went to a last reader, mixed with as many cells that agreed: 6 were read as our value, 8 stayed `?`.
- **The brackets** were placed by a new script (`place.py`) from the whole table, because round three's had failed. It was tried on crops first (RULE-4.md, section 3).
- **Nine columns in no row sum:** all 2,376 of their values in this round were read. One is unsettled (table C1 above).
- The same Claude agent wrote the rule and the scripts, compared the readings and gave the verdicts.

## Round five: the values that had no box

**700 of the 715 values that round four left out were read (2026-12-31). None was found wrong; 95 stay unsettled, all on one blurred page.** Rule: [RULE-5.md](RULE-5.md). [Round seven](#round-seven-the-part-of-page-89-that-opens-sharp) has since confirmed 50 of the 95.

| Table and page | Cells | Two readers gave our number | Found wrong | Unsettled |
|---|---|---|---|---|
| A3, page 89 | 476 | 381 | 0 | 95 |
| B3, page 180 | 144 | 144 | 0 | 0 |
| C2, page 204 | 80 | 80 | 0 | 0 |
| **All** | **700** | **605** | **0** | **95** |

- **No reader ever wrote a number other than ours:** 1,485 numbers over the first and the larger crops. The rest of the answers were `?`.
- **The 95 are not confirmed.** Page 89 is blurred, and 6, 8 and 5 look alike there. In 41 of the 95 one reader read our number and no other could; in 54 nobody gave a number. Our values fit the printed column totals in all 95,
  and the row in the 47 where a row can be added. But the values were once accepted because their columns add up, so this is not a second proof.
- **Sums from the blind readings alone:** 20 could be made, 16 rows of B3 and 4 of A3. All 20 add up. The rule hoped for 40; the other 20 rows of A3 have an unsettled cell.
- **Page 89 apart, as the rule asked** (added 2027-01-01): 240 of its 952 first answers were `?`, none was a number other than ours, and in 66 of its 476 cells one reader gave a number and the other a `?`. On the other two pages 1 of 448 first answers was `?`, in one of 224 cells.
- **No record of a look:** the rule also asked its author to look at the larger crop of each of the 95. Nothing here shows that it was done, and no verdict rests on it (added 2027-01-01).
- **Planted errors:** 112 of 112 caught (96.8% to 100%). They come from sharper pages, so they say almost nothing about page 89.

**What stays unread: 15 values** (`left_out5.csv`). They are in the two rows right above a set-aside department, which were kept closed in every round.

**How it was read**

- **Page 89 opens after all.** The program that draws the pages gives it blank, and our values came from screenshots. ffmpeg's JPEG 2000 decoder opens it from the same PDF. It warns that the end of the image does not match, so some
  sharpness may be lost there; the whole table shows.
- **Places set by hand** on the three pages, drawn and looked at, all 700. Set-aside rows were found by the names alone and painted white first.
- **Every cell was read by two of three new Claude agents,** who did not know of the double reading or the planted errors. 241 of 1,400 first answers were `?`; 482 slots were then read in a larger crop, half of them cells without a doubt.
  The rule, both amendments and all answers were committed on the author's computer before the comparison. The public history does not show that order.
- **Amendment 2** gave a second larger look to the 87 cells that both readers had marked `?`. It was written after the first answers, with no published value opened.
- **Not quite blind to themselves:** one reader said that it still remembered some slots from its first batches when it read the larger crops. A cell still needs the same number from two different readers.
- A look through the tool logs of the three: they opened their instructions, their own sheets and answers, and two small scripts of their own.
- **Same limit as before:** all readers, and the author, are of one model family, and no person has checked the readings.
- 74 cells of page 89 have no published value. They were not read here; [round six](#round-six-the-74-cells-that-were-never-published) read them.

## Round six: the 74 cells that were never published

**14 of the 74 cells can be proposed (2026-12-31). The other 60 stay empty.** Nothing was added to the published tables: the proposals are in [`proposals6.csv`](proposals6.csv), and the study's author decides. Rule: [RULE-6.md](RULE-6.md).

| What the rule says | Cells |
|---|---|
| **Proposed:** both readers agree, and the row adds up to its printed total | **14** |
| Both readers agree, but no printed total could be made | 31 |
| Both readers agree, but the row does not add up | 2 |
| The two readers do not agree on a number | 27 |
| **All** | **74** |

- **The 14 are five whole rows:** Morales (Izabal), Gualán and Cabañas (Zacapa), Chiquimula and Olopa (Chiquimula). The row total comes from another table, D1, on a sharp page. No reader knew of it.
- **No column could be added:** each of the eight has at least one cell that the readers did not agree on. So each proposal rests on one printed total, not two. Two misreads that cancel in a row would pass.
- **10 of the 14 share their row** with a cell of another column that round five left unsettled. Those rows add up with our published values for them.
- **Agreement alone is not proof.** Six rows could be added and one of them, Estanzuela, breaks: a number that both readers gave, or a published one beside it, is wrong there. So the 31 without a total are not proposed.
  The table keeps what each reader read.
- **No model input is concerned.** Table A3 feeds no model of the study (D-08), and no finding changes.

**How good the reading was on this page**

- **Controls:** 74 published cells of the same rows and the same blur were mixed in. The readers agreed on 57 of them, and all 57 are our published numbers.
- **Planted errors:** one digit of each control was changed on our side to one that looks like it. 57 were caught, none was missed, and 17 were not tested, because the readers did not agree on a number.
- One of the eight control columns could be added up; it does.
- **Computed after:** the 14 numbers are the ones that the study's author once read by hand. That reading had been set aside because the columns did not add up. It played no part in the acceptance.

**Why the page is blurred.** The page is stored in four tiles. For the first one, the finest part in the PDF is 65,536 zero bytes: the sharpness is not in the file, and no program can bring it back. All 74 cells are in that tile.
A better copy of the page from the publisher would settle them.

**The other three tiles are sharp.** Round five read them blurred, because its decoder stopped at the empty part. `sample6.py whole` opens them. 50 of the 95 cells that round five left unsettled lie wholly in the sharp part and can be read again: [round seven](#round-seven-the-part-of-page-89-that-opens-sharp).

**How it was read.** Two new Claude agents, each alone, read all 148 cells from larger crops, and then saw again their own `?` cells with as many others. 86 of 296 first answers were `?`, and 77 of 172 second ones. The rule and all answers were
committed on the author's computer before the comparison; the public history does not show that order. The tool logs show that each opened only its instructions and its own sheets.

**Limits.** One model family, and no person has checked this round. The agent that wrote the rule had seen a small picture of the page; it read no slot.

## Round seven: the part of page 89 that opens sharp

**All 50 cells that could be read again are confirmed (2026-12-31).** None looks wrong, none stays unsettled. Of the 95 that round five left open, 45 remain: their sharpness is not in the file. Rule: [RULE-7.md](RULE-7.md).

| Outcome | Cells |
|---|---|
| **Confirmed:** both readers read our number, and the row adds up to the printed total of table D1 | **41** |
| **Confirmed:** both readers read our number, and only the column could be added up | **9** |
| Looks wrong | 0 |
| Unsettled | 0 |
| **All** | **50** |

- **The 9 rest on the weaker sum:** our values were once accepted because those columns add up. Their rows hold cells that have no published value.
- **Controls and planted errors:** 50 settled cells of the same three tiles were mixed in, and both readers read our number in all 50. One digit of each was changed on our side: 50 of 50 caught.
- **No `?`** in 200 answers, so there was no second look.

**Leaving out the empty part did not alter the sharp tiles** (`tiles7.json`, run before the rule was committed)

- The 18 parts of the other three tiles are the same, byte for byte.
- At half size, where the empty part plays no role, the three tiles are the same before and after, pixel for pixel.
- ffmpeg's decoder and OpenJPEG give the same full-size picture, to 1 grey level of 255.
- Page 88 has no fault. With the same part taken out of it, its other three tiles do not change by one pixel.

**Limits.** One model family, and no person has checked the readings. Two new Claude agents read, with no knowledge of round five; their tool logs show only their instructions, sheets and answers. The controls are cells that could be read even when blurred, so they are a little easier.

## Not covered

- The 4 set-aside departments, the averages, and the 15 values that round five left out. Of the nine misread cells of C2, six are corrected since and three are still published (D-44).
- Errors in the report itself: this compares our values with the print.

## Limits

- **Round one had one reader, of the same family as earlier readers** (Claude Opus 5.6). A worn digit that all of them misread the same way would not show.
- **The reader knew that errors were planted,** and had read the list of the six C2 cells and their values in the project's pages. The slots carried no table or
  place in the order, but the test of 16 is easier than a fully blind one.
- **Two pages were seen whole in part.** 24 cells had no box and were measured on the page (RULE.md, Amendment 1).
- The interval treats the strata as endless, which makes it slightly wide.

## Methods

Stratified simple random sampling without replacement (Python `random.sample`, seed 20261228); exact two-sided binomial intervals (Clopper-Pearson, `scipy.stats.beta`); for all
inputs, both sampled bounds at 97.5% (Bonferroni), times their cells; names matched with `difflib.SequenceMatcher`.

**Rounds two and three:** simple random order without replacement (Python `random`, seeds 20261230 and 20261231); exact hypergeometric bound over the finite strata; exact binomial intervals
(Clopper-Pearson) for planted errors and pairs; for the crops cut again, the row's place from a least-squares plane through the boxes and the column's from a median.

## Files

`sample.py` draws the sample and cuts the sheets (it needs the PDF, SHA-256 `5ecb14a4`). `sample.csv`: slot, cell, stratum, page, box. `readings.tsv`: the
name and number read. `compare.py` writes `cells.csv` (reading beside our value) and `summary.json`. `tests/test_reread_check.py` recomputes the table.
`table16.py` does the same for table 16 (`table16_sample.csv`, `table16_readings.tsv`, `table16_summary.json`): seed 20261229, the study's own baseline (binomial GLM, one department left out).
Rounds two and three: `sample2.py`, `sample3.py` (draw and cut), `check_batch.py` (the form of a reader's file), `compare2.py`, `compare3.py`; for each round N its `sampleN.csv`, `readingsN/` and
`summaryN.json`; `cells3.csv` (each reading of round three beside our value); `left_out3.csv` (the three not read), `verdicts3.csv` (the 13 cells, with the reason), `readings3/settled.tsv` (the last reader). `tests/test_reread2_check.py` recomputes the table above.
Round four: `place.py` (finds numbers and names), `sample4.py`, `compare4.py`, `sample4.csv.gz`, `left_out4.csv`, `readings4/` (`again_N.tsv`: second looks; `settled_N.tsv`: last looks), `verdicts4.csv` (14 cells, with the reason),
`summary4.json`, which `compare4.py results 5` writes: 5 is the last wave, and a smaller number writes a partial count over the file. `tests/test_reread4_check.py` recomputes its table.
Round five: `sample5.py` (places, order and sheets), `compare5.py`, `boxes5.csv` (the places), `sample5.csv`, `again5.csv` (larger crops), `left_out5.csv`, `readings5/`, `verdicts5.csv` (the 95, with their sums), `summary5.json`.
`tests/test_reread5_check.py` recomputes its table.
Round six: `sample6.py` (order, sheets, and page 89 without its empty part), `compare6.py`, `boxes6.csv`, `sample6.csv`, `again6.csv` (second looks), `readings6/`, `proposals6.csv` (all 74, with the evidence), `summary6.json`.
`tests/test_reread6_check.py` recomputes its table.
Round seven: `sample7.py` (checks of the picture, order and sheets), `compare7.py`, `tiles7.json`, `sample7.csv`, `again7.csv` (empty: no second look), `readings7/`, `cells7.csv`, `summary7.json`. `tests/test_reread7_check.py` recomputes its table.
