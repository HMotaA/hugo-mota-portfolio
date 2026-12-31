# Rule: did every published fit reach its best answer? (committed before any result, 2026-12-26)

Part 4's `bam(..., method = "fREML", discrete = TRUE)` lost its department SD (0.02 instead of 0.60) and reported
convergence
(`docs/checks/part4-variance`). This check asks the same of every other published fit. "Reported convergence" is never
evidence here.

**Known before:** all published results; the Part 4 correction; `docs/checks/replication-2` (theme models with a map
term equal to a second
program; Gaussian process folds 6 and 14 below their best; the full-covariance BIC at 4 types not at its best; early
stops in a few sign shares).

## The fits

Found by `inventory.py` (a search for fitting calls in `src/`, `docs/checks/` and `scripts/`); it fails if a file with
such a call is not named here.

| Group | Files | Tool | Check |
|---|---|---|---|
| Part 2, 12 theme models, all data | src/part2.py, src/glmm.R | mgcv `gam` REML | A |
| Part 2, 200 department subsets of each | src/part2.py, src/glmm.R | mgcv `bam` fREML | B |
| All-themes model and its map version; theme models with a map term, 2 graphs | src/spatial.py, src/spatial.R | `gam` REML | A |
| 200 subsets of the map models (src/spatial_refits.py) | src/spatial.R | `gam` REML | reuse replication-2 |
| Prediction (c), 18 folds | src/glmm_pred.R, src/predict_glmm.py, src/compare.py | `gam` REML | A |
| Prediction (a), (b) | src/predict_base.py, src/compare.py | statsmodels GLM (IRLS) | C |
| Prediction (d) boosting | src/predict_ml.py, src/predict_ml_posthoc.py | scikit-learn | no optimum claimed |
| Prediction (e), both versions, and its seeds | src/predict_ml.py, src/seed_check.py | scikit-learn GP | D |
| Step 9, 4 test departments | src/step9.py | as (a) to (e) | training side only |
| Residual checks | src/residual_checks.py | least squares | closed form |
| Sensitivity runs | src/sensitivity.py (through src/part2.py and src/compare.py) | as above | A, B, D |
| Error budget refit | scripts/m4_subset_check.py (src/budget_run.py) | as Part 2 | covered by A and B |
| Part 3 municipalities | src/gmm_types.py, src/types_muni.py, src/gmm_full_check.py, src/seed_check.py | scikit-learn `GaussianMixture` | D |
| Part 3 households | src/lca.py, src/household_types.py, src/household_types_run.py, src/lookalikes.py, src/lookalikes_run.py, part3_households/leave_one_department_out.py | the study's EM | D |
| Part 4 | src/part4_coef.R, src/part4_glm.R, src/part4_folds.py, src/part4_final.py, src/part4_outputs.py, src/part4_robust.py, src/part4_locked.py, src/part4_score.py, src/part4_ml.py (src/part4_addback.py, src/part4_bakeoff.py) | `bam` fREML discrete; GLM; boosting; MLP | E |
| cluster-intervals | cluster-intervals/part2_departments.py, cluster-intervals/slopes.R, cluster-intervals/part4_departments.py, cluster-intervals/part4_fit.R | `gam`; `bam` discrete | A, B, E |
| bias-analysis | bias-analysis/bias.py, bias-analysis/fitter.py | own Newton fitter; `bam` | A, B |
| interval-coverage | interval-coverage/run.py, interval-coverage/fitter.py, interval-coverage/extend.py, interval-coverage/stress.py | own Newton fitter | B on simulated sets |
| people-target | people-target/people.R, people-target/people_target.py, people-target/addendum.R, people-target/addendum.py | `gam`, `bam`, Poisson and negative binomial | A, B |
| municipal-history | municipal-history/associate.py, municipal-history/predict.py, municipal-history/quality.R, municipal-history/quality.py, municipal-history/common.py, municipal-history/falsify.py, municipal-history/hostile_review.py, municipal-history/stress.py, municipal-history/recompute.R | `gam`, `bam`, GP, GLM | A, B, C, D |
| theme-gains | theme-gains/gains.py, theme-gains/recompute.R | GLM | C |
| urban-shape | urban-shape/run.py, urban-shape/shape_lib.py, urban-shape/extra.R, urban-shape/plants.py | `gam`; own PQL | A |
| types-stability | types-stability/two_types.py | `GaussianMixture`, 5 starts | D |
| undercount | arithmetic only, no fit | | none |

Not published fits, so not checked: the second programs and hand checks (replication/laml.R, replication/part2.R,
replication/prediction.R,
replication/stability_types.py, replication/starts_types.py, replication-2/compare_spatial.py,
replication-2/diagram.R, replication-2/gp.R,
replication-2/gp_optimum.R, replication-2/laml.py, replication-2/mgcv_check.R, replication-2/sensitivity_gp_starts.R,
replication-2/sensitivity_gp_study.py, replication-2/sensitivity_themes.py, replication-2/spatial.py,
replication-2/trace_mgcv.R,
replication-2/trace_optimum.py, replication-2/trace_signs.py, part4/audit_checks.py, part4/recal_warnings.py), the
correction itself
(part4-variance/assemble.py, part4-variance/final.R, part4-variance/fit.R, part4-variance/validate.R), the R wrapper
src/rlog.py, and the
extraction readers (src/eval_svm_baseline.py, a scanned-digit baseline outside the emigration models).

## The checks

- **A. Mixed models.** Repeat the published call, read every variance component and the criterion. Then maximise the
  same criterion, the Laplace
  approximate restricted likelihood, with a program written for this audit (`laplace.py`: penalised Newton for the
  coefficients; Nelder-Mead over the log SDs from
  the published values, from spread starts and from the best points of a grid that includes SDs near 0). Compare the
  criterion at the published SDs with the best one.
- **B. Families of refits.** The same comparison for each refit, with the fast compiled fitter of
  `interval-coverage/fitter.py` where it applies, its
  best over several starts. The published summary (sign share, jackknife interval, Holm) is recomputed from the best
  fits.
- **C. Convex fits** (GLM). One optimum exists; the score (gradient) at the published answer must be 0 to rounding.
- **D. Mixtures, latent classes, Gaussian processes.** Many more random starts; compare the best log-likelihood.
- **E. Part 4.** Development data only (`~/gtm-work/part4-departments/train.csv`). What needs a sealed file is
  `not_checked`, with what can be said about it.

## What counts as wrong

- **Criterion:** the published fit is `wrong` if a better one exists by more than **0.1** units (log-likelihood or
  restricted log-likelihood) for mixed models and
  Gaussian processes, and by more than **1** unit for mixtures and latent classes. The gap is always given. A gap
  under the limit is `ok`.
- **SD:** when the criterion agrees within the limit but an SD differs by more than 5% and by more than 0.01, the
  verdict stays `ok` and the note says the criterion is flat there.
- **Families:** `wrong` if any refit is beyond the limit; the note gives how many and what changes in the published
  number.
- **Consequence, always separate from the verdict:** the published coefficients, intervals, Holm results, shares or
  errors that change beyond their last printed digit, or "none".
- An SD near 0 is not a fault by itself: it is one only if another SD scores better.
- `bam` without `discrete` maximises the restricted likelihood of a working model, not the Laplace one. Its SDs are
  judged on the Laplace criterion with the same 0.1 limit.
- Nothing is called checked unless it was run. Reused evidence is named as reused.

## Can the check fail?

Planted faults, each of which must be called `wrong`, beside a clean look-alike that must be `ok`:
1. the usual `bam(fREML, discrete = TRUE)` on simulated municipalities split into many sparse rows (the likelihood is
   the same as unsplit, so check A applies);
2. a published theme model with its department SD set to 0.02;
3. a mixture, a latent class model and a Gaussian process stopped at a single poor start.

## Limits kept

Department codes of the four set-aside departments are filtered out inside any query; no sealed file is opened; only
aggregates are printed or saved.
The household patterns file is sealed, so the counts for check D are rebuilt from the raw 2018 files for the 18
development departments only, in memory.

## Clarification 1 (2026-12-26, before any mixture was refitted)

The likelihood of a Gaussian mixture has no upper bound: a type that shrinks onto a few municipalities scores ever
higher. So "better" counts only between
answers whose smallest variance is at least 0.001 (inputs are in standard deviations). Better answers below that limit
are counted in the note, not in the verdict.

## Clarification 2 (2026-12-26, second round: committed before any of its results was read)

The first round left 178 fits `not_checked`. The second runs those that need only the 18 development departments. The checks,
limits and criteria above stay as they are. **Known before:** the first round's results and `docs/checks/part4-robustness`.

- **Part 4's side runs, new fits (P4R-sin, P4R-sens, P4R-ext, P4R-b):** `side_runs.py` computes the exact criterion of `part4.py` on the cells of
  `docs/checks/part4-robustness/cells.py`, at the published SDs and at the best ones. Two starts: the published SDs, and 0.05 and 1.2 (department
  nearly lost). Limit 0.1. P4R-b is a family of 20 fits: `wrong` if any is over the limit.
- **Part 4's side runs, first published fits (P4-no-addback, P4-sensibilidad, P4-extended, P4-run-b):** the published `bam` call is repeated on
  the same development cells, without opening a sealed file. `wrong` over 0.1, and `corrected` only if the page already carries the
  new fit. The published draws of run (b) cannot be rebuilt, so its repeat is on the 20 new draws. It says how often the call
  fails, not whether the published 20 did, and the row stays `not_checked` with that number.
- **The 200 Part 4 refits (P4-refits):** the published call and the exact search on the first resamples, as many as time allows, in order.
- **Models with a map term, other bases, prediction folds, leave-one-department-out refits:** checks A, B and D as written. One row per fit; the
  leave-one-out refits are one family per printed interval.
- **Step 9:** only the training side, which reads the 18 departments. The effect on the scored side is unknown and is said so.
- **Part 2's 200 subsets:** the published `bam` call on the remaining subsets, the main run first. A row says how many were repeated.
- **Three household types:** as `mixtures.py homes_ari` was written in the first round, before any result: the 0.8 test is redone with better refits.
- **Stopping:** the order is fixed (the list above, with the other bases before the map terms). Whatever is not done by 19:15 stays
  `not_checked` with that reason. No fit is skipped because of what another one showed.
- **No optimum to compare with** (boosting, neural network, mixtures whose published answer is degenerate) stays `not_checked`, and so
  does everything that needs a sealed file or the 4 set-aside departments.

**Addition, 2026-12-26 18:05, before any refit it names was run.** Known by then: the other bases, the side runs up to b_11, and 31 of the 54 folds of
the sensitivity runs (no gap in any new fit; the published side runs had lost their department effect).
- **The 200 subset refits with a map term (SPATIAL-sign-shares)** also need only development data. `docs/checks/replication-2` found five of
  them stopped early by more than 0.1. Those are repeated first, then every fiftieth subset for the 10 models and 2 graphs. The family is `wrong` if any
  is over 0.1, and `corrected` if the page already carries the better share.
- **Stopping time:** 19:40 instead of 19:15, because the run was interrupted (moved again, to 19:55, after a second interruption).

## Clarification 3 (2026-12-26, 22:40, after a second reader's check, before the runs it names)

**Known by then:** the second reader refitted 13 fits with their own code and found one missed fault: GP-MH-e_lineal-20 can score 0.141 more than published, where the
41 starts here found 0.014. So "no better answer found" depends on the number and the range of the starts.
- **Every Gaussian-process fold still called `ok`** is searched again from 100 more starts: 50 in the range of the first search, 50 random over the whole range the study
  allows (each length 0.01 to 1,000, signal 1e-5 to 1e5, noise 1e-6 to 10). Limit 0.1 as before. The number of folds that change is reported whatever it is.
- **Wording:** a fit is at the "best of N starts", never at "the best".
- **Disclosure: the stopping time was not kept.** Clarification 2 said 19:40, then 19:55. A power cut stopped the work at 19:09, and it went on from 20:56 to 21:58. The
  results of that time (map terms of people-target and urban-shape, step 9, part of the Gaussian processes and of the refits) were made after the time written in this rule. None was left out because
  of what it showed.

## Files that came later (note of 2026-12-29; it plans no new fit and changes no result)

These 29 files hold a fitting call and were added after this rule was committed (2026-12-26, 12:37), so the plan above does not cover them. The 8 with a star are
named in `fits.csv`; the README of each folder says how its fits were checked. `inventory.py` reads the names here and stops at a fitting file that this rule does not name.
- **2026-12-26:** `src/fits.py`, `scripts/fit_gate.py`, `part4-coverage/fitter.py`*, `part4-jackknife/part2.py`, `part4-jackknife/second.py`, `part4-replication/compare.py`,
  `part4-replication/fitter.py`*, `part4-replication/prove.py`, `part4-replication/run.py`, `part4-robustness/fragility.py`, `part4-variance/search.R`*.
- **2026-12-27:** `finding3/fits.py`, `finding3/hier.py`*, `finding3/verify.py`.
- **2026-12-28:** `committee/common.py`, `committee/fitter.py`*, `gp-starts/fast.py`, `gp-starts/run.py`*, `part3-lean/confirm.py`, `part3-lean/homes.py`*, `part3-lean/munis.py`*,
  `part3-lean/plant.py`, `part3-lean/report.py`, `rates-coverage/calibrate.py`, `rates-coverage/engine.py`, `rates-coverage/map_lift.py`, `rates-coverage/prove.py`.
- **2026-12-29:** `map-refit/count.py`, `map-refit/prove.py`.
- **2026-12-30, five more** (added that day; not in the 29): `holm-spread/multilevel.py`*, `holm-spread/second_fit.R`*, `holm-spread/study.py`, `holm-spread/spread.py`, `holm-spread/compare.py`.
- **2026-12-30, one more** (added that day; not in the 29): `rates-intervals/trial.py`.
- **2026-12-30 (two more, 31 in all):** `misread-stress/findings.py`, `misread-stress/run.py`; they refit the published models on inputs with planted errors.
- **2026-12-30, one more, 38 in all:** `cluster-intervals/random_slope.py`, which runs `cluster-intervals/slopes.R`, a script of the plan, for two checks; it fits nothing new. (The line above was written on another branch, so its 31 leaves out the six before it.)
- **2026-12-30, two more** (added that day; not in the 29): `design-power/power_models.py`, `design-power/same_code.py`. They fit simulated data only: the page gives how often a planted gain is found, never an estimate for real places.
- **2026-12-30, two more** (added that day; not in the 29): `design-power/replica/proc.py`, `design-power/replica/check2.py`. The second program of that check: simulated data only, never an estimate for real places.
- **2026-12-30, two more, 44 in all** (added that day; not in the 29): `fold-graph/graph_fits.py`*, `fold-graph/second_start.R`*, model (c) with its graph triangulated again in each fold.
- **2026-12-30, three more, 47 in all:** `neighbour-intervals/methods.py`*, `neighbour-intervals/second_fit.R`*, `neighbour-intervals/intervals.py`; the same spatial model fitted by two programs, and the script that runs the first.
- **2026-12-31, one more, 48 in all:** `neighbour-intervals/audit/mysim.py`*, the cold auditor's second program for the same spatial model.
