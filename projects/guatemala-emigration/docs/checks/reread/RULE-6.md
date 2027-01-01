# Rule, round six: the 74 cells of page 89 that have no published value

Written 2026-12-31, before any reader opened a slot. Committed on the author's computer, not pushed. **It changes no published table.** What it accepts goes into a separate table of proposals, `proposals6.csv`.

**What was known when this was written**

- Rounds one to five: none of our values found wrong. On page 89, 95 of 476 stayed unsettled.
- The 74 cells were read before, by programs, by a Claude agent and by the study's author by hand (`data/ine2002/municipios_celdas_dudosas.jsonl`), and no set of readings made the columns add up. The writer of this rule saw the first lines of
  that file and, while checking places, a small picture of the whole page with its numbers, and two sheets of slots to check the cutting. The writer, a Claude agent, added nothing up and reads no slot.

## 1. What is read

- **74 cells of table A3, eight columns:** Izabal (`hijo_hijastro`, `nieto`; 5 rows), Zacapa (`jefe_hogar`, `nieto`; 10 rows), Chiquimula (`jefe_hogar`, `esposo_companero`, `hijo_hijastro`, `padre_madre`; 11 rows).
- No set-aside department is on page 89, and no row of it is beside one. No cell is left out for that reason.
- **74 control cells, eight columns of the same rows,** whose values are published: Izabal (`jefe_hogar`, `esposo_companero`), Zacapa (`esposo_companero`, `hijo_hijastro`), Chiquimula (`yerno_nuera`, `nieto`, `hermano`, `suegro_suegra`).
  They stand in the same blurred part of the same page.

## 2. Why the page is blurred

- The page is stored in the PDF in four tiles, each in six parts from coarse to fine. **The finest part of the first tile is 65,536 zero bytes:** its data are not in the file. All 148 cells are in that tile. It can only be read at half the sharpness.
- The other three tiles are whole, but the decoder of round five stopped at the empty part and lost their finest part too. Without the empty part they open sharp (`sample6.py whole`). That helps none of these 74 cells.

## 3. Reading

- **Two new readers, A and B** (Claude agents), each read all 148 cells from larger crops, nine on a sheet, each in another random order (seed 20270106). They are told nothing of the controls, the other reader, the table, the column or any total.
- **Second look.** Each reader then sees again the cells that it marked `?`, and as many others, in a new order and with more contrast. Nothing is compared before.
- **A reader's number** is the one of the first look, or of the second where the first was `?`. Two looks that give two different numbers count as `?`.
- **Agreed:** both readers have the same number, and both names are closer to that row's name than to any other of the department.
- All readings are committed before `compare6.py results` runs; the script stops if they are not.

## 4. Acceptance

A cell is **proposed** only when it is agreed and a printed total confirms it. No reader and no step of section 3 uses a total.

- **Column total:** every one of the column's empty cells is agreed, and they add up to the department's number in table A3, page 83, which is sharp.
- **Row total:** every empty cell of the row is agreed, and with the row's published cells they add up to the population in private dwellings of table D1, pages 216 and 217, which are sharp too.
- One total is enough if the other cannot be made. **If one adds up and the other does not, the cell is not proposed.**
- **A number is never filled in by subtraction,** and no reading is changed or read again after the sums are seen.

## 5. Planted errors and controls

- **Planted errors:** for each control, the script changes one digit of our value to one that looks like it (3, 5, 6 and 8 among themselves, and so on). 74 errors, all from this page and its blur. An error is *caught* when the readers agree on another
  number, *missed* when they agree on the changed one, and *not read* when they do not agree.
- **Controls:** an agreed control that is not our published number counts as a misread. The column test of section 4 is made for the eight control columns too. Their rows cannot be added without the empty cells.
- **No proposal at all** is made if more than one planted error is missed, if more than one control is misread, or if a control column with a misread passes the column test.

## 6. What is reported

- Of the 74: proposed by both totals, by the row alone, by the column alone; agreed but not confirmed; agreed and contradicted; not agreed. The same for the controls where it applies.
- Beside each proposal, computed after: whether earlier readings on record, among them the one by hand of the study's author, give the same number. They play no part in the acceptance.

## 7. Limits known in advance

- **One model family.** Two misreads in one row or column that both readers share, and that cancel, would pass. Where both totals confirm, that would need at least four such misreads.
- A row total rests on the other published cells of the row. Some of them were unsettled in round five; they are counted in the result.
- No person has checked the readings of this round. Whether a proposal enters the published tables is for the study's author.
