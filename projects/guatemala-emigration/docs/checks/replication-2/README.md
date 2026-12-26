# Second independent replication: map terms, Gaussian processes, detectable gain (2026-12-26)

Covers three things the first replication (`../replication/README.md`) left out. Code and results were committed
(`b40d110` to `49256f2`) before any published table or results document was opened; comparisons came after. The study fits
the map models in R `mgcv` and the Gaussian process in scikit-learn. Here the map models are written from the likelihood up
in Python (`laml.py`, no `mgcv`) and the Gaussian process in base R (`gp.R`).

## Result

**Every published verdict checked here was reached again.** Two published numbers differ for a reason other than
random draws: the k = 5 estimates (a 100 km cap the rule does not clearly ask for) and the all-inputs Gaussian process
(its optimiser stopped early in 2 of 18 folds). Neither changes a verdict.

### 1. Theme models with a map term

| Finding | Graph | Published | Blind | With the study's cap and subsets |
|---|---|---|---|---|
| Urban share | Delaunay | -0.2778 (sign kept 100%) | -0.2778 (100%) | -0.2778 (100%), held |
| | k = 5 | -0.2714 (100%) | -0.2729 (100%) | -0.2714 (100%), held |
| Education | Delaunay | 0.1969 (100%) | 0.1969 (100%) | 0.1969 (100%), held |
| | k = 5 | 0.1433 (99.5%) | 0.1429 (99.5%) | 0.1433 (99.5%), changed |
| Border distance | Delaunay | -0.1876 (91.5%) | -0.1874 (93%) | -0.1874 (91.5%), changed |
| | k = 5 | -0.1802 (93.5%) | -0.2063 (96%) | -0.1801 (93.5%), changed |
| Earlier emigration | Delaunay | 0.3294 (96%) | 0.3294 (98%) | 0.3294 (97.5%), changed |
| | k = 5 | 0.2000 (90.5%) | 0.2207 (90.5%) | 0.1999 (90.5%), changed |
| Capital distance (not a finding) | Delaunay | 0.5634 (100%) | 0.5635 (100%) | 0.5635 (100%), stable |
| | k = 5 | 0.6276 (100%) | 0.5859 (100%) | 0.6276 (100%), stable |

- **All 24 rows (12 terms, 2 graphs):** blind, 24 of 24 "stable or not" verdicts agree. With the study's cap and subsets
  (`compare_spatial.csv`), the largest gap is 0.00016 in an estimate and 0.00005 in a standard error; 20 of 24 sign shares are equal.
  The other four differ by 1, 1, 3 (earlier emigration, Delaunay) and 14 refits of 200 (Maya share, k = 5, whose estimate is -0.002).
  Their cause was not traced; no sign share crosses 80%.
- **"Lose their signal":** border distance and earlier emigration do on both graphs, education only on k = 5, urban share on
  neither. The same as published.
- The study reads capital distance as spatial confounding, not a finding. This run shows only that the number is right.

### 2. Gaussian processes (main error in points; gain over (b))

| | Error | Gain (95% interval) | Slope | Coverage | Calibrated |
|---|---|---|---|---|---|
| (e) published | 3.95 | -0.51 (-1.26 to 0.01) | 0.06 | 0.786 | no |
| (e) blind, noise as scikit-learn would take it | 3.90 | -0.46 (-1.25 to 0.09) | 0.05 | 0.812 | no |
| (e) noise rescaled (what the study does), 41 starts | 3.91 | -0.46 | 0.04 | 0.812 | no |
| Linear mean, published | 3.13 | 0.32 (-0.13 to 0.72) | 0.76 | 0.835 | no |
| Linear mean, blind | 3.22 | 0.23 (-0.26 to 0.66) | 0.63 | 0.831 | no |
| Linear mean, noise rescaled, 11 starts | 3.12 | 0.32 (-0.13 to 0.70) | 0.77 | 0.842 | no |
| Linear mean, noise rescaled, 41 starts | 3.12 | 0.32 | 0.77 | 0.842 | no |

- **No Gaussian process beats (b)**, with any of 4 seeds; none is calibrated. Blind errors over the seeds: (e) 3.83 to 3.90, linear
  mean 3.13 to 3.22. Published over its seeds: linear mean 3.13 to 3.20.
- **Length-scale rule:** the same three inputs pass (border distance, capital distance, earlier emigration): 18 of 18 folds each
  here, 18, 17 and 17 published. The published fold 14 is the difference, see B3.
- (a) to (d), rerun with the first replicator's code, are unchanged.

### 3. Detectable gain (points, at 80% power)

| Model | Published | Blind, 4 seeds | On the study's own errors, 4 seeds |
|---|---|---|---|
| (a) | 0.80 | 0.77 to 0.80 | 0.77 to 0.80 |
| (c) | 1.31 | 1.27 to 1.30 | 1.27 to 1.30 |
| (d) | 1.10 | 1.06 to 1.14 | 1.06 to 1.14 |
| (e) | 1.23 | 1.14 to 1.27 | 1.13 to 1.24 |
| Linear mean | 0.70 | 0.72 to 0.74 | 0.69 to 0.71 |

The reading holds: every detectable gain is above every observed one. The published "0.70 to 1.31" moves by up to 0.10 with the
seed, so one decimal (0.7 to 1.3) is what 1,000 samples support.

## Discrepancies and their cause

| | Where | Cause | Class |
|---|---|---|---|
| B1 | k = 5 estimates, up to 0.04 | The study also drops the one k = 5 edge over 100 km. The pre-registration states the cap for the Delaunay graph and names "k = 5 nearest" without it | ambiguous rule |
| B2 | Linear-mean process: 3.22 against 3.13 | Amendment 3 gives the noise as `alpha = 1/(k+0.5) + 1/(N-k+0.5)` with `normalize_y = True`. scikit-learn does not rescale `alpha`, so taken literally the noise is in the wrong units. The study divides it by the target's variance, which is right but not in the rule | ambiguous rule; code departs from its letter, correctly |
| B3 | (e): 3.95 against 3.91; coverage 0.786 against 0.812 | In folds 6 and 14 a better optimum exists than the published one, by 1.0 and 6.8 log-likelihood units (`gp_optimum.R`). In the linear-mean version the published fit is best everywhere, and beats my 41 starts in fold 16 by 1.1 | optimiser |
| B4 | Sign shares in the blind run | Another draw of the 200 subsets | seed |
| B5 | Detectable gains | Other random draws, and B2 for the linear mean | seed |

**Coverage of (e):** at the better optimum it is 81.2%, inside the 80 to 97% limits, where the published 78.6% is outside.
(e) stays miscalibrated because its slope is 0.04, but "its intervals are too narrow" is an optimiser result.

## Sentences that would remove the ambiguities

1. **Graph:** "The 100 km cap applies to both graphs: the k = 5 graph keeps 832 of its 833 edges."
2. **Noise:** "`alpha` is divided by the variance of the training target, because scikit-learn does not rescale it when
   `normalize_y = True`."
3. **Optimiser:** "Use enough restarts that two seeds reach the same likelihood within 0.1 in every fold; report the folds that do not."
4. **Kernel settings:** "The constant starts at 1 with bounds 1e-5 to 1e5; the noise starts at 0.1; the length scales start at 1."
5. **Map term by theme:** the pre-registration asks for a map term in the all-themes model only. "The ten theme models are also refitted
   with the map term, as a sensitivity computed after" is in `docs/rule-spatial-stability.md`, not in the files a reader is sent to first.
6. **Split graphs:** "When a refit's graph splits, each piece keeps its own free level."

## Guesses made before opening anything

1. Map models: each theme model plus an intrinsic map term with its iid term; edges among the municipalities that stay are kept in a refit;
   each piece of a split graph has a free level; "loses its signal" means the 95% interval includes 0.
2. The k = 5 graph is used as filed, without a cap (B1).
3. SD with n, and department means of the adjusters in the earlier-emigration model: both settled by the first replication. The
   strict reading (no means) is also in `spatial_coefficients.csv` (`strict_prereg`): earlier emigration then loses its signal on both graphs too.
4. Gaussian process: noise taken literally, with the rescaled version run beside it as a variant (B2); constant bounds 1e-5 to 1e5; all
   parameters start at 1; restarts drawn log-uniformly within the bounds; the predictive SD leaves out the held-out municipality's own sampling noise.
5. Own seeds throughout; numpy's streams are not available in R.

## Not done, and why

The Mac restarted at 09:14 and the first version of this code, uncommitted, was lost; it was rewritten and the scope cut to the three
parts above. **Not replicated:** Moran's I and the residual checks; the causal diagram's independences; the three sensitivity runs; the
Part 3 seeds. An `mgcv` cross-check of `laml.py` was started and stopped for time; the published `mgcv` estimates serve instead.

## Disclosures

- `README.md` and the rule files, which the task allowed, already said which findings lose their signal, the best gain (0.32), the
  detectable range (0.70 to 1.31) and observed gains of 0.19 to 0.32. No setting was changed to approach them.
- A partial run of the lost first version had shown eight of the map estimates (urban share, education and both distances) before the rewrite. The model did not change.
- While comparing, a listing of `reports/semillas/` printed about 50 municipal rows (counts and predictions already in this
  repository) to the working session. Nothing municipal was saved here.
- (a) to (d) and the data preparation reuse the first replicator's code, so they are not independent of it.

## Run it

From this folder: `../../../.venv/bin/python spatial.py` (5 minutes), `Rscript predict.R` (23 minutes), then
`compare_spatial.py` (3 minutes) and `Rscript compare_mde.R`, 3 processes each. `gp_optimum.R 40` (9 minutes) also needs the published length scales
as a small table (`fold, lin, input, ls`) taken from `reports/prediccion/ajustes.json`.
