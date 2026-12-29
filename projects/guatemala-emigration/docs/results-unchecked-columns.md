# Results: the nine 2002 columns that no row total checks (D-42)

Rule: `docs/rule-unchecked-columns.md`, first commit `1bda650`, pushed before any cell was read; three amendments, all after the
first readings were seen. Data: `reports/extraction/unchecked/`. **Six of the nine cells are corrected since (last section).**

**Nine cells of C2 look misread: the six already suspected and three new ones.** In each department the misreads cancel, so
the column still adds up to its printed total. That is why the first check could not see them.

| Department | Column | Row | Published | Both readers |
|---|---|---|---|---|
| Suchitepéquez (new) | `actividad_economica_rural` | 11 | 0 | 1 |
| Suchitepéquez (new) | `actividad_economica_rural` | 18 | 15 | 6 |
| Suchitepéquez (new) | `actividad_economica_rural` | 19 | 0 | 8 |
| Chimaltenango | `actividad_economica_rural` | 7 | 9 | 6 |
| Chimaltenango | `actividad_economica_rural` | 12 | 1 | 4 |
| Santa Rosa | `actividad_economica_rural` | 5 | 6 | 9 |
| Santa Rosa | `actividad_economica_rural` | 6 | 9 | 6 |
| Jutiapa | `actividad_economica_urbana` | 12 | 9 | 6 |
| Jutiapa | `actividad_economica_urbana` | 15 | 6 | 9 |

**The counts.** All 2,979 cells of the nine columns were read.
- **In all, 9 of the 2,979 cells look misread (0.30%):** the six already known and three new ones.
- **Likely misreads by the rule:** 3 of 2,973 cells, 0.10% (95% interval 0.03% to 0.30%), leaving out the six known ones.
  They are the three new cells above.
- **Where they sit:** all nine are in C2, which holds 662 of the cells. The other 2,317 cells, in B4 and C1, have none.
- **Unsettled:** 1 cell (C2, San Marcos, row 11), where a dirt mark covers part of the digit. One reader gave our 9.
- **Controls:** 0 of 150 differ, after the 4 misses described below were read again.

**What the amendments changed.** Some of our crops cut off a digit, and 32 cells had no crop because an earlier step of ours had
missed their rows. Both were fixed and those cells read again.

| Stage | Cells read | Likely misreads (new) | Unsettled | Control misses (limit 3) |
|---|---|---|---|---|
| As the rule was written | 2,947 | 3 | 22 | 4 |
| After Amendment 1 (26 cells cut again) | 2,947 | 4, one of them a cut digit | 1 | 0 |
| After Amendment 3 (32 unread cells and the cut one) | 2,979 | 3 | 1 | 0 |

**Limits.** All readers are the same model family, so they can share a mistake. A cell that both we and the first reader
misread the same way is not found. With 0 of 150 controls differing, up to 2.5% of the cells where the first reader agreed
with us could still differ on a second reading (95% Wilson bound), so 0.10% is a floor.

**What depends on these cells.** No model of the study uses these columns. One of the nine, Jutiapa row 15, was scored in the
reader evaluation against our value, which looks wrong; no verdict there changes (`docs/results-extraction.md`, correction to
the answer key).

## Correction of six cells (2026-12-26, after results)

"Published" above means the value when the cells were read. The six cells of Chimaltenango, Santa Rosa and Jutiapa are now
corrected under Amendment 1 of `docs/rule-row-totals.md` (D-44): the two blind readers and all three seeds of the reader
network agree on them. **The three of Suchitepéquez are not:** the network trained on their page, so only the two blind
readers, both of one model family, back them. Old and new values: `data/ine2002/correcciones_columnas_2002.csv`. The counts above stand.

A later re-read (`docs/checks/reread/`) gave the corrected value for all six. It adds little: the reader is of the same family as the two blind ones and had
read the list of these cells.
