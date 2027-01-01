# Results: the reader network on the scanned 2002 report (M2)

Rule: `docs/prereg-reader.md`, rule commit 68cabbb (content SHA-256
90adb7fe1f4386385c9581f5ac6aa10c91160b8189b1c8d976db2bb351e981a6), committed and pushed before any training run. Amendment 1
(2026-12-25, after results) and Amendment 2 (2026-12-26) record a corrected answer key. Scores: `results/reader/run_result.json` and `reports/reader/` (written by `scripts/m2_score.py`, first
read of test predictions 2026-12-18 18:50 UTC). Audit card: `docs/ds-audit-reader.md`.

## 1. Verdicts (median seed: seed 1)

- **R1, at most 1.0% wrong on the 2,500 representative cells: miss.** The network read 28 of 2,500 wrong:
  1.12% (95% CI 0.78 to 1.61), above the 1.0% bar, and the upper end is above the 1.5% the bar allows. The
  network did not meet its pre-registered bar; by the rule, M3 goes ahead without it as a reader. Its character
  error rate on the same cells is 0.38%.
  **How near the miss is (computed after, 2026-12-26):** weighted back to the 21,367 cells the sample was drawn from, the error
  is 0.79% (95% CI 0.46 to 1.16), and on all of those cells the three seeds misread 0.98% to 1.07%. The miss stands, because the
  rule scores the sample unweighted.
- **R2, at least 50% of the 209 hard cells right: pass.** 133 of 209 right (63.6%): 55 of 102 on page 89, 78 of 107
  elsewhere. Since 2026-12-31 the page also gives the interval that the plan asked for: 63.6% (95% CI 56.9 to 69.9), a Wilson interval, computed after (`docs/checks/second-look/hard_interval.py`). It takes the cells as independent, but 102 of the 209 are on one page, so it is probably too narrow.
- **R3, calibrated confidence (ECE at most 0.02): pass.** ECE 0.0038 on 21,869 test-page cells after temperature
  scaling (0.0081 before); mean confidence 0.989 against 0.987 of cells right.
- **R4, a vote that covers more cells at no more than 0.1 point more error: pass.** With the network, the vote gives
  a value for 2,460 representative cells against 2,330 for M1's vote (difference in
  points: 5.2 (95% CI 2.0 to 8.79)), at 0.163% error against 0.129% (+0.034 point). Because R1 missed, the rule keeps the
  network out of M3 anyway; R4 is reported, not used.
- **R5, hard-set error at or below Vision OCR's: pass.** 36.4% wrong against 38.8% in Vision OCR's raw readings, which the rule names. Those readings failed the decoy check in M1, so `results-extraction.md` gives Vision OCR no score. The SVM read 87
  of the 209 hard cells right (41.6%; 10 of 102 on page 89).
- **Against the retrained SVM baseline: meaningful difference.** The SVM read 309 of 2,500 representative cells
  wrong: 12.36% (95% CI 11.13 to 13.71), a Wilson interval; the rule's upper end, the larger of Wilson and the
  page bootstrap, is 15.04%. The network's error minus the SVM's is
  −11.24 (95% CI −13.68 to −8.98) points, wholly beyond the 0.5-point smallest effect.
- **Repeatability gate: within.** Seed 1 trained twice reached validation character error rates of 0.417% and
  0.383%, a gap of 0.034 point (gate 0.1 point). The two runs are not bit-identical on the Apple GPU.

## 2. The three seeds and the robustness runs

| Run | Representative wrong | Hard right | ECE | Best epoch |
|---|---|---|---|---|
| seed 1 (median) | 28 of 2,500 | 133 of 209 | 0.0038 | 11 |
| seed 2 | 28 of 2,500 | 130 of 209 | 0.0021 | 24 |
| seed 3 | 29 of 2,500 | 136 of 209 | 0.0029 | 15 |
| seed 1, repeat | 27 of 2,500 | 123 of 209 | 0.0017 | 19 |
| seed 1, without the A1 cells | 28 of 2,500 | 135 of 209 | 0.0034 | 19 |

Seeds 1 and 2 tie on the representative error; the rule's tie-break (the lower validation error rate first) orders
seed 2 first, so seed 1 is the middle seed. Every seed misses R1 (by the Wilson bound the bar allows about 25 wrong; the three seeds have 28 to 29, the repeat 27)
and passes R2 and R3; R4 and R5 are scored on the median seed only, as the rule says. Training without the 2,214 cells verified by two readers (A1)
gave the same representative count (28), inside the spread of the three seeds and the repeat (27 to 29): in one run, those labels made no
measurable difference.

Descriptive rows (`reports/reader/robustness.csv`), seed 1:

| Cells | Wrong |
|---|---|
| Family A tables | 4 of 907 |
| Family B tables | 7 of 691 |
| Family C tables | 6 of 326 |
| Family D tables | 11 of 576 |
| Tilted pages | 16 of 690 |
| Straight pages | 12 of 1,810 |
| Decoys | 8 of 647 |
| Where Qwen and Claude disagreed | 4 of 85 |
| Crops with ink in their outer 2 columns | 6 of 37 |

Two of the 28 misses agree with both Qwen and Claude against the published value.

**How these rows read against the plan** (`docs/model-plan-reader.md` section 5; said since 2026-12-31). No table family and not the tilted pages are above the plan's 3%, and the decoy error, 1.2%, is not
above twice the representative error. Crops with ink at the edge are 1.5% of the representative cells, and 16.2% of them were read wrong. That is far above the plan's 3%, but the plan
counted it as a changed finding only if R1 passed, and R1 missed.

**The other readers on the same cells** (computed after, 2026-12-26, `docs/checks/evals-attack/`): on the 2,214 cells that all were scored on, the network misread 1.13%, Claude 2.21% and Qwen 2.66%.
Their own scores, upper bounds and speeds are in `docs/results-extraction.md` section 2.

## 3. What the misses are (descriptive, computed after)

A look at all 28 representative misses of seed 1 (the judge, after results, knowing the published values; not
blind, not a test):

| What the crop shows | Misses |
|---|---|
| The box cuts off part of the number (17 on the left, 2 on the right) or holds no digit (1) | 20 |
| Ink from a neighbouring column or row inside the crop | 5 |
| A different digit than the published value (a possible box or label mix-up) | 2 |
| A whole, clean number read wrong | 1 |

No file of these counts was kept. In this one non-blind look, the judge saw a box that cuts the number or holds no digit in 20 of the 28 misses. A
reader cannot see a digit the crop does not hold, and every M1 reader but the whole-row one read the same crops, but this look is not a
measurement of cause. The scripted error types (`reports/reader/error_types.csv`) count 8 dropped digits, 8
substitutions, 4 extra digits, 4 other, 3 empty readings and 1
separator error. The plan asked for digits lost at the left or right edge to be counted apart; the script does not record the side, so only this look does. Twenty crops, 15 misses and 5 cells read right, drawn with a seed, are in
`reports/reader/gallery.md`.

## 4. Speed

On the Apple GPU the network reads 1,000 cells in 0.09 to 0.15 seconds, and in about 1.4 seconds on the CPU (net
compute, crop loading excluded). Vision OCR took 4.4 seconds and Qwen about 1,483 seconds per 1,000 cells in M1
(wall clock), so the comparison is not like for like. The SVM fitted 128,082 digit samples from 48,372 train cells in 81 seconds.

## 5. Limits

- **The 1.12% is probably too low for doubtful cells** (said since 2026-12-31; the plan promised it here): the representative cells are all verified ones. On the hard set the network misread 76 of 209.
- The 38 test pages were held out from training and early stopping, but their labels were read in M1 to score other
  readers; they are not a sealed holdout (`docs/prereg-reader.md`, Locked data).
- Section 3 is one look by the judge after results, not a blind or repeated count; it explains the misses, it does
  not re-score them. The box problem is M1's and affects every reader of single crops; fixing boxes needs a dated change made before
  new readings (`scan-to-verified-table` section 4).
- The scan is not of the best quality; that is a possible factor in every reader's accuracy, not measured here.
- Training stderr was captured to `models/reader/logs/` and was empty (0 bytes) for every run. The capture was
  proved after the run: one warning marked planted was appended to each log through the same interpreter and
  redirect, and the scanner found all 12 (card row C1, flagged).
- Validation error had one-epoch spikes in four of the five runs (for example 1.13 at epoch 10 of the run
  without A1) and recovered the next epoch; training keeps the best epoch's weights, so no final model comes from a
  spiked epoch (card row C2).

## Correction to the answer key (2026-12-25, after results)

One of the 2,500 representative cells was wrong in the published data, not in the network's reading (A8, San Marcos, row
26: printed 9, published 6). It is corrected (`docs/data-decisions.md` D-41). The scores above stay as they were. With the
corrected value the network's 28 wrong would be 27, or 1.08%, still above the 1.0% bar (computed after).

**Second correction (2026-12-26).** Another representative cell was wrong in the published data (C2, Jutiapa, row 15: printed 9,
published 6), and every seed had read 9 (D-44; `docs/prereg-reader.md`, Amendment 2). With both cells corrected the count
would be 26, or 1.04%, upper end 1.52%: still a miss (computed after).
