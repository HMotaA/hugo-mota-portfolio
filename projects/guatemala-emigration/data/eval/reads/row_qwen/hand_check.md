# Hand check: row_qwen (T-111), 2026-12-18, before scoring

Criteria from the run plan, written before the run. Rows whose reply has a different count of numbers than the row
has cells: 205 of 2,355 (8.7%), listed in `flags_to_check.csv` with the difference. Ten of them, drawn with
`numpy.random.default_rng(20261219)` from the 205 sorted by row key, were looked at by eye (the strip image and the
reply length; no value was compared with a truth).

| # | Row | Cells | Numbers in reply | Output tokens | Cause |
|---|---|---|---|---|---|
| 0 | A1, p.73, Chiquimula, row 5 | 11 | 0 | 400 | empty reply at the token cap; strip whole |
| 1 | A4, p.93, Escuintla, row 0 | 13 | 12 | 400 | reply cut at the token cap |
| 2 | A7, p.121, Zacapa, row 7 | 12 | 0 | 400 | empty reply at the token cap |
| 3 | B1, p.165, Sololá, row 10 | 6 | 0 | 400 | empty reply at the token cap |
| 4 | B3, p.181, Santa Rosa, row 5 | 13 | 0 | 400 | empty reply at the token cap |
| 5 | B3, p.181, Sololá, row 10 | 13 | 0 | 400 | empty reply at the token cap |
| 6 | B3, p.185, Jalapa, row 1 | 13 | 3 | 400 | reply cut at the token cap; strip whole |
| 7 | B3, p.185, Jutiapa, row 12 | 13 | 6 | 400 | reply cut at the token cap |
| 8 | B3, p.185, Zacapa, row 7 | 13 | 0 | 400 | empty reply at the token cap |
| 9 | D1, p.216, Alta Verapaz, row 8 | 14 | 0 | 400 | empty reply at the token cap |

Over all 205: 203 used the full 400 output tokens (168 empty, 35 cut short). No cut strip, merged number or missed
column was seen. Cause: the 400-token cap the plan copied from the single-cell reader is too small for this model on
a whole row. Valid share 6,250 / 6,891 = 90.7%, under the plan's 95% bar: row_qwen is reported as failed, and its
partial score is shown only beside that statement.
