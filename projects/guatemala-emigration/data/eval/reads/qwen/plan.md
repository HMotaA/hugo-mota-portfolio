# Run plan: qwen (M1 T-109)

Committed before the first call of the run, after the rule `docs/prereg-extraction.md` (6e399ed, Amendment 1 at
240bcbb). The run id is `r-` + the first 12 hex digits of SHA-256("qwen|" + reader version + "|" + prompt), printed by
`scripts/m1_read_qwen.py` and written in run.json.

## Selection
Every cell of `data/eval/read_list.jsonl` (6,891 cells, the same list as the Vision OCR run; written by
`scripts/m1_read_list.py` from the sets of Amendment 1, ordered by crop path, no choice by eye). The repeat sample
is 50 cells drawn without replacement from the sorted read list by `numpy.random.default_rng(20261217)`, read again
after the main run into `reads_repeat.jsonl`.

## Prompt and model
The prompt is `extraction/vision_reader.py` PROMPT (SHA-256 7e8e3b615c2ff909f3f957408ca604a41d3f579d24dbf236dd828706d5a6618e,
the same as the records' earlier Qwen runs). The model is `qwen/qwen4-35b-a3b` in LM Studio on this Mac, at the
local endpoint; its path, quantisation and format are read from `lms ps --json` and written into `reader_version`
and run.json, together with the LM Studio version. Settings: temperature 0, seed 1, max_tokens 400, the same body as
`vision_reader.ask` (a test checks they are equal). The image is `vision_reader.cell_png` of the crop (4.4-scale T-104
crop, or the page-89 screenshot crop), each crop checked against its SHA-256 in the read list. Workers: 2, each
taking every 2nd pending cell. The runner never loads or unloads a model; it stops if Qwen is not loaded or if a
ReelSaver model is loaded. The model may be shared with another session's calls at the same time; that changes speed,
not answers.

## Usable answer
A row valid against `contracts/cell_read.schema.json`. `value` comes from `vision_reader.parse_number`: the reply
is exactly a number like 12,345 or 7, else null. A null value is wrong for the scorer (prereg Scorecard), never
dropped and never edited. Token counts, latency and the image hash go to `reads_usage.jsonl`.

## Retry rule
No retries. A request error or timeout (600 s) stops the run. It resumes on the cells not yet written, and each
resume is recorded in run.json. The repeat sample is not a retry: it measures rerun agreement and is never scored.

## Hand-check criteria
Written before any reading is compared with a truth. `scripts/flag_reads.py` (T-112) flags: (1) a reply that is not
just a number (words, two numbers, a decimal), for example "The number is 1,203"; (2) a reply over 12 characters,
for example "1,203,445,201"; (3) an empty reply. The flagged rows are listed for Hugo, and his decisions go in
`flags.csv`. A flag never changes a value or a score.

## What this run will not support
Qwen supplied part of the accepted values (`lectores` with Q), so it is scored on its 2,315 eligible representative
cells only, never on all of them. Its speed is measured on a model that may be shared with another session, so
seconds per 1,000 cells is an upper bound on its own speed. The earlier 300-cell held-out score (298/300) is cited,
not re-run.
