# DS audit card: the M2 reader network (2026-12-18, run on 5f5e296 to 44bcda6 code, rule 68cabbb)

Plan: `docs/model-plan-reader.md`. Rules: `docs/prereg-reader.md`, no amendments when audited (Amendments 1 and 2 came on 2026-12-25 and 2026-12-26). Logs: `models/reader/logs/`,
`~/gtm-work/m2-night/train.log` (start 2026-12-18T18:27:30Z, end 18:50:22Z).
Rule commit and content SHA-256: 68cabbb05689, 90adb7fe1f4386385c9581f5ac6aa10c91160b8189b1c8d976db2bb351e981a6

Verdicts: **pass** (holds, evidence given), **flag** (holds with a disclosure, written in the results doc),
**fail** (blocks the claim). A row without evidence is a fail. A row that does not apply says "n/a" and why.

| Check | Verdict | Evidence (number, file, log line) | Disclosure or fix |
|---|---|---|---|
| A1 same inputs, same outputs | flag | `results/reader/run_result.json` repeatability gap 0.000341 (seed 1 0.004167, repeat 0.003826, `models/reader/seed1_repeat/card.json`), within the 0.001 gate; weights hashes differ (8d31e3ae5c42 against 088cbd97c642): the Apple GPU is not bit-reproducible | "The two runs are not bit-identical on the Apple GPU." |
| A2 headline numbers recomputed another way (`interval_check.py`) | pass | `audit/interval_check.out` PASS, 4 intervals; DuckDB join of `models/reader/seed1/preds.jsonl` to `data/cells/index.jsonl` gives 28 of 2,500 wrong, SVM 309 of 2,500, hard 133 of 209, equal to `run_result.json` | |
| A3 data as planned (hashes); locked block loaded once (`access_log_check.py`) | n/a | No locked block (`docs/prereg-reader.md`, Locked data: none); the cards' `index_sha256`, `split_sha256` and train-id hash c3459b5f4a69 equal the rule's Data field | the rule names no locked file, so there is no access log to check |
| B1 rows through each step | pass | `models/reader/seed1/card.json` and `models/reader/seed1_noa1/card.json`: 48,372 train and 4,152 validation cells (46,158 without A1, 2,214 dropped, equal to the index's A1 count on train pages); `models/reader/seed1/speed.json`: 23,790 cells read per run; `run_result.json` network `test_cells` 21,869, `rep_n` 2,500, `hard_n` 209 | |
| B2 fitted inside the folds | pass | `src/reader_train.py` (`train`) fits weights on train cells and the temperature on validation cells only (`fit_temperature` on `evaluate(model, val_crops, ...)`); `tests/test_reader_data.py` refuses a set cell on a train or validation page | |
| B3 no input measured after, or changed by, the event | pass | The input is the crop's pixels only (`src/reader_data.py` (`prepare`)); value, `estado`, page and other readers are not inputs (`docs/prereg-reader.md` Data field; `load_cells` returns crop, text, weight) | |
| B4 weights and units | pass | `config/reader.yaml` weights all 1.0; `card.json` `train_cells` with `drop_a1` false/true; error in share of cells, CER in characters | |
| B5 target as pre-registered | pass | Wrong = value differs from the published value or does not parse (`src/eval_extraction.py` (`right`), None is wrong); gallery row "1,037 read 1,0" counted wrong (`reports/reader/gallery.md`) | |
| C1 every warning explained (`fit_warnings.py`) | flag | `audit/fit_warnings.out` PASS: 12 logs, 0 warnings from the runs; each log was 0 bytes and holds one planted warning appended after the run through the same interpreter and redirect | "The capture was proved after the run: one warning marked planted was appended to each log through the same interpreter and redirect, and the scanner found all 12 (card row C1, flagged)." |
| C2 convergence (optimiser; Bayesian: worst R-hat, ESS, divergences) | flag | Iterations against the limit: epochs run 17, 30, 21, 25 and 25 against the 60-epoch limit; the early-stop flag fired in every run, 6 epochs after the best (11, 24, 15, 19, 19) with no lower validation CER since (`models/reader/seed2/card.json` history, and the other four cards). One-epoch spikes in validation CER in four runs (seed 2 0.061 at epoch 17, seed 3 0.303 at 10, repeat 0.112 at 16, no-A1 1.133 at 10 and 0.119 at 17), each recovered the next epoch; the best state is restored, so no final model is from a spiked epoch | "Validation error had one-epoch spikes in four of the five runs" | |
| C3 parameters at bounds | pass | Temperatures 0.8 to 1.0, inside the 0.5 to 5.0 grid (`reports/reader/seeds.csv`); no run hit the 60-epoch cap | |
| C4 fit against the data (dispersion, residuals, space, posterior predictive, PSIS-LOO Pareto k) | pass | Calibration on 21,869 test-page cells: mean confidence 0.989 against 0.987 right, ECE 0.0038 (`results/reader/run_result.json`) | |
| C5 identifiability and stability | pass | Three seeds: 28, 28 and 29 of 2,500 wrong, ECE 0.0021 to 0.0038 (`reports/reader/seeds.csv`) | |
| C6 influence of each group | flag | Per family: A 4 of 907, B 7 of 691, C 6 of 326, D 11 of 576 (`reports/reader/robustness.csv`); descriptive, computed after: without family D, 17 of 1,924 (0.88%), under the bar; without family C, 22 of 2,174 (1.01%), still a miss. Dropping a group after the fact is not a result | "Family D tables" row shown in section 2 beside the other families |
| D1 split as designed; no unit or near-duplicate in both; tuning nested; shift measured | pass | Pages, not cells, are split (`data/eval/page_split.json`, 85, 9, 38); `src/reader_data.py` (`load_cells`) raises on a set cell on a train or validation page; no tuning grid | |
| D2 baselines ran and are shown | pass | SVM retrained on the same train pages: 309 of 2,500 wrong (`results/reader/run_result.json` svm; `models/reader/svm/card.json` 48,372 cells, 128,082 digit samples); Vision OCR shown for R5 | |
| D3 all pre-registered metrics; interval coverage measured | pass | R1 to R5, repeatability, SVM difference, CER 0.0038, calibration-in-the-large, speed (GPU and CPU) all in `results/reader/run_result.json`; interval coverage n/a for a reader | |
| D4 errors by group; worst named | pass | Worst group: crops with ink in the outer 2 columns, 6 of 37; tilted pages 16 of 690 against straight 12 of 1,810 (`reports/reader/robustness.csv`); misses beside hits in `reports/reader/gallery.md` | |
| D5 paired comparison at the independent level; CV scores compared with a corrected test | pass | Network minus SVM: paired page bootstrap, 2,000 resamples, −11.24 points (95% CI −13.68 to −8.98) (`reports/reader/intervals.csv`) | |
| D6 nonsense numbers explained | pass | The "(nothing)" reading at probability 0.998 is a blank crop (`reports/reader/gallery.md`; `docs/results-reader.md` section 3); explained as a box problem | |
| D7 judge or hand-label scores: agreement PASS (`judge_agreement.py`), intervals | n/a | No judge or hand labels score this run; labels are M1's published values | the section 3 look is descriptive and not used for any verdict |
| E1 promised sensitivity runs | pass | grep of the rule and plan for "robust", "sensitivity", "repeat", "without": seeds 1 to 3, repeat, no-A1, families, tilt, decoys, Qwen-Claude disagreements, edge ink: all in `reports/reader/robustness.csv` and `reports/reader/seeds.csv` | |
| E2 seeds | pass | Three seeds plus a repeat (`reports/reader/seeds.csv`); every seed misses R1 and passes R2 and R3 | |
| E3 disagreements investigated | pass | The 28 representative misses looked at one by one (`docs/results-reader.md` section 3); 2 agree with Qwen and Claude against the label (`results/reader/run_result.json`) | |
| F1 plausible against outside numbers | pass | M1 readers on the same crops: Claude 2.2% and Qwen 2.8% wrong (`docs/results-extraction.md`); the network's 1.12% is below them, and its misses are mostly crops that cut the number | |
| F2 not too good | pass | Like with like: validation CER 0.37% to 0.44% (`reports/reader/seeds.csv`) against test-set CER 0.38% (`results/reader/run_result.json` rep_cer): no gap that would hint at a leak, and the cell error of 1.12% is far from perfect | |
| F3 effect sizes in units | pass | Points of cell error and counts of cells in every verdict line (`docs/results-reader.md` section 1) | |
| F4 words match the evidence (`claim_check.py`) | pass | `audit/claim_check.out` PASS, 0 fails | |
| F4a many estimates: multiple-comparison adjustment | n/a | Five bars, each deciding a separate use, no correction by the rule (Levels field) | the rule fixed this before results |
| F5 what it does not show | pass | `docs/results-reader.md` section 5: test pages not sealed, the judge's look not blind, scan quality not measured | |
| G cold audit | pass | Fresh subagent, 2026-12-18: 1 major and 10 minor findings, all fixed (`docs/ds-audit-reader.md` section Cold audit); its recomputations matched every number in `results/reader/run_result.json` | |

**Blocked claims:** none. R1 missed, so the network does not join M3 as a reader (the rule's Failure line).
**Disclosures added to the results doc:** GPU runs not bit-identical; capture proved after the run; the judge's look
not blind; test pages not a sealed holdout.

## Cold audit

Date 2026-12-18. Reviewer: a fresh general-purpose subagent (Claude), read-only, given the results doc, the rule,
this card, the result files and the scorer, asked to break sections C to F. It recomputed the verdict numbers, the
median-seed choice (seeds 1 and 2 tie at 28; the tie-break by validation CER orders seed 2 first) and the family
sums, and found them right. Its result was FAIL on one major finding; no verdict changed.

| # | Severity | Finding | Fixed |
|---|---|---|---|
| 1 | major | "At least 20 of the 28 misses come from M1's boxes" stated a cause from one non-blind look, and "the error types say the same" was not supported | Reworded as one non-blind look; full error-type counts given |
| 2 | minor | C6 "rests on families C and D": only D was removed | C6 rewritten; without C the miss stays |
| 3 | minor | SVM interval printed was Wilson, not the rule's upper end | Labelled Wilson; rule's upper end 15.04% added |
| 4 | minor | "the bar allows 25 wrong" holds for Wilson only | "about 25, by the Wilson bound" |
| 5 | minor | R1 line gave only the upper end and not the rule's Failure sentence | Point estimate against 1.0% and the rule's sentence added |
| 6 | minor | no-A1 "does not drive the result" from one run | "in one run, no measurable difference" |
| 7 | minor | promised CER and SVM hard-set numbers missing from the doc | Added (CER 0.38%; SVM 87 of 209) |
| 8 | minor | F2 compared CER with cell error | Compared CER with CER |
| 9 | minor | C2 missed one-epoch spikes in the histories | C2 flagged, spikes listed and disclosed |
| 10 | minor | G marked pass before this section was filled | This section |
| 11 | minor | net compute beside wall-clock speeds | "not like for like" added |

