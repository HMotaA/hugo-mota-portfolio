# Plan: do the intervals do what they claim with 18 departments?

Written on 2026-12-26, before the main run. The Part 2 results were already known, so everything here is **descriptive,
computed after**. Seen before this plan was committed: the fitter check below, and a timing run of 10 simulated
datasets per model, too few to read a coverage from.

## The question

Part 2 publishes model-based 95% intervals that assume one slope for all departments. A later check
(`docs/checks/cluster-intervals/`) used a delete-one-department jackknife and a random slope. For the study's real
design, how often does each interval contain the truth, how often does it exclude 0 when the truth is 0, and how often
does it find an effect the size of the urban share?

## How data are simulated

- **Real and fixed:** the 266 development municipalities, their 18 departments, the 2002 inputs scaled as in
  `src/part2.py`, and the 2018 household counts.
- **From the published fit** of each model (Urban, Earlier): the intercept, every coefficient except the condition's
  own, and the two standard deviations (Urban: departments 0.67, municipalities 0.82; Earlier: 0.69 and 0.85).
- **Drawn each time:** a normal department intercept, a normal municipality effect, a normal slope per department around
  the true average slope, and binomial counts. The department's own slope multiplies the input itself, as in `slopes.R`.
- **Slope standard deviation:** 0, 0.15, 0.3, 0.5. The random-slope fit on the real data estimated 0.24.
- **True average slope:** urban share 0 and −0.293; earlier emigration 0, +0.293 and +0.717 (its own published size).
- **Earlier emigration** has one value per department, so a slope that differs by department acts there as extra
  department noise that grows with the size of the input. No random-slope interval exists for it.
- The standard deviations of the published fits stay fixed as the slope's grows, so total variation grows too.

**What "the truth" is:** the average slope of the population of departments the 18 are drawn from. As a second view, the
table also gives how often each interval contains the plain mean of the 18 slopes actually drawn.

## Intervals compared (all 95%)

1. Model-based, z: the published one. For earlier emigration also with t on 12 degrees of freedom.
2. Jackknife leaving out one department, centred on the full estimate: t on 17, and on 12.
3. Random slope by department, z: the later check. Also with t on 17.
4. CR2 (Bell–McCaffrey) clustered by department on the working linear model at convergence, with Satterthwaite degrees
   of freedom. This is the "CR2-style" alternative; no wild bootstrap is run.

## Size, seeds, fitter

- 5,000 datasets per arm; 20 main arms and 2 sensitivity arms. Monte Carlo 95% error: ±0.6 points at 95% coverage,
  ±1.4 points at 50% power. Measured cost: 0.085 s per dataset on one core, so about 30 minutes with 6 processes.
- Seeds: `SeedSequence([20261226, model, slope SD, true slope, centred, chunk])`, 250 datasets per chunk; resumable.
- **Fitter:** `fitter.py` maximises the same Laplace REML as mgcv's `gam`. It must give the published fits back, and
  match the study's own R scripts to 0.01 in estimate and standard error on 20 simulated datasets, for the full, the
  one-department-out and the random-slope fits (`fitter_check.csv`).
- Datasets with a fit that does not converge are kept and counted, never dropped.
- Only estimates per simulated dataset are kept, in the scratchpad; only the aggregated `coverage.csv` is committed.

## How each outcome will be read

- **Simulator check first.** With a slope standard deviation of 0, the urban share's model-based interval should cover
  94% to 96%. If it does not, nothing else is read until the reason is found. For earlier emigration, about 92% is
  expected instead, because z ignores that only 12 degrees of freedom are left between departments; t on 12 should
  give about 95%.
- **An interval "does what it claims"** in an arm if its coverage is 93% to 97%; below 93% it is too narrow, above 97%
  too wide. False positives are read from the arms whose true slope is 0; power from the others.
- **Which one to trust for the urban share:** it must do what it claims at 0.15 and at 0.3, the two values around the
  estimate of 0.24. If several do, the one with the most power there. If none does, the one closest to 95% at its worst
  value, and that is said plainly.
- Power is compared only between intervals that keep their false positives; a too-narrow interval's power is not a
  merit.
- **Sensitivity:** at 0.3, the department's own slope multiplies the input minus its department mean instead. If a
  verdict changes there, it is reported as depending on that choice.
- Also shown: how often the random-slope fit estimates a standard deviation of 0.238 or more at each true value, to
  see what the real estimate says about whether slopes differ.
