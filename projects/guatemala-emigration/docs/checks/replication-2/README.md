# Second independent replication: everything the first one left out (2026-12-26)

Covers what the first replication (`../replication/README.md`) left out. For sections 1 to 3, code and results were committed
(`b40d110` to `49256f2`) before any published table or results document was opened. Sections 4 to 7 were added the same day, after
those documents had been read in part; each says what was already known. Comparisons came after the commits, with one slip (section 6). The study fits
the map models in R `mgcv` and the Gaussian process in scikit-learn. Here the map models are written from the likelihood up
in Python (`laml.py`, no `mgcv`) and the Gaussian process in base R (`gp.R`).

## Result

**Every published finding checked here was reached again, except that one seed test in Part 3 is a matter of luck.** The two-type
stability test passed in 2 of my 3 seed runs and failed in 1; the published three all passed. The published verdict (no number of types
passes) does not hang on it. The differences that are not random draws come from rules that leave a choice open and from fits where an
optimiser stopped early: in the study's Gaussian process and `mgcv` refits, and in mine.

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
  No sign share crosses 80%; section 7 traces the cause.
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

### 4. The causal diagram's independences (`diagram.R`, `diagram.csv`)

*Known before: in round 1, 4 of 21 tests fail, 16 are uninformative and 1 passes; in round 2, all 13 are uninformative; effective n runs from 21 to 96.*

**34 of 34 readings agree**, and so do the 34 unadjusted ones (8 failures in round 1). Partial correlations are equal at 4 decimals; bootstrap
p-values differ by at most 0.048 (other draws). I had taken the mean of the two residuals' intra-class correlations; the study takes the larger. The
readings are the same, and with the larger one the effective n agrees within 0.6. **They do depend on that choice:** with the correlation of the
residuals' product, most tests would count as informative (B6).

### 5. Moran's I and the residual checks (`residuals.R`)

*Known before: Moran's I of 0.18 and 0.14, p = 0.001, 728 links, and that every theme model's residuals cluster. The curvature results were not known.*

| | Published | Blind | Match |
|---|---|---|---|
| All-themes model, Delaunay | 0.1819 | 0.1777; 0.1819 with row-standardised weights | yes, with the same weights (B7) |
| All-themes model, k = 5 | 0.1397 | 0.1317; 0.1397 with row-standardised weights and the cap, computed after | yes, the same |
| The 12 theme models | p < 0.05 in 12 | p < 0.05 in 12 | within 0.00005 with row-standardised weights |
| Curvature, 16 tests after Holm | none below 0.05; smallest 0.070 (education) | none; 0.070 | squares within 0.000005 |
| Means by tenth, 160 rows | | 100 rows held another number of municipalities (B8) | within 0.00004 with quantile edges, computed after |

Education and housing come close to a curve (Holm p 0.070 and 0.080), so "no curvature detected" is right and "the form is linear" would be too strong.

### 6. The three sensitivity runs (`sensitivity_themes.py`, `sensitivity_predict.R`)

*Known before: `README.md` says the main findings held. **Slip:** the published numbers were opened by mistake while my last run (prediction models, upper
bound) was still computing and before the finished 2009 to 2018 prediction file was committed. All the code was already committed and was not changed.*

- **Theme models, 48 rows:** estimates equal at 4 decimals; 48 of 48 "changed" readings agree. The four findings hold in the three runs. The same 3
  rows change, all in the upper-bound run: Mayan language in both its models, and age and households.
- **Models (a) to (d):** errors, slopes, coverage and gains equal at the printed decimals; all 12 calibration verdicts agree.
- **No model beats (b)** in any run, here or published. 14 of 15 "changed" readings on gains agree.
- **Gaussian processes** differ by up to 0.17 points of error.

| Run, model | Published error | Study's code, best of 10 and 40 restarts | Mine, 11 starts | Mine, best of 11 and 41 starts |
|---|---|---|---|---|
| Upper bound, (e) | 4.36 | 4.49 (2 folds improve) | 4.53 | 4.49 |
| Without split municipalities, (e) | 3.99 | 3.95 (2 folds improve, one by 6.3 log-likelihood units) | 3.90 | 3.95 |
| Upper bound, linear mean | 3.54 | 3.61 (1 fold improves) | 3.71 | 3.71 |
| 2009 to 2018, linear mean | 2.99 | 2.99 | 3.07 | not run |

For (e), more starts bring both programs to the same error, so the gap was the optimiser on both sides. For the linear mean, 0.10 and 0.08
points remain and were not traced. The one "changed" reading that differs is (e) without split municipalities: the published interval ends at -0.05,
below 0; at the better fits its upper end is 0.00. So "worse than (b)" there is at the edge, not firm.

### 7. Part 3 checks, the `mgcv` cross-check and the sign shares

*Known before: the published seed medians (0.88 to 0.90 for two types, 0.62 to 0.63 for three) and the first replication's finding that the two-type test is
close to a coin flip. The full-covariance result was not known.*

- **Seed runs (`types_seeds.csv`):** two types 0.66, 0.86 and 0.90; three types 0.66, 0.72 and 0.73. By `docs/rule-seeds.md`, any two-type median below
  0.8 counts as "the finding changed": the published seeds say no, mine say yes. About half of the refits (48% to 55%) reach 0.8.
- **Full covariance:** held, as published: agreement 0.813, types of 121 and 145 municipalities, shares 5.78% and 2.81%, best number of types 4. At 4
  types my fits have a BIC of 5,217 and 5,220 (two runs, see the note of 2026-12-30 under "Run it") against 5,401 published, so that column is not at its optimum. Four stays the best.
- **`mgcv` (`mgcv_check.R`):** the 24 estimates and standard errors equal the published ones within 0.000005, and `laml.py` within 0.0002.
- **Sign shares (`trace_signs.py`, `trace_mgcv.R`, `trace_optimum.py`), refits out of 200 that keep the sign:**

| Row | Published | Mine, one start | Mine, best of 7 starts | Cause |
|---|---|---|---|---|
| Maya share, k = 5 | 116 | 102 | 117 | my optimiser stopped at a worse fit in 96 refits; the last refit was not traced |
| Mayan language, k = 5 | 167 | 166 | 167 | the same |
| Earlier emigration, Delaunay | 192 | 195 | 195 | `mgcv` stopped at a worse fit in those 3 refits, by 0.7 to 1.2 log-likelihood units, with the department variance near 0 |
| Services, k = 5 | 176 | 177 | 177 | the same in 1 refit (0.1 units), where the estimate is about 0.001 |

So the better share for earlier emigration on the Delaunay graph is 97.5%, not 96%. No reading changes.

## Discrepancies and their cause

| | Where | Cause | Class |
|---|---|---|---|
| B1 | k = 5 estimates, up to 0.04 | The study also drops the one k = 5 edge over 100 km. The pre-registration states the cap for the Delaunay graph and names "k = 5 nearest" without it | ambiguous rule |
| B2 | Linear-mean process: 3.22 against 3.13 | Amendment 3 gives the noise as `alpha = 1/(k+0.5) + 1/(N-k+0.5)` with `normalize_y = True`. scikit-learn does not rescale `alpha`, so taken literally the noise is in the wrong units. The study divides it by the target's variance, which is right but not in the rule | ambiguous rule; code departs from its letter, correctly |
| B3 | (e): 3.95 against 3.91; coverage 0.786 against 0.812 | In folds 6 and 14 a better optimum exists than the published one, by 1.0 and 6.8 log-likelihood units (`gp_optimum.R`). In the linear-mean version the published fit is best everywhere, and beats my 41 starts in fold 16 by 1.1 | optimiser |
| B4 | Sign shares in the blind run | Another draw of the 200 subsets | seed |
| B4b | Four sign shares on the study's own subsets | Early stops: mine in two rows, `mgcv`'s in two (section 7) | optimiser; my error in two |
| B5 | Detectable gains | Other random draws, and B2 for the linear mean | seed |
| B6 | Effective n of the diagram checks | "The ICC of the residualised pair" can be the mean, the larger or the product's; the study takes the larger | ambiguous rule |
| B7 | Moran's I, 0.178 against 0.182 | The rule does not say that weights are row-standardised | ambiguous rule |
| B8 | Means by tenth | I ranked and split ties; the study cuts at quantiles and keeps ties together. Earlier emigration has one value per department, so its rows moved most (0.28) | ambiguous rule |
| B9 | Two-type seed test | Luck of the draw: `docs/rule-seeds.md` can say "changed" or not on the same data | rule too sensitive to the seed |
| B10 | Published BIC with full covariance, 4 types | 20 starts missed a better fit | optimiser |
| B11 | My first Part 3 seed file | The three replicates shared their random draws; fixed in its own commit, before comparing but after I knew the published medians | my error |
| B12 | Gaussian processes in the sensitivity runs | Early stops on both sides for (e); the linear mean's last 0.08 to 0.10 points are not traced | optimiser for (e); open for the linear mean |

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

7. **Effective n:** "Use the larger of the two residuals' intra-class correlations (one-way ANOVA, adjusted for uneven group sizes)."
8. **Moran's I:** "Weights are row-standardised; the p-value is one-sided (clustering)."
9. **Tenths:** "Cut at the sample deciles; tied values stay together."
10. **Seed test:** "Report the share of refits at or above 0.8 beside the median, and call the test undecided when that share is between 40% and 60%."

## Guesses made before opening anything

1. Map models: each theme model plus an intrinsic map term with its iid term; edges among the municipalities that stay are kept in a refit;
   each piece of a split graph has a free level; "loses its signal" means the 95% interval includes 0.
2. The k = 5 graph is used as filed, without a cap (B1).
3. SD with n, and department means of the adjusters in the earlier-emigration model: both settled by the first replication. The
   strict reading (no means) is also in `spatial_coefficients.csv` (`strict_prereg`): earlier emigration then loses its signal on both graphs too.
4. Gaussian process: noise taken literally, with the rescaled version run beside it as a variant (B2); constant bounds 1e-5 to 1e5; all
   parameters start at 1; restarts drawn log-uniformly within the bounds; the predictive SD leaves out the held-out municipality's own sampling noise.
5. Own seeds throughout; numpy's streams are not available in R.

Tolerances, run times and the second set of type fits on this page were printed by the scripts, not saved in a table.

## Not done, and why


- The test departments (sealed), household types and Part 4 (need the 2018 microdata), and the making of `dataset_dev.csv` itself.
- Not traced: one refit of the Maya share (section 7), and the linear-mean gap in two sensitivity runs (section 6).
- The first version of sections 1 to 3 was lost, uncommitted, when the Mac restarted at 09:14; it was rewritten.

## Disclosures

- `README.md` and the rule files, which the task allowed, already said which findings lose their signal, the best gain (0.32), the
  detectable range (0.70 to 1.31) and observed gains of 0.19 to 0.32. No setting was changed to approach them.
- A partial run of the lost first version had shown eight of the map estimates (urban share, education and both distances) before the rewrite. The model did not change.
- While comparing, a listing of `reports/semillas/` printed about 50 municipal rows (counts and predictions already in this
  repository) to the working session. Nothing municipal was saved here. The later comparisons print only largest gaps and counts.
- (a) to (d) and the data preparation reuse the first replicator's code, so they are not independent of it.

## Run it

From this folder, with 3 processes: `spatial.py` (5 minutes, with the project's Python), `predict.R` (23), `diagram.R`, `residuals.R` and `types_checks.R 2`
(under 1 each; 2 processes, not 3, see the note below), `sensitivity_themes.py 3` (2), `sensitivity_predict.R RUN 3` (13 per run), `mgcv_check.R 3` (16). Second step: `compare_*`,
`gp_optimum.R 40`, `sensitivity_gp_starts.R`, `sensitivity_gp_study.py`, `trace_signs.py`, `trace_mgcv.R`, `trace_optimum.py`. `gp_optimum.R` needs the published length scales as a small
table (`fold, lin, input, ls`) from `reports/prediccion/ajustes.json`; `trace_mgcv.R` needs the study's 200 subsets as a table.

**Correction, 2026-12-30: the command of `types_checks.R`.** This page said `types_checks.R 3`. An outside reader ran that and got other numbers.
- **Cause:** the random draws depend on the number of processes, because each process gets its own stream (R's `mclapply` with L'Ecuyer-CMRG).
  The published files were made with 2. `Rscript types_checks.R 2` gives all three back with the same bytes, before and after the
  corrections of the 2002 data on 2026-12-29.
- **With 1, 3 and 4 processes** the two-type medians are 0.90, 0.55 and 0.90; 0.50, 0.88 and 0.88; 0.56, 0.78 and 0.81. The best number of types with full covariance is 4 each time.
- **The readings hold:** in every run at least one two-type median is below 0.8, and the full-covariance check says "held" with an agreement of 0.813.
- **"Two seeds" was wrong:** the BIC of 5,217 and 5,220 at 4 types come from one seed, with 3 and with 2 processes. With 1 process it is 5,401, the published value.
