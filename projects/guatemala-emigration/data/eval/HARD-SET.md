# Hard set (M1 T-105)

Built by `src/eval_sets.py` (judge-written) from Hugo's typed answers in `extraction/records/manual_read*`; rows in
`data/eval/hard_set.jsonl`, every read left out in `data/eval/hard_set_excluded.jsonl` with its reason. **Truth is
Hugo's typed answer**, not the published value. The key's column index is mapped to the variable name by the
department CSV header of its table (tested in `tests/test_eval_sets.py`).

## Count: 209 cells

| Step | Reads | Left |
|---|---|---|
| Typed answers: round 1 (`manual_read`, M01-M23) 23, round 2 (`manual_read2`, H001-H217) 217, round 3 (`manual_read3`, D01-D39) 39 | 279 | 279 |
| Decoys (round 2: 20, round 3: 10) | -30 | 249 |
| Round 2 reads of D1 column 4 (Retalhuleu, Suchitepéquez): their boxes showed the wrong column (`manual_read2/d1_column4_box_bug.png`); round 3 re-read the same 29 cells re-boxed | -29 | 220 |
| The "no cuenta" cell (`C2\|Sacatepéquez\|4\|actividad_economica_rural`: Hugo re-read 0 knowing the other readers' 0) | -1 | 219 |
| Cells read twice where Hugo's answers disagree: truth ambiguous, both reads out (3 cells) | -6 | 213 |
| Earlier read of a cell read again with the same answer (the later read is kept) | -4 | 209 |

By round of the kept read: round 1 15, round 2 165, round 3 29. Strata: page 89 102,
other pages 107; page 89 is reported as its own stratum only. No answer carries Hugo's "?" (unsure) mark.

## Against the 333 `estado` rows that mention Hugo

The published label marks every cell of a column his reads closed, not only the cells he typed: of the 333
labelled cells, 63 are in the hard set, 267 were never typed by him (the rest of their columns), 1 is the "no
cuenta" cell, 1 was used as a decoy and 1 is a cell where his two answers disagree. The other 146 hard-set cells
carry another label: 72 `dudoso` (page 89, no accepted value), 71 `verificado A1` (two readers + sum, his answer
among the evidence) and 3 `verificado A4`.

## Where Hugo disagreed with himself (left out)

| Cell | Answers (round 1, round 2) |
|---|---|
| `A3\|Izabal\|0\|yerno_nuera` | [1103, 1903] |
| `A3\|Izabal\|4\|hijo_hijastro` | [29659, 29650] |
| `A3\|Zacapa\|9\|jefe_hogar` | [1684, 1634] |

All three are on page 89, the hardest page; it says the truth there is itself uncertain at the level of a digit.

## Where the truth differs from the published value

75 cells. In 72 the published value is empty (`dudoso`, page 89): Hugo's answer is the only reading
kept as truth. In 3 the published value is another number; both are kept and counted:

| Cell | Hugo | Published | Published status |
|---|---|---|---|
| `A3\|Jalapa\|1\|hijo_hijastro` | 24051 | 24091 | verificado A4: identidad de fila + suma de columna (página 89, captura; valor de la identidad de fila; los lectores leyeron otro) |
| `C2\|Sololá\|7\|la_entierran` | 118 | 113 | verificado A4: identidad de fila + suma de columna (valor de la identidad de fila; los lectores leyeron otro) |
| `D4\|Sololá\|9\|teja` | 66 | 56 | verificado A4: identidad de fila + suma de columna (valor de la identidad de fila; los lectores leyeron otro) |

## Open for T-107 and T-108

The 102 page-89 cells have no box on the rendered page (they were read from screenshots): their crops come from the
page-89 screenshots and boxes in `extraction/records/page89/`. The 107 other cells all have a page box.
