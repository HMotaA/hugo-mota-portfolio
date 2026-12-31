# Rule: could the design have found a gain from 2002 conditions? (written 2026-12-30, 13:20, before any simulated result)

Exploratory, computed after the study. A simulation. No real municipal outcome is read. Nothing here goes into the repository.

## What is taken from the study (published development aggregates only)
- 18 departments, 266 municipalities, the 18 department sizes (`errores_departamento.csv`, column `municipios` only).
- Household base rate 3.83%, mean municipal share 5.29%, median 3.26%; MAE of (a) 4.00 and (b) 3.45 (household-weighted 3.39, 2.95).
- `part2_models.csv`, row Earlier: slope 0.717 per SD of z, department SD 0.688, municipality SD 0.845 (log-odds).
- History alone: MAE 2.04. Census-supported unevenness of listing: 90% of municipalities between 22% and 78%.
- Inputs, not outcomes: mean and SD of log households, and the correlation of the 11 conditions between and within departments, from the public 2002 inputs.

## World
logit p_ij = mu + 0.717 z_j + f(X_ij) + u_j + k (log n_ij - mean) + v_ij; households Y ~ Binomial(n_ij, p_ij).
- X: 11 Gaussian conditions with the between and within correlations above. f = linear index; its weights are drawn anew in each dataset, with the same share of the
  department and of the municipality variance explained. What f explains is taken out of u and v, so (b)'s error is the same at every true gain.
- mu and k are solved so that the household rate is 3.83% and the mean municipal share 5.29%. If (b)'s simulated MAE is more than 10% away from 3.45, both SDs are multiplied by one factor to reach it.
- **True gain** = MAE of the best predictor that knows z only, minus MAE of the best predictor that knows z and X, both with true coefficients (medians), in points per municipality, in an endless population.
  It is what the conditions are worth to someone who does not have to learn. What a fitted model realises is reported beside it.

## The study's procedure, own code
Leave one department out; (a) household-weighted mean, (b) binomial GLM on z, (c) multilevel model, fixed part (empirical logit, REML; no spatial term, since the world has no spatial pattern),
(d) gradient boosting with the study's settings and inner tuning, (e) and (e-linear) ARD Gaussian processes. Gain over (b) in pooled municipality MAE; percentile interval from 2,000 resamples of departments.
**Bar:** gain at least 0.5 and lower bound above 0. "Reports a gain" = at least one of the five models passes. Also counted: the interval condition alone.

## Tests the simulator must pass before results are read
1. Planted zero (true gain 0): the known-coefficient predictor's gain over the z-only one is exactly 0.
2. Planted 2 points: that predictor, sent through folds and scoring, averages 2.0 within 3 Monte Carlo errors, and passes the bar in at least 95% of datasets.
3. Own (b), (d), (e), (e-linear) against the study's own functions on simulated data (differences reported).
4. Not fitted, reported as checks: median share, MAE of (a), household-weighted MAEs, correlation 0.52 between departments, SD of the estimated gain (published 0.22 to 0.37).

## Questions
1. True gain 0, 0.25, 0.5, 1, 1.5, 2: share of datasets that report it, any model and each model; the realised gain at which each model reaches 80%, against the published 0.70 to 1.31.
2. Designs with one contender named in advance, (c): departments 18, 22, 40, 80, 160 (more if needed); municipalities per department x1, x2, x4; a second period (persistence solved from history's 2.04);
   listing noise removed; half of all municipal noise removed; own history as the baseline (baseline error 2.04). The signal is held at what is worth 0.5 points today. Two bars: the study's, and the interval alone.
   Smallest design = the smallest on the grid with 80% or more, with its Monte Carlo interval; the search continues in departments until found or 640.
   Stated in advance: with a true gain equal to the 0.5 bar, an estimate falls below the bar about half of the time however large the design, so the study's bar cannot reach 80%.
3. Random 18 folds against department folds: same datasets, all models, plus (c) with the department's own effect, which only random folds allow. Intervals by department and by municipality.
   False find = passing at true gain 0. Power is compared raw, and at a threshold set so that both find 5% at zero.
**The two assumptions that matter most:** a screen changes one assumption at a time at true gain 1 (signal mostly within or mostly between departments, department share of the unexplained spread, heavy tails for
departments, no size pattern, form of the signal: step, product of two indexes). The two whose largest change moves "any model reports it" most are varied over the true gains.

Datasets: 400 per cell for question 1, 200 or more elsewhere, fewer only if the clock demands it (said so). Errors: Wilson 95% intervals for shares, SD/sqrt(n) for means. Seeds: SeedSequence(20261230).
Changes after this point are dated below.

## Amendment 1 (2026-12-30, 13:24; only calibration and code timing seen, plus three trial datasets of true gain 1)
- Calibration as fitted: (b)'s simulated MAE is 3.76, 9% above 3.45, so by the rule nothing is rescaled. The published figures all lie inside the middle 90% of simulated datasets (`calibration_check.csv`).
  A version with the spread times 0.92 joins the screen. The size pattern is part of the municipality spread, not added to it. "Same share explained" applies to what is left after the size pattern.
- (d) is tuned on 6 groups of whole departments instead of 17 single ones, for time. The difference is measured in `fidelity.py`.
- Above 80 departments, folds are 40 groups of whole departments. "Half of all municipal noise" is 0.35 of 0.714 on the squared log-odds scale, the most that leaves the signal room.
- Own-history world: all unexplained spread times 0.55 so that the known-baseline error falls in the ratio 2.04 to 3.45, the baseline known by municipality; there the true gain of 0.5 is on top of history.
- Persistence between periods, solved from history's error: correlation 0.83 of the unexplained part. Two periods are fitted on the mean of their log-odds and scored by the mean of their errors.
- Two assumptions that matter most: chosen by `choose.py` from the screen, by the size of the change in "any model reports it" at true gain 1. The 0.92 spread and the size pattern count like the others.
  Two settings of one assumption (low and high) count as one; if it is chosen, both settings are varied.

## Amendment 2 (2026-12-30, 15:45; after reading questions 1 and 2 and the screen)
- The screen chose the form of the signal and the size pattern. Added, because the answer to question 2 rests on them too: the design grid with (c) under a step signal and without the size pattern.
- Added, because 40 departments passed 80% by less than its Monte Carlo error: a repeat with new seeds and 3,000 datasets at 34, 36, 38, 40, 42 and 44 departments. The repeat is the one to read.
- Added, descriptive: how often no model passes, and how often the best gain is at most the published 0.32, at each true gain (`silent.py`).

## Amendment 3 (2026-12-30, 16:45)
- The run that varies the form stopped at a gain that form cannot reach (2 points, product of two indexes: its ceiling is 1.89), after 50 datasets per cell and before any step cell.
  It is finished at the reachable gains 0.5 and 1.5 (0 and 0.5 without the size pattern), 100 datasets per cell, for the clock.
- `gpcheck.py` added: own and study Gaussian processes differ in some folds, so their likelihoods are compared. `q3more.py` added: question 3 for single models, with intervals.

## Amendment 4 (2026-12-30, 18:05; after all results above, after an outside review, and before any result of the worlds below)
**Why.** The review found that point 4 of "Tests the simulator must pass", the spread of the estimated gain against the study's, was promised and left out of the page, and that it fails.
Checked again: the median width of (c)'s 95% interval over departments is 0.62, 1.00 and 1.29 at true gains 0, 0.5 and 1; the study's is 1.37. For (d) 0.88, 0.95, 1.07 against 1.37. (a) and (e) agree within 15%; (e-linear) is narrower at 0 and wider from 0.5 on.
So every share reported before this amendment is on hold, and is superseded by what follows.

**What was seen before writing this.** The above; the review's own illustration (noise times 1.43: 40 departments 53%, 60 72%, 80 83%); the shape of the study's gains in its committed errors by department and out-of-fold predictions, as totals only:
(c)'s average gain differs between departments with an SD of 1.62 points (simulated 0.6 at true gain 0, 1.1 at 0.5, 1.4 at 1). It moves its predictions as far from (b)'s as in worlds with a gain of 0.5 to 1 (0.71 on the log-odds scale), but only 0.47 of that movement carries over, against 0.87 to 0.94.
Then trial worlds, 60 to 200 datasets each, read for widths, shapes and average gains only; no share of passes was read. Heavier tails do not widen the interval. Weights that differ between departments and neighbours that are alike do.

**The closer world.** Two things are added, each with a published figure of the study behind it:
- Each condition's weight differs between departments, SD 0.235 (`docs/checks/holm-spread/`, 0.166 to 0.326). That part is taken out of the unexplained spread, as far as this goes, so (b)'s error stays the same.
- Groups of about 5 neighbours share 0.4 of the conditions' spread inside departments and 0.4 of the unexplained municipal spread (the published map correlations are 0.18 for the municipal effects and 0.09 to 0.45 for the conditions).
A strong version uses 0.326 and 0.6. Models see neither.

**Tolerance.** A world matches the study for a model at a true gain if the median interval width and the median SD of the gain between departments are both within 15% of the published ones. Every comparison is shown, matched or not.

**Matching what is left.** In each cell of 18 departments and for each model, every deviation of a dataset's gain and of its interval's ends from the cell's average gain is multiplied by one factor, so that the median width equals the target. This changes no average gain. The same factor is used for (c) in larger designs, and for random folds.
For the design with own history as baseline the target is the study's width there, 0.59 (`docs/checks/municipal-history/`, +0.64, 0.35 to 0.94).

**The target is itself noisy.** The study's width is one draw. In the closer world at a true gain of 0.5, the 400 widths of (c) over their median give the typical widths that are compatible with one observed width. Targets: the published width; the published width divided by the 75% and 25% points of that ratio (the central half, the range to quote); and by the 90% and 10% points (wide range, in the table).
All models' targets move together. **The headline is the range over the central half, with the figure at the published width.** No single value is quoted alone.

**Run again:** true gains 0, 0.25, 0.5, 1, 1.5, 2 with five models (400 datasets each); the combination of two indexes at 0.5, 1 and 1.5 (150); the strong version at 0.5 and 1 (200); random folds at 0, 0.5 and 1 (200);
(c) alone with 18 to 240 departments at 0, 0.5 and 1, and with more municipalities, a second period and own history at 0.5 (600 to 1,000, 500 above 80 departments). In the own-history world the SD of the weights shrinks like the rest of the spread.
**Not run again:** the two columns with noise removed, because noise and differing weights now compete for the same spread; the screen of assumptions; the folds set to equal false finds. These stay on the page as superseded.
**Smallest design:** as before, 80% with the interval alone, read between grid points on a straight line, for each target. If it is not reached by 240 departments, the page says "more than 240".

**Correction of a clock time (2026-12-30, 19:25):** the heading of amendment 4 says 18:05. It was written and committed at 17:57 (commit f929c53f), before the first dataset of the new worlds. Nothing else changed.
The time in this note is also wrong: it was written before 19:19, the time of its commit. The commit times are the ones to trust.

## Note after a cold audit (2026-12-30, after all results; no rule above changes)
- "Nothing here goes into the repository", in the first paragraph, no longer holds: the check was brought into the repository the same day.
- `factor_source.csv` is computed after and is not part of any rule. It reads the closer world with one factor for every true gain, where amendment 4 takes a new one in each cell. The headline stays the one that amendment 4 fixed.
- Two datasets of every cell are made again with the code as it stands (`again.csv`).

## Note after a second program (2026-12-30, after all results; no rule above changes)
- A second program, with its own rule and code, repeated part of this check. Its rule, report and scripts are in `replica/`; the page compares the two. It had read this rule before amendment 4, which held a few calibration figures but no share of passes; it opened this check's results only after its own were fixed.
