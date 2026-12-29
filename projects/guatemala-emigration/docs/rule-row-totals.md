# Rule: the 15 rows of 2002 that miss their printed total (F23, F32)

Written 2026-12-25, before any cell was read again. Approved approach: `docs/plans/REVIEW-FIXES.md`, part B.

**Already known when this was written:** the size of each row's gap, that every column adds up, and that in Cuadro A5,
Retalhuleu, rows 2 and 4, the "has to work" cells look like 9 and 9 on the scans. Decision D-17 (2026-12-08) had already listed 11 of the 15 rows, kept
them, and said that fixing them needed a re-read.

1. **What is read:** every cell of the 15 rows, printed totals included, and of 15 control rows from the same tables and
   departments (seed 20261225). 396 cells, cut from the PDF at scale 8 by `scripts/row_sheets.py`.
2. **Who reads:** two separate readers (fresh Claude contexts). Each gets the cells one by one, in its own random order,
   with no table, row or column name and none of our values. They can't add up a row. Both are the same model family, so
   they are not fully independent: their agreement alone changes nothing.
3. **When a value changes:** all three hold. Both readers give the same value, it differs from ours, and with it the row adds
   up to its printed total.
4. **Columns:** after the changes, each column must still add up to its department. If it does not, none of that column's
   changes are made and its cells are marked doubtful.
5. **INE's own error:** both readers confirm every one of our values in the row and it still misses its total. The values
   stay and the row is listed as printed that way.
6. **Anything else** (the readers disagree, or the row still misses its total): the cells in question are marked doubtful.
7. **Control rows:** if a reader misreads more than 2 of the control cells against our values, that reader's sheets are
   looked at before anything changes.
8. **Model inputs:** if a value used by a model changes, work stops and Hugo gets the size of the change before any rerun.

## Amendment 1 — 2026-12-26, after results (in force only once Hugo approves the change)

**What happened.** Point 3 asks for a printed row total. Nine count columns belong to none, so under this rule a misread
there can never be corrected. A blind re-read (`docs/rule-unchecked-columns.md`) found nine likely misreads in two of them,
both in C2.
**Change.** For a column that belongs to no row total, a value changes when all four hold: (a) two blind readers give the same
value and it differs from ours; (b) the changes of that column and department cancel, so it still meets its printed total;
(c) all three seeds of the study's reader network, a different kind of reader, give that value too; (d) the page was not
one the network trained on. Points 1 to 8 stay as they are for every other column.
**Why (c).** Point 2 says the agreement of two readers of one model family changes nothing alone.
**Effect.** Six of the nine cells pass: Chimaltenango rows 7 and 12, Santa Rosa rows 5 and 6, Jutiapa rows 12 and 15. The three in
Suchitepéquez do not. Their page (206) was a training page, so the network has no reading of them, and only one family of
readers has seen them. They stay as published and are listed as doubtful.
**Disclosed.** Every reading had been seen when this was written, and conditions (c) and (d) were chosen knowing which cells pass.
The six were first noticed because the network differed from us, so its agreement is not a fresh confirmation; the blind
readers are. The simple SVM baseline gives the new value in four of the six and a third number in the two of Santa Rosa. Claude
Code also looked at the nine crops, knowing the values: all nine look like the new ones.

**Note, 2026-12-29:** Hugo approved this amendment. It is in force since that day (`docs/data-decisions.md` D-44).
