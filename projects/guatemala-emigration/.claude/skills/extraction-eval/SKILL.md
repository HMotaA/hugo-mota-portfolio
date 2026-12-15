---
name: extraction-eval
description: Use for M1 tasks (T-101 to T-115) and any change to src/cells.py, src/crops.py, src/eval_sets.py, src/eval_extraction.py or data/eval/. Rules for the cell index, crops, the two test sets and scoring readers.
---

# Extraction evaluation

1. Truth (EVALS §1.1): representative set = the published value of `verificado` / `verificado A1` cells, each reader
   scored only on cells whose accepted value did not use its own reading (`lectores`); hard set = **Hugo's typed
   answer**, decoys and the "no cuenta" row excluded; column sets = the printed check. Never a reader's own output.
2. Representative set only from test pages (`config/eval_extraction.yaml`), with no derived, A4, page-89 or average
   cells; hard set by the T-105 rule. They never overlap. Page 89 is reported as its own stratum only.
2b. Method: studio `scan-to-verified-table` (three pools, per-row boxes and the box test, ~10% decoys per family
   with a decoy gate, column search, publish statuses). This skill adds only the project's paths and truth rules.
3. Every reader reads from **fresh crops** in the same run; no reuse of earlier reads from `extraction/records/`
   (those are history, reported separately as the existing held-out result).
4. Scoring code (`src/eval_extraction.py`) is yours, with a hand-computed unit test per metric and per error type.
5. Bootstrap over pages, 2,000 resamples, seed from the config. Paired bootstrap for reader differences.
6. OCR on the representative set is an upper bound (it supplied the labels): print that sentence under every
   table that shows it.
7. Every run writes a `RunResult` with the prereg commit; `make eval-extraction` refuses if
   `docs/prereg-extraction.md` is not committed or the sample hash differs from the prereg's.
8. Heavy reads: `docs/runbooks/mac.md`.
