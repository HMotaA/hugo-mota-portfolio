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
