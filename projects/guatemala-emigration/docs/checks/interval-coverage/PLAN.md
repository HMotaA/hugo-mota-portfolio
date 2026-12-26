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

# Addendum, 2026-12-26: data the random-slope model did not generate

Written after the results above were known and before any of these arms was fitted. A statistician who refereed the work
pointed out that the simulation partly favours the random slope, because it draws data from that same model. This
addendum tries to break the recommendation. Urban share only; script `extend.py`; descriptive, computed after.

## Arms

All use a slope standard deviation of 0.24, the data's estimate, and true average slopes of 0 and −0.293. Everything
not named stays as in the plan.

0. **Plain:** the plan's own model at 0.24, as reference.
1. **Neighbours:** municipality effects correlated between neighbours, from an intrinsic autoregression on the study's
   5-nearest-neighbour graph (100 km cap), scaled so that the spread within departments stays at the published 0.82. It
   crosses department borders, so it also adds spread between departments.
2. **Heavy tails:** department slopes from a t with 3 degrees of freedom, scaled to the same standard deviation.
3. **Other slopes:** the slopes of the three adjusting variables (earlier emigration and the two distances) also vary by
   department, independently, each with a standard deviation of 0.24. The fitted models still hold them equal.
4. **All three together,** the adjusting variables' slopes heavy-tailed too.

**Strength of the neighbour correlation,** set by Moran's I of the published model's fitted municipality effects before any
interval was looked at (200 datasets per value). The real urban model gives 0.17 on this graph (0.19 to 0.22 is the range
of the 12 models on the study's other graph). With all the municipality variance following the graph, simulated data give
0.18 on average, so that maximum is used; 0.20 cannot be reached on average with this process.

## Intervals, size, seeds

Published (z), jackknife (t17), random slope (t17), CR2 (Satterthwaite). 2,000 datasets per arm and true slope, seeds
`SeedSequence([20261226, 77, arm, true slope, chunk])`, chunks of 100, 3 processes, no new chunk after 10:12 local
time. An unfinished arm is reported with the datasets it has. Coverage pools the two true slopes: with 4,000 datasets its
95% Monte Carlo error is ±0.7 points; false positives and power have 2,000 each (±1.0 at 5%, ±2.1 at 70%).

## How each outcome will be read

- **An interval holds in an arm** if its pooled coverage is 93% to 97%, the plan's band.
- **The recommendation of the random slope with t17 is withdrawn** if it covers less than 93% in any of arms 1 to 4. The
  interval then recommended is the one that holds in all five arms, with the most power in arm 4 if several do. If none
  holds in all, the one with the highest worst coverage is named, and the README says that no interval keeps its claim.
- **It is weakened to "no better than another"** if it holds, but another interval that holds in every arm has as
  much power in arm 4, within Monte Carlo error.
- **It stands** if it holds in all five arms and has the most power in arm 4 among those that do.
- If the random-slope estimate's average error is more than 0.03 (a tenth of the effect) in an arm, that is reported
  as bias, whatever its coverage.
- The plain arm must agree with the plan's results between 0.15 and 0.3; if not, nothing else is read.

## The recommended interval on all conditions

The interval the plan's rule recommended (random slope, t17) is applied to the 11 conditions that have a random-slope fit,
and the jackknife with t17 to earlier emigration, from `cluster-intervals/part2_departments.csv`, with Holm over the 12.
It is reported whatever happens to the recommendation.

# Second addendum, 2026-12-26: what the first one left untested

Written after the first addendum's results and before any arm below was fitted, except that the plain and "all three"
urban arms repeat its datasets (same seeds) and extend them. Script `stress.py`; descriptive, computed after. The strengths
below come from `stress.py calibrate`, which looks at no interval. Six intervals: the four of the first addendum plus the
**wild cluster bootstrap** of `docs/checks/urban-shape` (main version, transformed scores, null imposed), here with 1,999
fixed random sign patterns instead of all 131,072. It contains the truth when its test at the truth gives p ≥ 0.05. The
random slope with z stays in the main table only.

## Part 1. Slopes alike in neighbouring departments (urban share)

Slope SD 0.24, correlation falling exponentially with the distance between department centres, so that adjoining
departments correlate 0.3 or 0.6 on average. The truth stays the average slope of the wider population, so alike slopes carry
less information about it. The real data can hardly say how alike slopes are: Moran's I of the 18 fitted slopes is
0.09, against averages of −0.02 and 0.01 in simulations with 0.3 and 0.6.

**Reading:** the band stays 93% to 97%, both true slopes pooled. If the random slope falls below 93% and another
interval does not, the recommendation is withdrawn in favour of that one. If all fall below, the recommendation stays as the best
available, and the README says that alike slopes make every interval too narrow, and by how much.

## Part 2. A missing condition that varies smoothly on the map (urban share)

A condition the model does not hold, smooth over the 5-nearest-neighbour graph, correlated r with the urban share
within departments. It replaces part of the municipality variance. Its effect per SD is set, by the linearised
published model, so that the published estimate moves by a given part of −0.293:

| r | moves the estimate by | effect per SD (log-odds) | true slopes simulated |
|---|---|---|---|
| 0.3 | a third (−0.10) | 0.24 | 0 and −0.293 |
| 0.3 | all of it | 0.73 | 0 |
| 0.5 | all of it | 0.44 | 0 |

**Reading:** no interval can repair this, so it does not bear on which interval to choose. Reported: the average
estimate, the bias and the coverage of the true slope. How strong the condition must be is compared with the measured ones
within departments: the largest published effect per SD is the urban share's own 0.22, then education's 0.18; the closest to the
urban share is services, r 0.65. If the needed effect is above every measured one at every r up to 0.65, the README says
that no measured condition is that strong, not that a missing one is impossible.

## Part 3. The bootstrap as a sixth interval

On every arm here, so also on plain and "all three". **Reading:** it replaces the random slope for a condition only by the
rule of Part 4.

## Part 4. Education and the border distance

Plain and "all three" arms (neighbours, heavy tails, adjusting variables' slopes with SD 0.24), true slope 0 and the
published size (+0.226, −0.517), with each condition's own estimated slope SD (0.57 and 0.26).

**Reading, for each of the three conditions separately:** an interval holds if its pooled coverage is 93% to 97% in the plain
and "all three" arms. The random slope with t17 stands for a condition if it holds and no other interval that holds has more
power in "all three", beyond Monte Carlo error. If it does not hold, the interval that holds with the most power there is
named; if none holds, the one with the highest worst coverage is, and that is said.

## Part 5. Holm over the 12

Each dataset is tested as the study does: random slope with t17 for 11 conditions in their own theme's model, jackknife with
t17 for earlier emigration, Holm over the 12; for comparison, the published z intervals.
- **Truth:** a mean surface over the municipalities, the smallest one whose coefficient in each of the 12 models, with and
  without a random slope, is exactly the published size for the real conditions and 0 for the others. This is needed
  because the models adjust for different things, so one real condition would otherwise leak into others.
- **Real:** none; four (urban share, earlier emigration, education, border distance); all 12. None and four are repeated
  with neighbour-correlated municipality effects and heavy-tailed slopes ("hard").
- **Slopes of all 11 conditions vary at once,** SD 0.17 each, with municipality SD 0.76 and department SD 0.55, so that the urban
  model fitted to simulated data shows about the real SDs (slope 0.24, municipality 0.82, department 0.67).

**Reading:** Holm keeps its promise if the share of datasets with any false finding is at most 5%, allowing for Monte Carlo error;
above 7% it is called broken. Power is the share with at least one real condition found. If that power is under 50% with four
real, the README says that "none survives Holm" is weak evidence that nothing is there.

## Size and time

Target 5,000 datasets per arm and true slope, in rounds of 100 across all arms; at least 2,000. 3 processes, 5 after 15
minutes if the load is under 14; no new chunk after 12:00 local time. Seeds `SeedSequence([20261226, 77, arm code, true
slope, chunk])`, and `[20261226, 79, arm, chunk]` for Part 5. At 5,000, the Monte Carlo error is ±0.6 points at 5% and
±1.4 at 50%; at 2,000, ±1.0 and ±2.2. Every fit that does not converge is counted and kept.
