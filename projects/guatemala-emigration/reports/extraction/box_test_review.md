# T-102 box test: hand review of every box that was not "right"

Run: `scripts/m1_box_test.py`, seed 20261216, 500 of 74,393 confirmed cells with a box on a rendered page
(2026-12-16). Machine verdicts: 419 right, 80 no number, 1 wrong, 0 one row off. Claude looked at each of the 81
other boxes drawn on its page (contact sheet kept outside the repo), against the published value:

| Hand verdict | Cells | Meaning |
|---|---|---|
| Box right, OCR missed or misread the number | 75 | The printed value sits inside the box; Vision did not read it (mostly 0 to 9) or misread it (`D1|Alta Verapaz|11|11`: 25 read as 8888852) |
| Right row and column, number clipped at the right edge | 6 | A wide fallback box (v3 found no ink run for a thin digit) ends at the column edge + 0.001; the digit runs past it |
| Wrong row or column | 0 | |

Wrong boxes: 0 of 500 (stop rule: over 2%). Clipped: 6 of 500 (1.2%); all are fallback boxes, 9 of
which appear in the sample. Consequence for T-104: a crop extends 0.004 page widths right of its box (the margin
`tilt_boxes_v2` used), so a fallback box does not cut its digit.

Clipped cells:

- `A5|Jutiapa|9|11` (value 3)
- `B3|Jutiapa|10|8` (value 5)
- `B3|Sololá|17|8` (value 1)
- `D1|Sololá|13|12` (value 38)
- `D3|Huehuetenango|19|8` (value 102)
- `D3|Sololá|17|7` (value 6)
