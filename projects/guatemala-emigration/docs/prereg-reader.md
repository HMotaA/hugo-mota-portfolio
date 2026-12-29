# Rule: how well the trained reader network reads the scanned 2002 report (Guatemala emigration, M2 T-201)

This rule was committed before results. Every field below is required; `scripts/rule_check.py` fails the file while
any field is missing or any angle-bracket placeholder is left. Amendments go at the end, never in this text. It
copies the bars of `docs/plans/EVALS.md` section 2.2 and `config/reader.yaml`, and reuses M1's page split, sets,
decoys and scorer (`docs/prereg-extraction.md`, rule commit 6e399ed, with its Amendments 1 to 4).

**Plan:** projects/guatemala-emigration/docs/model-plan-reader.md (paths in this file are from the project folder
unless they start with `projects/`; ds-review, three cold rounds; the bars come from docs/plans/EVALS.md section 2)

**Data:** the cell index `data/cells/index.jsonl` (SHA-256 c57d6552d9f57727a7ca3a753bf2da2872e2a3d4b4e71e4db19b9f31575c17b4)
and its 4.4-scale crops (`data/cells/crops.sha256`, SHA-256
22694ce9e0a1e7b74581414abd13c620b8700586db1bcfe58ebf28119cdbcacc); the page split `data/eval/page_split.json`
(SHA-256 a777d06ab427fb742098d3cf03db345c65457ca1c9e472776ea54cce609de960): 85 train, 9 validation, 38 test pages.
Training uses train pages only (48,372 verified cells with a crop; train-id hash
c3459b5f4a699106cfddea082c269ce3f2d3145c30d1ea33aa1be5ff81524068); early stopping and the temperature use validation
pages only (4,152 cells; hash a61360f09b9fdf45515aa1018b712e58f552e550eb635e7905153225cf8c1c69). Test pages are
read only by the scoring step. In: the crop's pixels. Out, never inputs: value, `estado`, `lectores`, page, row,
column, table, and every other reader's answer. The test sets are M1's: representative `data/eval/representative.jsonl`
(2,500 cells, SHA-256 918f0740e25f13092aff301b257507aba34d07cb828ee2f09f02f5c6466bdd33), hard `data/eval/hard_set.jsonl`
(209 cells, SHA-256 92af864af621973e6ca2859228fe4cb4dd14ca5137167859aa7a8da187c2d7ad), decoys
`data/eval/decoys.jsonl` (SHA-256 3ed83d8eddf5b33976ffe09fbc0d1c42f4847ccaae2d438e1226f140388af43d), with the crops
named in `data/eval/read_list.jsonl` (s44 crops, and page-89 screenshot crops for the hard set).

**Hypotheses:**
- R1 (one-sided): the network's exact-match error on the 2,500 representative cells is at most 1.0%, and the upper
  end of its 95% interval is at most 1.5%.
- R2 (one-sided, point bar): the network reads at least 50% of the 209 hard-set cells exactly.
- R3 (one-sided, point bar): after temperature scaling, the expected calibration error of the sequence probability
  on all verified test-page cells is at most 0.02.
- R4 (one-sided, with an equivalence margin): the vote with the network covers more representative cells than M1's
  vote as scored under Amendment 4 (paired 95% page-bootstrap interval of the coverage difference above 0), at an
  error among covered cells no more than 0.1 point above M1's vote (point estimate of the difference at most +0.1
  point).
- R5 (one-sided, point bar): the network's hard-set error is at or below Vision OCR's on the same 209 cells.
- Network against the retrained SVM (two-sided, descriptive comparison): paired page-bootstrap difference in
  representative error, read against the smallest effect.

**Candidates:**
- CRNN with CTC (`config/reader.yaml`: conv 32, 64, 128; 2-layer bidirectional LSTM of 128; input 32 x 160 from the
  s44 crop; under 2,000,000 parameters), trained from scratch with seeds 1, 2 and 3; no grid: batch 256, learning
  rate 0.001 (Adam), at most 60 epochs, early stop after 6 epochs without a lower validation character error rate;
  augmentations as in `config/reader.yaml`.
- Baseline: the segment-and-classify SVM digit reader (`extraction/records/ref_digit_reader.py`), retrained on the
  same train pages, no grid (its own settings).
- Checks, not retrained: M1's Vision OCR, Qwen and Claude readings and their vote as scored under Amendment 4.

**Scorecard:**
- Representative error (decides R1): wrong = the network's value differs from the published value or does not
  parse; 95% interval = the larger upper end of a page bootstrap (2,000 resamples, seed 20261213, `src/eval_extraction.page_bootstrap`)
  and the Wilson interval on cells (`src/eval_extraction.wilson`).
- Hard-set exact share (decides R2) against `truth` in `hard_set.jsonl`, reported overall and in the page-89 and
  other strata.
- ECE (decides R3): 15 equal-width bins of the sequence probability on [0, 1]; ECE = sum over bins of
  (cells in bin / all cells) x |mean probability - share right|; over every verified test-page cell with a crop.
- Vote coverage and error (decides R4): the vote value is the value given by at least two readers' counting readings
  and by more readers than any other value (a tie gives no value); M1's vote uses Vision, Qwen and Claude with
  Amendment 4's masks; the new vote adds the network, which counts on every cell. Coverage = cells with a vote value;
  error = wrong among covered. Paired page bootstrap as above.
- Hard-set error against Vision OCR's raw readings (decides R5).
- Descriptive: character error rate; error types (`src/eval_extraction.error_type`); per table family and tilted against straight pages; decoy error; the cells where Qwen and Claude
  disagreed; misses where the network agrees with Qwen and Claude against the label; cells whose crop has ink in the
  outer 2 columns; calibration-in-the-large; speed per 1,000 cells on the Apple GPU and on the CPU; the three seeds'
  spread; the no-A1 run; the SVM on the representative and hard sets.

**Selection steps:**
1. Repeatability gate: seed 1 is trained twice; the two runs' validation character error rates must agree within
   0.1 point. A miss is a run-record deviation, written before any test page is read; the bars are still read.
2. Each of the three seeds is scored on every set.
3. The bars are read on the median seed: the seed whose representative error is the middle of the three (ties
   broken by the lower validation character error rate, then by the lower seed). The other two seeds are shown
   beside it.
4. No other choice is made: no ensemble, no re-run, no threshold change.

**Pass thresholds:** R1: error at most 0.010 and upper end at most 0.015; R2: exact share at least 0.50; R3: ECE at
most 0.02; R4: coverage difference interval above 0 and error difference at most +0.001; R5: network hard-set error
at most Vision OCR's; repeatability: validation character error rates within 0.001.

The bars copied from the config (checked equal by `scripts/check_prereg.py`):

```yaml
# bars: config/reader.yaml bars
{R1_error_max: 0.010, R1_upper_ci_max: 0.015, R2_hard_exact_min: 0.50, R3_ece_max: 0.02}
```

**Levels:** 95% intervals for every bar and comparison. No family-wise correction: each bar decides a separate use
in M3 (R1 whether the network reads at all, R3 whether its confidence routes, R4 whether it votes), each is read on
its own and reported whatever the others say; a false pass costs at most one unneeded reader in a desk where people
check every disagreement.

**Sample size:** fixed by M1: 2,500 representative cells give a Wilson upper bound of about 1.47% at an observed 1.0%
error, so R1 passes only with an observed error near 1.0% or lower; 209 hard cells give a Wilson half-width of about
6.7 points at 50%; 21,869 test-page cells give about 1,458 cells per ECE bin on average.

**Smallest effect:** 0.5 percentage point of representative cell error for the network against the SVM; 0.1 point
for R4's error margin.

**Stopping rule:** five training runs and no more: seeds 1, 2 and 3, the repeat of seed 1, and the no-A1 run of seed
1; each stops at early stopping or 60 epochs. No extra seeds, epochs or runs after any test result is seen.

**Exclusions:** fixed before any training: cells with no crop file; cells with an empty published value (74, page
89); non-verified cells (never trained on, never in the test sets). A network output that is not a valid printed
number (digits in groups of three after the first group, separated by commas) counts as wrong; there are no missing
answers, as the network reads every crop.

**Analysis script:** projects/guatemala-emigration/scripts/m2_score.py (committed with this rule and dry-run on placeholder readings in
`tests/test_m2_score.py`).

**Results:**
- docs/results-reader.md: confirmatory
- results/reader/run_result.json: confirmatory
- reports/reader/scores.csv: confirmatory
- reports/reader/seeds.csv: descriptive
- reports/reader/robustness.csv: descriptive
- reports/reader/error_types.csv: descriptive
- reports/reader/gallery.md: descriptive

**Not governed:** none listed. `reports/` and `results/` are shared with Parts 1 to 4 and M1, whose files are governed
by the rules their results docs cite; this rule governs only the files under `results/reader/` and `reports/reader/`
and the results doc listed above.

**Locked data:** none. The test labels are in the committed index and were read in M1 to score other readers; the
network's training code cannot load a test page (`src/reader_data.load_cells` refuses, `tests/test_reader_data.py`),
and `scripts/m2_score.py` writes the time it first read test predictions into `results/reader/run_result.json`.

**Success:** R1 passed: "the network met its pre-registered bar: it read X of 2,500 representative cells wrong
(Y%, upper Z%)", and it joins M3 as a reader. The SVM comparison is read as "no meaningful difference" when the
interval lies inside plus or minus 0.5 point, "inconclusive" when it crosses 0.5 point, and a difference only when it
lies wholly beyond 0.5 point.

**Failure:** R1 missed: "the network did not meet its pre-registered bar", reported with its numbers and the miss
gallery, and M3 goes ahead without it. A missed R3 means its confidence is not used to route; a missed R4 is "adds
nothing measurable"; R2 and R5 misses are reported as findings.

**Definitions:** SHA-256 values are of the files' bytes as committed (no file here is compressed); a train-id hash is
the SHA-256 of the sorted cell ids joined by a newline with no trailing newline, UTF-8. Pages are 1-based PDF page
numbers. The character error rate is the edit distance between the printed texts (commas included), summed over cells,
divided by the summed length of the labels. A seed's "run" is one call of `make train-reader` with that seed.

## Amendment 1 — 2026-12-25, after results

**What happened.** The final review added up every row of the 2002 tables and found 15 that miss their printed total
(D-17 had listed 11 of them on 2026-12-08 and left them for a re-read). Two blind readers re-read them (`docs/rule-row-totals.md`), and one cell in each row was corrected
(`docs/data-decisions.md` D-41). So the answer key this rule pins, `data/cells/index.jsonl`, has changed.
**Change.** The rule text, the sets and the bars stay as they are. The scores were computed on the file with SHA-256
c57d6552d9f57727a7ca3a753bf2da2872e2a3d4b4e71e4db19b9f31575c17b4, which git history keeps.
The corrected file is 0892693e79d81bfdeae57ca4b3c7548da3902c13ad6078fe6db4b702c3414935.
**Disclosed.** All results had been seen. One corrected cell was scored here (A8, San Marcos, row 26). Every
seed had read the corrected value, so the network's 28 wrong would be 27 of 2,500 (1.08%), still a miss on R1. R4 would
still pass (+0.036 point against a limit of 0.1). Four corrected cells (D1, Huehuetenango, page 215) were training
labels, out of about 48,000 cells on the training pages; the network was not retrained.
**Re-scored.** No. All candidates keep their published scores, by the plan Hugo approved on 2026-12-24
(`docs/plans/REVIEW-FIXES.md`, decision 3): scoring again after seeing the answers would be weaker evidence.

## Amendment 2 — 2026-12-26, after results

**What happened.** Six more cells of the 2002 report were corrected (`docs/rule-row-totals.md`, Amendment 1; D-44), so the answer
key this rule pins, `data/cells/index.jsonl`, has changed again. The network's own readings are part of the evidence for them.
**Change.** The rule text, the sets and the bars stay as they are. The file goes from SHA-256
0892693e79d81bfdeae57ca4b3c7548da3902c13ad6078fe6db4b702c3414935 (Amendment 1) to
65881e659cb823226699c2d162c76e3cc88ad754cbf8128b72d1126d485d7007.
**Disclosed.** All results had been seen. One corrected cell was scored here (C2, Jutiapa, row 15), and every seed had read
the corrected value. With the 15 cells of Amendment 1, the network's 28 wrong would be 26 of 2,500: 1.04%, upper end 1.52%, against bars
of 1.0% and 1.5%, so R1 is still a miss. The gap is now one cell, and the repeat of seed 1, which the rule does not read for R1, would be on the
bar (25 wrong). R4 would still pass (+0.038 point against a limit of 0.1). No corrected cell was a training label.
**Re-scored.** No. All candidates keep their published scores, as in Amendment 1. Correcting a key with the help of the
network that is scored on it favours the network, one more reason not to use the new count.
