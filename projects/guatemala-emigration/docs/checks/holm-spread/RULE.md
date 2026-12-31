# Rule: how does the rate of false findings depend on the spread between departments?

Written and committed on 2026-12-30, before any simulation or fit of this check was run. The commit is local, not pushed.
**Exploratory, computed after:** every published result was known. Association, never cause.

## Already known when this was written

- `../interval-coverage/README.md`, "Holm over the 12 conditions": with every average association at zero, some condition is reported in 22.0% of
  simulated datasets (plain) and 45.9% (hard). **These two figures belong to the published intervals.** The recommended intervals gave 2.6% and 6.8%.
  This check reports both columns and never mixes them.
- They assume that the associations of 11 conditions differ between departments with a standard deviation (SD) of 0.17 each. That is "the spread" here.
- An outside recalculation, 400 datasets each, whose code is not in the repository: 24% and 51% at 0.17, 10% at 0.10, 5% at 0.
- On the real data, the SDs of slopes fitted one condition at a time (`../cluster-intervals/part2_departments.csv`) go from 0.02 to 1.01; 0.24 for
  the urban share. The value 0.17 was chosen by the original so that its urban model would show about 0.24.
- **Read by the author:** the README and PLAN of `interval-coverage`, its result tables, `src/part2.py`, `slopes.R`. **Not opened** until the
  main run of this check is finished: `fitter.py`, `run.py`, `extend.py`, `stress.py`.

## Question A: the rate at each spread

- **Spreads:** 0, 0.05, 0.10, 0.17, 0.25, 0.35. **Settings:** plain and hard, as the original describes them. 12 cells.
- **Fixed and real:** the 266 development municipalities, 18 departments, scaled 2002 inputs, household counts.
- **Drawn:** log-odds = intercept (from the published urban model, refitted here) + department effect (normal, SD 0.55) + municipality effect
  (SD 0.76) + for each of 11 conditions, the department's own slope (mean 0, SD = the spread) times the scaled input; then binomial counts.
  Every average association is zero. Earlier emigration has one value per department, so its slope cannot differ within one.
- **Hard:** municipality effects from an intrinsic autoregression on `data/derived/vecinos_knn5_dev.csv` without edges over 100 km, scaled so that
  the average variance within departments is 0.76 squared; slopes from a t with 3 degrees of freedom scaled to the same SD.
- **The two SDs 0.55 and 0.76 stay fixed as the spread changes,** so total variation grows with it. The original did the same.
- **Tests, 12 per dataset, each condition in its own theme's model.** *Published:* binomial multilevel model, department and municipality
  intercepts, Laplace REML, normal test. *Recommended as simulated by the original:* the same with a random slope for the condition, t on 17; for
  earlier emigration the delete-one-department jackknife, t on 17. Holm at 5% over the 12. A dataset has a false finding if any is rejected.
- **Size:** 3,000 datasets per cell, in rounds over all cells, so that a stop leaves equal sizes. Then the 95% Monte Carlo error is at most 1.8
  points. Under 2,401 datasets it can pass 2 points, and the README must say so. No new round after 16:20 local time.
- **Seeds:** `SeedSequence([20261230, 30, setting, spread x 1000, chunk])`. Fits that do not converge are kept and counted.

## Agreement with the published figures

Four comparisons at 0.17: two settings, two columns. **A figure agrees** if the difference is at most 2.5 times the combined Monte Carlo standard error
(two-sided 5% shared over four). Otherwise it is "contradicted", in those words, whatever the reason turns out to be. The outside figures are
compared in the same way, with 400 datasets each, and only described. No published figure is changed by this check.

## What must hold before anything is read

1. **Real data:** this fitter gives back the 12 published estimates and standard errors, the 11 random-slope ones and the jackknife one, each within 0.01.
2. **No spread, plain:** each of the 11 conditions' published test alone rejects about 5%: their average is between 4% and 7%.
3. **Shared datasets,** after the main run: on 100 datasets drawn by the original's code (50 plain, 50 hard), both programs' estimates and standard
   errors differ by at most 0.01 in at least 99% of the fits, and "any finding after Holm" is the same in at least 98 of the 100, for each column.

**Planted faults, each of which must be caught:** (a) a fit that maximises the likelihood without the REML term must fail check 1; (b) a jackknife with
1/18 in place of 17/18 must fail check 1; (c) data drawn with a spread of 0.10 and labelled 0.17 must be called contradicted in at least one
published column; (d) tests without Holm must be called contradicted. If one is not caught, that is said beside the verdict.

## Question B: what the real data say about the spread

- **Main estimate:** one model with the 12 conditions, the 11 department means, and department slopes for the 11 conditions that share **one** SD, plus
  department and municipality intercepts; Laplace REML. That SD is the simulator's parameter.
- **Main interval, 95%, by simulation:** for true spreads 0, 0.05, ..., 0.60, refit the other parameters with the spread held there, draw 500 datasets,
  refit each. A spread is in the interval if the real estimate lies between the 2.5th and 97.5th percentiles of the simulated ones; ends by linear
  interpolation. If 0.60 is still inside, the interval is "open above 0.60". Seeds `SeedSequence([20261230, 31, spread x 1000, chunk])`.
- **Second interval:** profile of the REML criterion, 3.84 cut. Both are shown; if they differ much, that is said.
- **Second view:** the median of the 11 slope SDs fitted one condition at a time, real against the simulated medians of Question A (plain).
- **Then** the rates of Question A are read off, by linear interpolation, at the estimate and at both ends. Beyond 0.35 the words are "at least".
- One shared SD is an assumption; the real ones may differ by condition. Nothing about any single department is computed for show or written.

## What will be reported whatever comes out

All 12 cells and both columns with Wilson 95% intervals; the four comparisons; checks 1 to 3 and the four faults; the spread's estimate and both intervals;
fits that failed; what was not done. If the rates at 0.17 agree but the data allow spreads with rates far from 22% to 46%, the README says that the published
range is one point on a curve. If the interval includes 0, it says that equal associations are not excluded; if not, that they are, under this model.

# Amendment, 2026-12-30, 14:15: question B with neighbours alike

**Written after the results of questions A and B were read,** so what follows is exploratory. Why: in the hard setting the published intervals report
something in 35.0% of datasets with no spread at all, and single slope SDs come out larger there. So neighbours alike could also raise the estimate of
question B, whose simulations draw independent municipality effects.

- The simulations of question B are repeated once with the hard setting's two changes: municipality effects from the same neighbour process, scaled to the
  refitted municipality SD, and slopes from the same t with 3 degrees of freedom. Same grid, 500 datasets each, seeds
  `SeedSequence([20261230, 32, spread x 1000, chunk])`. Same reading of the interval.
- It is reported as a third interval, whatever it is. The main interval stays the one the rule named. If this one includes 0, the README says that equal
  associations are not excluded once neighbours may be alike.
- The refitted SDs come from a model with independent effects, and the neighbour process also adds spread between departments; that is a limit.
- Also added: the rates of question A without the datasets that hold a fit that did not converge, to see whether they matter.

**Note, 2026-12-30:** the time in the heading of this amendment was estimated and is wrong. The commit that holds it is from 14:05, before its run.
