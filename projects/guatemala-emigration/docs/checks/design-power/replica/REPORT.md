# Replica: how often would the study's procedure report a true gain?

Independent second computation, 30 December 2026. Simulation, exploratory, computed after the study. No real municipal outcome was read. Nothing was committed.
Rule: `RULE-replica.md`, written before any simulated result, with two dated amendments. Freeze times and hashes: `FROZEN.txt`.

## Verdict
**The straight-line headline holds. Two numbers depend on choices nobody can check and should be quoted as ranges:** the find rate when conditions act only in combination, and the false finds of random folds.

## Results: any of the five models reports a gain

320 datasets per cell here, 400 there (150 for combination, 200 for random folds). Shares in %, Wilson 95% intervals.

| True gain, points | Replica, spread matched to the 3.45 error (primary) | Replica, spread as published | Colleague (spread as published) | Primary against colleague | Same spread against colleague |
|---|---|---|---|---|---|
| 0 | 1.6 (0.7 to 3.6) | 2.8 (1.5 to 5.3) | 2.5 (1.4 to 4.5) | agree | agree |
| 0.5 | 35.9 (30.9 to 41.3) | 44.1 (38.7 to 49.5) | 37 (32 to 42) | agree | agree, barely: +7.1 (-0.1 to 14.2) |
| 1 | 90.9 (87.3 to 93.6) | 85.0 (80.7 to 88.5) | 82 (78 to 86) | **differ**, +8.9 (3.9 to 13.8) | agree |
| 1.5 | 99.4 (97.8 to 99.8) | 99.7 (98.3 to 99.9) | 98 (96 to 99) | agree | agree |
| 1, only in combination | 30.6 (25.8 to 35.9) | 35.0 (30.0 to 40.4) | 19 (14 to 26) | **differ**, +11.3 (2.8 to 18.9) | **differ**, +15.7 (7.0 to 23.4) |
| 0, random folds (false finds) | 31.9 (27.0 to 37.2) | 41.9 (36.6 to 47.3) | 43.5 (36.8 to 50.4) | **differ**, -11.6 (-20.1 to -3.1) | agree |

"Agree" = the Newcombe 95% interval of the difference contains 0 (`compare.txt`). Colleague's counts were rebuilt from the rounded shares in the report.
With the municipality interval, random folds falsely find in 33.4% (primary) and 41.9%.

Single models at a true gain of 1 point, straight line (primary; as published; colleague): multilevel 83, 79, 79. Boosting 35, 35, **17**. Gaussian process 66, 65, 52. Gaussian process with linear mean 64, 60, 53.
Multilevel or boosting alone, any: 85.0 and 80.6 at 1 point; 2.5 and 5.6 in combination. Only the Gaussian processes see combinations.

## Why the numbers differ
Found by changing one thing at a time in the replica (200 datasets with the same seeds, 320 at zero gain). The colleague's code was not opened, so the causes below are inferred from matching numbers.

1. **Level of the unexplained spread.** As published, the baseline misses by 3.77 points here and 3.76 there, not 3.45. The primary world shrinks the spread by a factor of 0.889 to give 3.45.
   That alone moves random folds from 41.9 to 31.9 and 1 point from 85.0 to 90.9. With the same spread, both agree with the colleague.
2. **How the index weights are drawn.** I drew them evenly over the 11 conditions. Drawn evenly over all possible indexes (allowing for the correlations), the signal is harder for trees and Gaussian processes to learn:
   combination 33.0 to 24.5 (paired change -8.5, standard error 4.3), boosting at 1 point 37 to 22, the Gaussian process 66 to 53. The colleague has 19 (14 to 26), 17 and 52. This is the likely cause; it is not proven for the combination cell.
3. **Earlier emigration.** I used the 18 real department rates. With 18 normal draws, boosting's average gain at zero goes from -0.21 to -0.35, the colleague's -0.35.
   With changes 2 and 3 together, boosting at 1 point shows +0.21 and passes 14%; the colleague has +0.22 and 17%.

Tried and not a cause: conditions unrelated to earlier emigration (change 0.0 and +0.5). Department and municipal parts of the index scaled apart: -4.0, standard error 3.7, not told apart from chance.

## What to write in the README
- Safe: "1.5 points almost always (98 to 99 in 100), 1 point 8 to 9 times in 10, half a point about 4 times in 10, and a gain that is not there about 2 to 3 times in 100."
- Combination: write **"a 1-point gain that acts only in combination is found only about 2 to 4 times in 10"**, not a single 19%.
- Random folds: write **"about 3 to 4 times in 10"**, not a single 44%.

## Calibration: published aggregates only

| Figure | Published | Primary: mean (5 to 95%) | As published: mean (5 to 95%) | Source |
|---|---|---|---|---|
| (b) MAE | 3.45 | 3.45 (2.37 to 4.94), fitted | 3.77 (2.50 to 5.52) | `reports/prediccion/puntajes.csv` |
| (a) MAE | 4.00 | 4.20 (2.69 to 6.21) | 4.42 (2.75 to 6.71) | same |
| Household-weighted (a), (b) | 3.39, 2.95 | 3.46, 2.80 | 3.66, 3.10 | same |
| Mean municipal share, % | 5.29 | 5.31, fitted | 5.32, fitted | `docs/results-prediction.md` |
| Household rate, % | 3.83 | 3.87, fitted | 3.87, fitted | same |
| Median share, % | 3.26 | 2.94 (2.18 to 3.79) | 2.71 (1.94 to 3.59) | `docs/data-card.md` |

Also used: slope 0.717, department SD 0.688, municipality SD 0.845 (`reports/part2_models.csv`, row Earlier).
From public inputs, never outcomes: department sizes, the 1992-2002 rates, mean and SD of log households, and the correlations of the 11 conditions (`moments.py` leaves the outcome columns unread).

## Is the replica right? (`check2.py`, `calib.py`)
- Boosting, own C code with the study's **full** inner tuning: same depth, trees and predictions as scikit-learn in 2 of 2 folds (difference below 1e-13 points).
- Multilevel model, own Laplace REML: coefficients within 0.0001 of mgcv, 2 of 2 folds.
- Gaussian process: likelihood equal to scikit-learn's with 11 starts in one fold, 0.03 lower in the other (predictions differ by up to 0.7 points there).
- Planted 2 points with the true coefficients: gain 1.99, standard error 0.02; passes in 100% of 1,000.

## Limits
- Shared with the colleague, so not tested by agreement: the study's documents, the definition of "true gain", normal effects, no spatial pattern, no error in the conditions, and the rule that the signal explains equal shares at both levels.
- `RULE-original.md`, which I was told to read, already held a few of the colleague's calibration figures (such as 3.76) and choices. No find rate for the five models was in it.
- The multilevel model has no spatial term. The Gaussian processes use one warm start per fold, not 11.
- The first form of the combination signal could not reach 1 point (ceiling 0.94). It was changed before any share was read (amendment 1); its few runs are in `dropped/`.
- The primary run was read at 18:52, before the second run ended. Extra datasets past 320 were started and are not used.
- Not replicated: the designs with more departments (the "about 40 departments" claim), true gains of 0.25 and 2, the step signal, and the "no size pattern" world.

## Methods, by exact name
Monte Carlo simulation; binomial generalised linear model by iteratively reweighted least squares; binomial multilevel model with Laplace-approximate restricted maximum likelihood (REML); gradient boosting with log loss and Friedman's split criterion;
Gaussian process with an automatic relevance determination (ARD) squared-exponential kernel, L-BFGS-B; leave-one-department-out and random 18-fold cross-validation; percentile cluster bootstrap (2,000 draws); Wilson and Newcombe intervals.
