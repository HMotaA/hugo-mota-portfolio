# Did every published fit reach its best answer?

Part 4's `bam` lost its department effect and still said "converged" (`docs/checks/part4-variance`). This check asks
the same of the other
published fits. The rule (`RULE.md`) was committed before any result. Every fit is one or more rows in `fits.csv`.
All of it is descriptive, computed after the published results. Only the 18 development departments were read. No
published page was edited.

## Answer

- **Part 2 (theme models), its slopes by department, and this morning's mixed models: no fault found in any fit that
  was run.** The 12
  theme models give the same standard deviations (SD) and estimates to four decimals.
- **Prediction: the multilevel model (c) and the GLM are at their best in all 18 folds.** The Gaussian process (e)
  stops short in folds 6
  and 14, by 1.0 and 6.8 units, as `docs/checks/replication-2` had found; its verdict stays.
- **Part 3, municipalities: wrong.** The two published types are not the best two-type answer, and neither are the
  three-type one and the
  full-covariance ones at 2 and 3 types. This changes statements on the page (below).
- **Part 3, households: the fits stop early, and nothing published in the text changes.** The choice of 3 types stands.
- **Part 4: 15 of the 18 held-out fits and 6 of the 19 fits behind the recalibration had lost their department
  effect.** With all of them
  corrected, logistic regression still wins, and is better calibrated than published.

## Methods, by exact name

- **Mixed models (`laplace.py`, `mixed.py`).** The published `mgcv` call is repeated and every SD is read. The same
  criterion, the Laplace
  approximate restricted likelihood (REML), is then maximised by a program written for this check: penalised Newton
  for the coefficients,
  Nelder-Mead for the log SDs, from the published SDs, from spread starts and from the best points of a grid that
  includes SDs near 0.
- **Families of refits (`families.py`).** The compiled fitter of `interval-coverage/fitter.py`, best of five starts,
  two of them with SDs near 0.
  The columns of `fits.csv` hold the worst refit among those repeated with the study's own call; the intervals in the
  note use every refit.
- **Part 4 (`part4.py`).** The published `bam(method = "fREML", discrete = TRUE)` call is repeated on the development
  cells. The exact Laplace REML
  of the same model is then computed from all 2,278,657 cells, without rounding, and maximised by Nelder-Mead from two
  or three starts.
- **Municipal types (`mixtures.py`).** scikit-learn `GaussianMixture`: 1,000 starts (diagonal) or 300 (full
  covariance), half from k-means and half
  from random rows, tolerance 1e-8. A better answer counts only if its smallest variance is at least 0.001 (RULE.md,
  clarification 1).
- **Household types (`mixtures.py`).** Latent class analysis by my own EM, 200 starts; the best run until 200 steps
  together gain under 0.001. The
  pattern counts were rebuilt in memory from the raw 2018 files with a department filter inside every read; the
  published BIC came back.
- **Gaussian processes (`gp.py`).** Own marginal likelihood, L-BFGS-B, the published answer and 40 more starts.
- **Plain GLMs (`convex.py`).** One optimum exists; the score and the Newton decrement are computed at the published
  answer.
- **Can it fail? (`plant.py`, `plant.csv`).** The usual `bam` call on made-up municipalities split into 1,512,000
  sparse rows says "converged" with a
  department SD of 0.002 (0.549 on the same data unsplit; best 0.550), and the check calls it wrong by 30.8 units. A
  lost SD, a mixture, a latent class
  model and a Gaussian process cut short are also caught, and each clean look-alike passes. The Gaussian process had
  no separate look-alike.
  **The first version of the two mixture plants failed** (`plant_first.csv`): with 4 types the best answer is
  degenerate, so the check could not see the fault, and
  the "clean" example, the published two types, was itself wrong. I moved both to made-up data and withdrew my
  verdicts on every degenerate mixture.

## What is wrong, and what changes

### Municipal types (`docs/results-part3-municipios.md`)

| | Published | Best answer found |
|---|---|---|
| Two types, log-likelihood | −3,495.3 | −3,484.0 |
| Sizes | 158 and 108 | 95 and 171 |
| Agreement with the published split (ARI) | | 0.27 |
| Households with an emigrant, low and high type | 2.87% and 6.03% (ratio 2.11) | 2.36% and 5.37% (ratio 2.28) |
| Median stability in 200 refits (bar 0.8) | 0.84, passes | 0.28, fails |
| Agreement of the diagonal and full-covariance splits (bar 0.8) | 0.81, "the split holds" | 0.59, does not hold |
| Three types, log-likelihood | −3,134.0 | −3,089.5 (ARI 0.28 with the published) |

- **The better split isolates 95 municipalities where few people are Maya (median 1.3%, highest 14%) or speak a Mayan
  language
  (0.7%, 7%).** Its smallest variance is
  0.002, so it is a tight group. If a type must have every variance over 0.01, the best two-type answer is almost the
  published one (1.1 units
  better, ARI 0.90), and the published three types are the best. So the published split is a real second-best answer,
  not nonsense.
- **It explains an oddity on the page:** a quarter of the 1,500 fresh refits scored 0.25 or less, because refits jump
  between these two answers.
- **The refits stop short too:** 134 of 200 at two types, 83 at three and 22 at four stop more than 1 unit below a
  better answer. With better
  refits the median agreement with the published types is 0.90, 0.52 and 0.74 (published 0.84, 0.71, 0.76).
- **What stands:** no number of types is stable, two is the fallback, and the type with more Maya municipalities has
  more emigration.
- **From 4 types on, the published diagonal answers contain a type with a variance under 0.0001.** These are
  degenerate: their likelihood, and so their BIC, has no
  meaning as evidence for more types. The full-covariance answer at 4 types has a smallest variance of 0.0002.

### Gaussian process (e) (`docs/results-prediction.md`)

With all 18 folds at their best: error 3.95 -> 3.91 points, gain over (b) −0.51 (−1.26 to 0.01) -> −0.47 (−1.22 to
0.06), slope 0.06 -> 0.04, coverage
78.6% -> 81.2%. It still does not beat the simple model. The version with a linear mean is at its best in all 18 folds.

### Household types (`docs/results-part3-households.md`)

The study's EM stops when one step gains less than 1e-8 of the log-likelihood, about 0.1 units here, while many small
steps are left.

- **Main run, k = 3:** 0.7 units short, no pattern changes type. The rule still picks 3 (2018 members as recorded: 4).
- **k = 4 to 9 and most 2018 fits:** 1.3 to 448 units short, so `wrong` by the rule. At k = 4 and 5 no household type
  changes. At k = 7
  the BIC is 632 (2008) and 896 (2018) points too high and 17 of 175 patterns change type (2008). No choice of k and
  no text depends on them.

### Part 4 (`docs/results-part4.md`)

| Logistic regression | Published | Every fit corrected |
|---|---|---|
| Held-out log loss, raw | 0.011137 | 0.011132 |
| Calibration slope (intercept), raw | 0.836 (0.075) | 0.840 (0.105) |
| Log loss, recalibrated | 0.011253 | 0.011217 |
| Calibration slope (intercept), recalibrated | 0.942 (−0.085) | 0.972 (−0.036) |

- **My repeat of the published calls gives every published number back**, so the difference is the fault alone
  (`part4_scores.json`).
- **The winner does not change:** the other two models are still outside the calibration limits.
- **Which fits failed is erratic:** 15 of 18 folds and 6 of 19 inner fits. The slopes for women and for education were
  right; farm work and urban share were wrong.
- **The correction itself holds.** By the exact criterion its full fit is 0.104 units short, and its worst
  leave-one-out fit 0.223 (11 of 18 are over the limit),
  just over the 0.1 limit, so the rule calls them `wrong`. The exact SDs are 0.591 and 0.818, against 0.60 and 0.80,
  and no coefficient of the full fit moves
  by more than 0.007. That README already gives a noise of about 0.1 for its score.

**After this audit (2026-12-26):** the pages named above were corrected the same day, so the rows called `wrong` in the tables below are now `corrected` in `fits.csv`, each with the page and section that carries it.
The counts below are the audit's own, before that.

## `fits.csv`

- `ok`: no better answer beyond the limit. `wrong`: a better one exists. `corrected`: `wrong`, and the page already
  carries the correction
  (Part 4, through `docs/checks/part4-variance`). `not_checked`: not run, with the reason.
- I did not turn a `wrong` into `corrected` because its effect is small. `scripts/fit_gate.py` therefore fails on this
  file until the pages are edited. That is the gate working.
- Criteria are written so that lower is better for mixed models, and higher is better for mixtures, latent classes,
  Gaussian processes and GLMs.

Fits by verdict (one family of refits counts once):

| Group (`fit_id`s) | ok | wrong | corrected | not checked |
|---|---|---|---|---|
| Part 2 | 29 | 0 | 0 | 21 |
| Prediction | 53 | 2 | 0 | 3 |
| Sensitivity runs | 87 | 0 | 0 | 60 |
| Municipal types | 2 | 7 | 0 | 12 |
| Household types | 6 | 13 | 0 | 0 |
| Part 4, published calls | 18 | 6 | 19 | 8 |
| Part 4, the correction (part4-variance) | 4 | 4 | 0 | 0 |
| cluster-intervals | 23 | 0 | 0 | 0 |
| people-target | 58 | 0 | 0 | 49 |
| municipal-history | 51 | 0 | 0 | 20 |
| theme-gains | 1 | 0 | 0 | 0 |
| urban-shape | 15 | 0 | 0 | 5 |
| interval-coverage | 1 | 0 | 0 | 0 |
| bias-analysis | 1 | 0 | 0 | 0 |
| All | 349 | 32 | 19 | 178 |

## Not checked, and why

- **Part 4 runs that need a sealed file:** the extended model (adult schooling), run (b), the sensitivity run, the run
  without the add-back and the
  score on the 4 set-aside departments. They used the same call. The run without the add-back gives education 0.39 and
  urban share −0.247, like the faulty
  fit (0.40 and −0.245) and unlike the corrected one (0.30 and −0.34), so it probably has the fault. That is an
  inference, not a check.
- **The 200 published Part 4 refits:** the same call; `docs/checks/part4-variance` is redoing them.
- **Boosting and the MLP:** no optimum is claimed, so there is none to check.
- **Mixtures whose published answer is degenerate** (4 or more types): no best answer exists.
- **Not run for lack of time; the scripts resume where they stopped:** models with a map term other than the 18
  published prediction folds (the
  Part 2 ones were fitted by another program in `docs/checks/replication-2`, with the same estimates); the prediction
  folds of the sensitivity runs and of
  municipal-history; people-target with other bases and its leave-one-department-out refits; step 9's training fit.
- **Partly checked:** Part 2's 200 `bam` refits without 3 departments: 20 were repeated for the main run and 4 for
  each sensitivity run (worst gap 0.017);
  the sign shares were recomputed from the best fits of all 200: two of 64 move by one subset (labour market), none
  crosses 80%. In cluster-intervals and urban-shape the study's `gam` was repeated for every sixth department only,
  plus the full fit; the best fits cover all
  departments. interval-coverage: 60 sets of each arm. bias-analysis: 20 of the 1,000 draws of each prior set, and not
  its `gam` tipping points.
- **No fit to check:** undercount is arithmetic. Residual checks are least squares.
- The published stability of three household types was not redone with better refits.


## Proposed edits (none made)

1. `docs/results-part3-municipios.md:20-22`: beside k = 2 and k = 3, say that a better answer exists (log-likelihood
   11 and 45 units higher) and that the stability of
   the best k = 2 answer is 0.28, not 0.84.
2. `docs/results-part3-municipios.md:31-34`: "they pass the resampling test" and "partly luck" become: the pass
   belongs to a second-best answer; refits jump between two splits.
3. `docs/results-part3-municipios.md:45-76`: head the section with the best split (95 and 171; 2.36% and 5.37%; ratio
   2.28), and redo its intervals.
4. `docs/results-part3-municipios.md:94`: "the only one that passes the resampling test" no longer holds.
5. `docs/results-part3-municipios.md:197-207`: "the split holds" (0.81) becomes "does not hold at the best answers"
   (0.59).
6. `docs/model-card.md:18,23` and `README.md:47-49`: the same two numbers.
7. `docs/results-prediction.md:29`: (e) 3.91, −0.47 (−1.22 to +0.06), 0.04, 81%, or a note that two folds stopped short.
8. `docs/results-part4.md:24`: after recalibration 0.011217, slope 0.972 (−0.036), as a dated correction. Line 36:
   +0.8%, not +1.0%.
9. `docs/results-part4.md:215-218`: the municipal inputs without the add-back come from the same faulty call; mark
   them as not verified.
10. `src/gmm_types.py`: more starts (at least 300, half from random rows) and a floor on the variance. `src/lca.py`:
    stop on the gain of many steps, not of one.
