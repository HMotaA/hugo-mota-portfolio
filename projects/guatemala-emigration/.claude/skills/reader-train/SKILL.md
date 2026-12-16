---
name: reader-train
description: Use for M2 (T-201 to T-207) and any change to src/reader_*.py, config/reader.yaml or models/reader/. Page split, leakage guards, training on MPS, calibration and scoring the network.
---

# Reader network

## Leakage guards (tests you write, T-202)
- No page in two splits. No hard-set or representative cell, or any cell on their pages, in train or validation.
- Labels only from the committed long CSV; `estado` kept as metadata.
- The column sum is never used as a test of the network.

## Train
1. `docs/prereg-reader.md` committed and pushed first; `make train-reader` refuses otherwise.
2. Night window; `run/heavy.lock`; MPS; seeds from config; early stop on validation character error rate.
3. Temperature scaling on validation pages only. Save weights (< 10 MB), `models/reader/card.json` (data hash,
   split hash, params, seeds, metrics on validation, torch version).
4. Three seeds; report the median run and the spread; the pre-registered bars use the median seed run.

## Score
On the test sets with the M1 scorer; four-reader vote; ECE (15 bins); speed per 1,000 cells. Bars from
`config/reader.yaml`. A miss is reported; the network is then not used as a reader in M3.

## Never
- No downloaded pretrained model. No change to bars after a run.
