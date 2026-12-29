# Rule: a blind re-read of the nine 2002 columns that no row total checks (D-42)

Written 2026-12-26, before any cell was read again. Not in the approved plan of `docs/plans/REVIEW-FIXES.md`: Hugo asked for
the night's work to go on, and this collects evidence only. **It changes no published value.**

**Why.** Nine count columns belong to no row sum: `cuarto_exclusivo_cocinar` (B4), the six of C1 and the two
`actividad_economica_*` of C2. Their columns add up to the department, but two misreads that cancel would still pass.

**Already known when this was written.** Six cells of C2 look swapped (listed in `data/ine2002/README.md`). On the 727 cells
the study's network read outside its training pages, its three seeds all differ from us on 10, and at least one seed on
20. The network is no fair check for the other cells, because most were in its training pages.

1. **What is read:** every cell of the nine columns that has a box in `data/cells/index.jsonl`: 2,947 of 2,979. The 32
   without a box are listed as not read.
2. **First pass:** all the cells, cut from the PDF at scale 8, 30 to a sheet, in random order (seed 20261226), read by
   fresh Claude contexts. A reader sees numbered crops only: no table, row, column, value of ours or other reading.
3. **Second pass:** other fresh contexts read, in a new random order, every cell where the first pass differs from us, the
   six cells above, and 150 control cells drawn from those where the first pass agrees (same seed).
4. **Likely misread:** both passes give the same number and it is not ours.
   - **Supported by the column** when the likely misreads of one column and department, taken together, leave its total
     unchanged.
   - **Against the column** when they do not.
5. **Unsettled:** the first pass differs from us, and the second gives our number, a third number or no reading.
6. **Control:** if the second pass differs from us on more than 3 of the 150 control cells, its sheets are looked at before
   anything is reported.
7. **What is reported:** the number in each group, each likely misread with both numbers, and the share of the cells read
   that are likely misreads with its 95% Wilson interval. The six known cells are counted apart, because they were
   chosen after looking.
8. **Limits, said beside the result:** both passes are the same model family, so they can share a mistake. A cell that both
   we and the first pass misread the same way is not found.
9. **A reader's log** must show that it opened only its own sheets (`scripts/blind_log_check.py`). A sheet that fails is
   read again by a fresh context.
10. **What happens next is Hugo's decision.** No model reads these columns, so no result depends on it.

## Amendment 1 — 2026-12-26, during the run

**What happened.** Both passes were read and scored. The second pass gave no reading on 4 of the 150 control cells, over
the limit of 3, so its sheets were looked at (point 6). In 25 of the 26 control or unsettled cells the crop had cut off part
of a digit; the other has a dirt mark on the scan. No control cell was read as a different number.
**Change.** Those 26 cells are cut again. A crop gets wider on a side only where ink touches that side's edge: by 0.018 of
the page's width on the left, 0.006 on the right. Two fresh readers read them blind, each in a new order (passes `third` and `fourth`), and
their readings replace the first and second for these cells. Everything else stays, the control limit included.
**Disclosed.** The results were seen before this was written, and the wider crops were looked at: they appear to show our
published numbers. The change can't create a likely misread from a cut digit; it can only settle cells. The counts before
the amendment are reported beside the final ones.

## Amendment 2 — 2026-12-26, after results

**What happened.** Amendment 1 said its change "can't create a likely misread from a cut digit". That was wrong. In C1, Alta
Verapaz, row 0, the ink at the edge was too faint for the widening test, so the new crop still cut off the first digit.
Both readers read ",324" as 324, and we publish 2,324.
**Change.** None to any rule or count. The cell stays in the count as a likely misread against its column, and the report
says it is a cut crop.
**Disclosed.** Written after seeing the result.
**Re-scored.** Nothing changes, so nothing is scored again.

## Amendment 3 — 2026-12-26, after results

**What happened.** A cold review found that the 32 cells listed as not read are printed and legible. They have no box because
an earlier step of ours failed to find their rows. All are in C2, the table with every misread found. It also found that the scorer
turned a visibly cut ",324" into 324.
**Change.** The 32 cells get boxes from an even grid measured on page 204, and the Alta Verapaz cell is cut 0.018 of the page's
width wider on the left. Two fresh readers read the 33 cells blind (passes `fifth` and `sixth`), under points 4 and 5. For
these cells their readings are the first and second. They are not controls.
**Disclosed.** All earlier results were seen, and page 204 was looked at to measure the grid; its cells were not compared with our
values. Every cell is read whatever it shows, so nothing is picked. The counts at each stage are reported.
**Re-scored.** All cells of the nine columns, in `reports/extraction/unchecked/`.

## Note — 2026-12-26: what happened next (point 10)

Not a change to this rule. Amendment 1 of `docs/rule-row-totals.md` says when a cell of these columns may be corrected. Six of the
nine likely misreads meet it. `scripts/unchecked_score.py` now undoes those corrections before scoring, so it still
compares the readings with the values that were published when the cells were read, and gives the same files.
