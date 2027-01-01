# Could the study have found a gain from 2002 conditions?

**Exploratory, computed after** (2026-12-30; corrected twice the same day, after a review and a cold audit). A simulation; of the real outcome it uses only totals from the study's committed errors and predictions. No published result changes. "Points" are points of mean absolute error per municipality.
**When the rule was written.** [RULE.md](RULE.md) and its amendments 1 to 3 were fixed only by file hashes on the author's computer (SHA-256, first 8 digits: `1bf38a1f`, then `6fcde2a8`, `31723014` and `ca8a1044`) and were not committed to git before the results. The clock times in amendments 1 and 2 were corrected right after, and their hashes replaced.
So nobody outside can verify that order, and no commit here proves it. Amendment 4 was committed before the results it governs (f929c53f, on the author's computer); the code that reads them, `matched.py`, was committed with them.

## Verdict

**Brackets are not 95% intervals.** The study's interval is one noisy draw. The first range covers the middle half of the interval widths compatible with it; the truth may well lie outside. The wide range covers the middle 80%. At gains of 0 and 0.5 points the simulated (c) has the study's width only because a factor puts it there (section 1).

1. **A gain of 1.5 points or more would probably have been found, if conditions act roughly in a straight line; a small one could easily be missed.** Share of simulated studies that report a true gain:
   - 1.5 points: 94% to 100% (99.8% at the study's width; wide range 79% to 100%);
   - 1 point: 63% to 92% (80%; wide 51% to 98%);
   - 0.5 points: 29% to 32% (29%; wide 28% to 32%); a second program finds 36% and 44%, so roughly 3 to 4 of 10 cases;
   - no gain: 1% to 10% (6%; wide 0% to 19%).
2. **This assumes that the study's width is typical whatever the true gain.** If the extra noise found at no gain applied at every gain, 1 point would be reported in 57%, not 80% (computed after, section 2).
3. **If conditions act only in combination, 1 point is reported in roughly 1 to 4 of 10 cases:** 14% to 24% here (21%; wide 11% to 25%), 31% and 35% in the second program. A step instead of a line also lowers the share: 56% against 82% in the first worlds, not run again. So "no model beat the baseline" argues against a large, simple gain, not against a small one, nor against one that comes only from conditions in combination.
4. **An interval above 0 for a true 0.5 points, 4 times in 5, takes far more departments than Guatemala's 22:** about 70 in the best case for the method ((c) alone, named in advance), and anything from about 40 to well over 100 is compatible (wide range 23 to more than 240). This test is easier than the one in points 1 to 3. By the study's own rule, which also asks for 0.5 points, no number of departments tried, up to 240, comes near 4 in 5 (corrected 2026-12-31: this point did not say that the test changes). No second program has repeated this.
5. **In simulated studies, random folds often report a gain that would not carry over to a new department:** in about 3 to 8 of 10 (32% and 42% in the second program, 44% and 80% here). At the study's width the Gaussian process (e) is in every such case, but it is not alone: of all simulated datasets, (e) reports a gain in 79.5%, (e-linear) in 48.5% and (d) in 15.0% (corrected 2026-12-31: this said almost all came from (e)). Leaving out whole departments: 2% to 6%.

## 1. Are the simulated gains as unsteady as the study's? (`widths.csv`, `shape.csv`)

The rule promised this comparison. The first version left it out, and it fails for (c), the model that finds most. Median width of the 95% interval over departments, in points, at true gains of 0 / 0.5 / 1:

| Model | The study | First worlds | Closer worlds | SD of the gain between departments: study | Closer worlds |
|---|---|---|---|---|---|
| (a) national mean | 1.13 | 1.21 / 1.20 / 1.20 | 1.20 / 1.15 / 1.19 | 1.12 | 1.25 / 1.21 / 1.24 |
| **(c) multilevel** | **1.37** | **0.62 / 1.00 / 1.29** | 0.85 / 1.23 / 1.45 | **1.62** | 0.90 / 1.32 / 1.53 |
| (d) boosting | 1.37 | 0.88 / 0.95 / 1.07 | 0.97 / 1.04 / 1.08 | 1.21 | 1.05 / 1.11 / 1.18 |
| (e) Gaussian process | 1.27 | 1.14 / 1.22 / 1.39 | 1.21 / 1.25 / 1.47 | 1.25 | 1.28 / 1.34 / 1.55 |
| (e-linear) | 0.85 | 0.59 / 0.96 / 1.24 | 0.83 / 1.20 / 1.41 | 0.88 | 0.86 / 1.27 / 1.53 |

- **Why is not settled.** Weights that differ between departments are one possible reason; no gain at all fits the carry-over as well. Moves are on the log-odds scale; "carries over" is how much of a move is right in a new department:

| (c) against (b) | Move at 0 / 0.5 / 1 | Carries over at 0 / 0.5 / 1 |
|---|---|---|
| The study | 0.71 | 0.47 |
| First worlds | 0.36 / 0.69 / 0.85 | 0.25 / 0.87 / 0.94 |
| Closer worlds | 0.46 / 0.74 / 0.89 | 0.29 / 0.80 / 0.91 |
| Strong version | 0.54 / 0.75 / 0.88 | 0.25 / 0.76 / 0.89 |

  In the strong version with no gain, both of the study's figures lie inside the middle 80% of datasets. That version was not run for power at no gain.
- **The closer worlds** add weights that differ between departments (SD 0.235, `../holm-spread/`) and neighbours that are alike (0.4 of the spread inside departments). Both settings were chosen after looking at interval widths in trial worlds, not at passes, so a match is no independent confirmation. Heavier tails did not widen (c)'s interval (1.15 at 1 point).
- **A match is within 15% in width and in SD:** (a) at every gain but 2; (c) at 1 and 1.5 only; (d) at 2 only; (e) up to 0.5; (e-linear) at 0 only. At no single gain do all five match. With no gain, only 22% of datasets have a (c) as wide as the study's.
- **The factor.** Matched or not, each model's deviations from its average gain are multiplied until the median width is the study's; the average gain stays. The SD between departments then agrees within 12%, but is 18% to 24% too large for (d). The ranges use 0.66 to 1.42 times the study's width, and 0.45 to 2.03 for the wide one (`matched_targets.csv`).

## 2. How often a true gain is reported (`matched_power.csv`, `factor_source.csv`)

"True gain" is what the conditions are worth to someone who already knows their average weights. 18 departments, 266 municipalities; 400 datasets a row, 150 for combinations. Percent in which any of the five models passes; Monte Carlo error up to 5 points either way (8 for combinations).

| True gain | **At the study's width** | **Central half** | Wide range | Closer worlds as simulated |
|---|---|---|---|---|
| 0 | **5.5** | 1.2 to 9.8 | 0.2 to 19.2 | 2.5 |
| 0.25 | **12.2** | 9.0 to 15.8 | 5.0 to 24.2 | 12.2 |
| 0.5 | **29.2** | 29.0 to 31.5 | 28.0 to 31.5 | 30.8 |
| 1 | **80.0** | 63.2 to 91.5 | 51.0 to 97.5 | 74.5 |
| 1.5 | **99.8** | 94.2 to 100 | 79.0 to 100 | 96.5 |
| 2 | **100** | 100 to 100 | 99.8 to 100 | 100 |
| 0.5, only in combination | **11.3** | 3.3 to 14.0 | 1.3 to 18.0 | 10.7 |
| 1, only in combination | **21.3** | 14.0 to 24.0 | 10.7 to 25.3 | 20.7 |
| 1.5, only in combination | **46.7** | 40.0 to 54.7 | 32.7 to 60.7 | 42.0 |

**The factor's hidden choice** (computed after, not in the rule). The rule takes a new factor at each true gain, so the noise is the same at every gain. In the simulations it grows, and from 1 point on the factor makes (c), (e) and (e-linear) steadier than simulated; (e-linear) already from 0.25. With one factor per model for every gain:

| Factor taken from | 0 | 0.5 | 1 | 1.5 | 1 point, central half | Departments for 0.5 points |
|---|---|---|---|---|---|---|
| each cell (the rule) | 5.5 | 29.2 | 80.0 | 99.8 | 63 to 92 | 69 |
| the 0.5 cell | 3.5 | 29.2 | 73.0 | 96.8 | 56 to 88 | 69 |
| the 0 cell | 5.5 | 25.0 | 56.5 | 89.5 | 45 to 76 | 142 |

- **The width matters more than the new worlds:** the first worlds, read at the study's width, give 34.5% at 0.5 points and 84.8% at 1. The strong version gives 22% to 24% and 64% to 90%.
- **The published range, 0.70 to 1.31, is the gain a model must show on average to pass 4 times in 5; its low end is optimistic** (`matched_detectable.csv`). For (e-linear), 0.70 there, refitting the models gives 0.95 (0.87 to 1.09) at the study's width, and 1.26 if the noise is left to grow with the gain as it does in the simulations.
  For (c), 1.31 and 1.13 (0.88 to 1.44); for (e), 1.23 and 1.14 (1.05 to 1.42); (d) does not get there within the central half.
- **A best gain of 0.32 or less, as published,** comes up in 61% to 87% of worlds with no gain (77%), 38% to 44% at 0.5 points (41%) and 2% to 11% at 1 (6%). If conditions act only in combination: 56% to 68% at 1 point (62%) and 17% to 35% at 1.5 (29%).

## 3. What would help most (`matched_designs.csv`, `matched_smallest.csv`)

True gain 0.5 points on a straight line, (c) alone, named in advance; percent of datasets with **the interval above 0** at the study's width, central half in brackets. 600 to 1,000 datasets a cell.

| Departments | Today's size | Twice the municipalities | Four times | A second period | A place's own history as baseline |
|---|---|---|---|---|---|
| 18 | 24 (16 to 46) | 34 (19 to 58) | 41 (23 to 70) | 26 (16 to 50) | 77 (52 to 94) |
| 22 | 28 (15 to 55) | 38 (20 to 67) | 55 (32 to 79) | 32 (20 to 59) | 89 (68 to 98) |
| 40 | 54 (32 to 83) | 70 (39 to 92) | 73 (45 to 93) | 57 (33 to 86) | 98 (90 to 100) |
| 80 | 86 (60 to 98) | 90 (67 to 98) | 94 (74 to 99) | 90 (64 to 98) | 100 (100 to 100) |
| **Needed for 80%** | **69 (38 to 135)** | **54 (28 to more than 80)** | **51 (23 to more than 80)** | **62 (35 to more than 80)** | **19 (18 or fewer to 30)** |
| Needed, as simulated | 57 | 45 | 39 | 54 | 33 |

- **A best case for the method:** (c) finds most in these worlds, though it gained −0.01 in the study; the interval alone is an easier test than the study's; the factor for 18 departments is used for every size. On the wide range, today's size needs 23 to more than 240 departments.
- **Under the study's bar no size up to 240 comes near 80%** (at most 62% on the wide range), because the bar is itself 0.5. For a true gain of 1 point the bar works: 44% to 89% at 18 departments (67%), 53% to 93% at 22 (77%), 78% to 99% at 40 (94%).
- **Own history** asks what conditions add once a place's past is known, and is matched to that comparison's own width, 0.59 points. The factor shrinks its noise by a third: 19 departments, against 33 as simulated. There the study does report a gain, +0.64 (`../municipal-history/`), from the same census.

## 4. Whole departments left out, or random folds (`matched_folds.csv`)

| True gain (200 datasets) | Departments left out | Random folds |
|---|---|---|
| 0 | 6.0% (1.5% to 10.0%) | 79.5% (53.5% to 93.0%) |
| 0.5 | 22.5% (22.5% to 25.5%) | 97.0% (85.5% to 100%) |
| 1 | 78.0% (62.0% to 90.5%) | 100% (99.0% to 100%) |

- **With no average gain, by model, random folds:** (e) 79.5%, (e-linear) 48.5%, (d) 15.0%, (c) 3.0%, (a) 0%. In the first worlds any model: 43.5%.
- **Conditions do work inside each department here;** only their average is zero. So a find can be real for a department already known, and no use for a new one.
- The study ran no random folds: the factor of the department folds is used for both.

## Repeated by a second program (`replica/`)

Another Claude agent wrote its own simulation from the study's documents and this check's rule, without opening this folder's code. Its rule came first (its rule is headed 17:40, its first amendment 17:38; file times put the rule first); its report and scripts are in [replica/](replica/REPORT.md). Percent in which any of five models passes, 320 datasets a cell there, **95% intervals** here in brackets:

| True gain | Second program, spread matched to (b)'s 3.45 error | Second program, spread as published | First worlds here |
|---|---|---|---|
| 0 | 1.6 (0.7 to 3.6) | 2.8 (1.5 to 5.3) | 2.5 (1.4 to 4.5) |
| 0.5 | 35.9 (30.9 to 41.3) | 44.1 (38.7 to 49.5) | 37.0 (32.4 to 41.8) |
| 1 | 90.9 (87.3 to 93.6) | 85.0 (80.7 to 88.5) | 82.2 (78.2 to 85.7) |
| 1.5 | 99.4 (97.8 to 99.8) | 99.7 (98.3 to 99.9) | 98.2 (96.4 to 99.2) |
| 1, only in combination | 30.6 (25.8 to 35.9) | 35.0 (30.0 to 40.4) | 19.3 (13.8 to 26.4) |
| 0, random folds | 31.9 (27.0 to 37.2) | 41.9 (36.6 to 47.3) | 43.5 (36.8 to 50.4) |

- **On a straight line the programs agree at the same spread,** at 0, 0.5, 1 and 1.5 points; at 0.5 only barely: 44% against 37%. With the smaller spread the second one finds 1 point more often.
- **Combinations differ:** 31% and 35% there, 19% to 21% here. The likely cause, inferred and not proven, is how the weights of the indexes are drawn: evenly over the conditions there, evenly over all possible indexes here. Drawn as here, its figure goes from 33.0% to 24.5%.
- **Random folds** follow the spread: 41.9% there at the published one, 43.5% here.
- **What it did not test:** the width factor, the closer worlds, more departments, gains of 0.25 and 2, the step signal. So its "8 to 9 times in 10" at 1 point is not adopted.
- **Named in the rule and not done** (added 2026-12-31): the secondary form of a combination, the product of two single conditions (`replica/RULE-replica.md`). It was never run, and the report's own list of what was not replicated leaves it out.
- **Shared, so not tested by agreement:** the study's documents, the definition of a true gain, normal effects, no spatial pattern, conditions without error, equal shares of the signal at both levels. The rule it was given already held a few calibration figures of this check, but no share of passes.
- **The copy:** the report, rule and outputs are as written; its proposals for the README were not all taken. In the scripts only the opening lines and paths changed. Run again here, 8 datasets gave the same numbers within 1e-14 points. The run files, 1 to 2 MB each, are not in the repository; `go.sh` makes the main ones again. `results.csv` was made here from `numbers_A.txt` and `numbers_B.txt`, the shares the second program printed from its run files. `numbers_A.txt` also holds an unfinished reading of the second run, not used.

## Can it be believed?

- **Made again** (`again.csv`): two random datasets of each of the 196 cells, the 71 of amendment 4 included. The same numbers, to 14 decimals.
- **First worlds only.** Planted answers (`planted.csv`): the predictor that knows the weights gains exactly 0 at zero, and 2.00 ± 0.03 at 2 points, passing in 100%. Published figures (`calibration.csv`): the simulated error of (b) is 3.76 against 3.45, of (a) 4.34 against 4.00; ten figures lie inside the middle 90% of simulated datasets, two of them because they were solved for.
- **Same code?** (`same_code.csv`) (a) and (b) equal the study's code. In two single folds, (c) is within 0.17 points of `mgcv` and (d) within 0.16 of the study's code.
- **Searches were shortened to save time.** (d) was tuned on 6 groups of departments, not 17: no visible change (+0.005 ± 0.013 and −0.007 ± 0.009 points; 8 of 160 verdicts differ). (e) and (e-linear) had fewer starting points than the study's 11, and that flatters them a little: with all 11, at a true gain of 1 point, they show 0.09 ± 0.03 and 0.12 ± 0.04 less, and pass in 12 and 14 of 24 datasets, not 14 and 15.

## Limits

- The factor assumes that more noise is more of the same, for all five models and at every design size, and that it leaves the average gain alone.
- (c) has no spatial term here, and the study's has one. Neighbours are groups of 5, not a map. Above 80 departments, folds are 40 groups of departments.
- Assumed throughout: log-odds scale, normal effects with the published spreads, conditions measured without error, new departments like these 18.

## Superseded: the first version

**Kept for the record; do not quote.** Its worlds made (c) steadier than in the study. That was too favourable at 0.5 points and for the departments needed; at 1 point the figure at the study's width is nearly the same.

| True gain | 0 | 0.25 | 0.5 | 1 | 1.5 | 2 |
|---|---|---|---|---|---|---|
| Any model, 95% interval (`power.csv`) | 2.5 (1.4 to 4.5) | 12.5 (9.6 to 16.1) | 37.0 (32.4 to 41.8) | 82.2 (78.2 to 85.7) | 98.2 (96.4 to 99.2) | 100.0 (99.0 to 100.0) |

- **Departments for 0.5 points:** about 40 (`designs.csv`: 79.0% at 38, 81.2% at 40). **Combination, 1 point:** 19%. **Random folds with no gain:** 43.5%, against 3.5% (`folds.csv`); `folds_same_false_finds.csv` sets both to 5%.
- **Not run again:** the noise-removed designs, and the screen at 1 point, 150 datasets each. Read the screen for its order: step 56%, department share times 1.5 70%, today's world 82%, no size pattern 95% (`power.csv`).
- **In the tables only until 2026-12-31.** The rule asked for these; all are from the first worlds and were not run again:
  - Departments needed also depend on the form of the signal. With (c) alone, 0.5 points and 40 departments, the interval is above 0 in 58% of datasets if the gain comes as a step, and in 97% without the size pattern. The study's 0.5-point bar is passed in 11% and 90% (`designs.csv`).
  - With the listing noise removed, or half of all municipal noise, the interval is above 0 in 83% and 83% at 40 departments, and in 49% and 56% at 18. The bar is passed in 51% and 63%, and in 36% and 45% (`designs.csv`).
  - Other true gains (`power.csv`, any model, passing the bar): a step is reported in 22% at 0.5 points and 80% at 1.5; a combination in 7% and 43%. Without the size pattern 67% report 0.5 points, and 20% a gain that is not there.
  - Random folds with no gain: 39% for (c) with the department's own effect, and 44% for any model with intervals by municipality (`folds.csv`).
  - With both kinds of folds set to 5% false finds, the best of the five finds 0.5 points less often in random folds: 20.0% against 41.5%. For (c) alone it is the other way: 80.5% against 70.5% (`folds_same_false_finds.csv`).

## Files and method

**Method:** Monte Carlo simulation with common random numbers; binomial GLM; Gaussian multilevel model on the empirical logit, REML on a grid; gradient boosting; Gaussian process with an ARD squared-exponential kernel (L-BFGS-B); leave-one-department-out and random 18-fold cross-validation; percentile cluster bootstrap, 2,000 draws; scaling of deviations to the study's interval width; Wilson intervals.
**Run it** from the project folder (needs `numba`, not in the study's pinned packages): `run.py quick` takes under a minute. `calibrate.py`, `run.py all WORK` (127,050 datasets, about 5 hours with 4 processes), `tables.py WORK`, `matched.py WORK`, `run.py again WORK`, `shape.py` and `same_code.py` (R) make every table again.
The single datasets are not in the repository: 38 MB, which `run.py all WORK` writes. `power_world.py` and `power_models.py` hold the world and the models; `settings.json` the calibration.
