# Run plan: row_qwen (M1 T-111)

Committed before the first call of the run, after the rule `docs/prereg-extraction.md` (6e399ed, Amendment 1 at
240bcbb), which names row_qwen as the whole-row baseline with at most 2 night windows. The run id is `r-` + the first
12 hex digits of SHA-256("row_qwen|" + reader version + "|" + prompt), printed by `scripts/m1_read_rows.py` and written
in run.json.

## Selection
Every printed row of `data/cells/index.jsonl` that holds a cell of `data/eval/read_list.jsonl` (6,891 cells, the same
list as the Vision OCR, Qwen and Claude runs), keyed by table, page, department and row (`src/row_reader.py` KEY),
read in sorted key order. 2,393 rows hold a read-list cell; 38 of them have a cell with no box (the page-89
screenshot cells), so they get no strip and their read-list cells are written as not valid. Only read-list cells are
written; the other cells of a read row are read by the model but not kept. The repeat sample is 20 rows drawn
without replacement from the sorted row keys by `numpy.random.default_rng(20261218)`, read again after the main run
into `reads_repeat.jsonl`.

## Prompt and model
The prompt is `scripts/m1_read_rows.py` ROW_PROMPT: "This image shows one row of numbers from a printed statistics
table. Reply with every number in the row from left to right, exactly as printed (digits and commas), separated by
single spaces, nothing else." The model and settings are T-109's: `qwen/qwen4-35b-a3b` in LM Studio on this Mac,
temperature 0, seed 1, max_tokens 400, the request body of `m1_read_qwen.body` with the prompt and image swapped; the
model's path, quantisation and format come from `lms ps --json` into `reader_version` and run.json. The image is the
row's strip: the union of the row's cell boxes widened 0.004 page widths left and right (`strip_box`), cut from the
4.4-scale page, grey, on a 20 px white border, not scaled. One worker. The runner never loads or unloads a model; it
stops if Qwen is not loaded or if a ReelSaver model is loaded.

## Usable answer
A row valid against `contracts/cell_read.schema.json`. The reply is parsed by `parse_row`: only numbers like 12,345
or 7 separated by white space, else nothing. The numbers are mapped to the row's cells left to right (`map_row`) when
their count equals the row's cell count; otherwise every cell of the row is null. A null value is not valid and is
wrong for the scorer, never dropped and never edited. Valid share = non-null cells / 6,891. Token counts, latency,
the strip's hash and the count of numbers in the reply go to `reads_usage.jsonl`, one line per row.

## Retry rule
No retries. A request error or timeout (600 s) stops the run. It resumes on the rows not yet written, and each resume
is recorded in run.json. The repeat sample is not a retry: it measures rerun agreement and is never scored.

## Hand-check criteria
Written before any reading is compared with a truth: every row whose reply has a different count of numbers than the
row has cells is listed with its count difference (from `reads_usage.jsonl`), and the share of such rows is reported;
10 of them, drawn by `numpy.random.default_rng(20261219)`, are looked at by eye for the cause (a cut strip, a merged
number, a missed column), with the cause recorded before scoring.

## What this run will not support
It does not test a row reader with a different prompt, scale or model, or cells outside the read list. It
is a baseline: its score says how far the cell readers beat or trail reading whole rows, not which is best for the
report. If fewer than 95% of cells are valid after 2 night windows, row_qwen is reported as failed with the reason
(T-111), and its partial score is shown only beside that statement.
