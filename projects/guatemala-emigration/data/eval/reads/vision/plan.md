# Run plan: vision_ocr (M1 T-108)

Committed before the first read of the run, after the rule `docs/prereg-extraction.md` (6e399ed, Amendment 1 at
240bcbb). The run id is `r-` + the first 12 hex digits of SHA-256("vision_ocr|" + reader version), printed by the
runner and written in run.json.

## Selection
Every cell of `data/eval/read_list.jsonl`: 6,891 cells. That is the union of the drawn sets and decoy pools of
Amendment 1 (representative 2,500, hard 209, test columns 1,941 cells, validation columns 1,809 cells, decoys 647;
215 representative cells are also in a column set and are read once). It is written by `scripts/m1_read_list.py`
from those committed files, ordered by crop path, with no seed and no choice by eye. 112 cells are page-89 cells
read from the screenshot.

## Prompt and model
No language model. The reader is Apple Vision through `extraction/method/cellocr2.swift` (accurate level, no language
correction), compiled with `swiftc -O` to `data/work/cellocr2` (binary SHA-256 538d13fe1c36..., source SHA-256
cb140898db4d...), on macOS 26.6.2. Each box is cropped from the 2.2-scale page render (box widened by 0.004 page
widths, the T-104 crop rule) or from the page-89 screenshot, then upscaled x3 on white padding. Runner:
`scripts/m1_read_vision.py`, 12 pages in parallel, one process per image.

## Usable answer
A row valid against `contracts/cell_read.schema.json`, with `value` from the method's own rule (`repair.to_num`:
spaces and a trailing '|' or bullet dropped, ',' or '.' as thousands separators; no text and ink under 40 = 0).
Any other text gives `value` null, which the scorer counts as wrong (prereg Scorecard), never dropped and never edited.
The ink count goes to `reads_ink.jsonl`.

## Retry rule
No retries. A process that fails stops the run; the run resumes on the cells not yet written, and the resume is
recorded in run.json. A cell is never read twice in this run.

## Hand-check criteria
Written before any reading is compared with a truth. `scripts/flag_reads.py` (T-112) flags: (1) text present but
value null (for example "8.79", "1,2345", letters); (2) value 0 from the ink rule while text was empty but ink was 30
to 39 (near the threshold); (3) more than one number in the text (a neighbour row or column caught). One example of
each: "8,7g", ink 35 with no text, "1,203 4,510". The flagged rows are listed for Hugo, and his decisions go in
`flags.csv`. A flag never changes a value or a score.

## What this run will not support
Vision OCR supplied most published values (`lectores` empty or V), so its representative score is an upper bound
and it is "not testable" on H1 and H3 (44 eligible cells, Amendment 1). The run says nothing about readers on pages
outside the test and validation pages. A 300-cell dry run of this runner, made before this plan was committed,
checked the schema only. Its values were never compared with any truth and were deleted.
