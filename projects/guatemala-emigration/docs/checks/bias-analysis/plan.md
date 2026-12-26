# Plan: how would the census undercount have to vary to change the main findings?

Method name: quantitative bias analysis (tipping-point analysis, then probabilistic bias analysis by Monte Carlo).
Written and committed 2026-12-26, before `bias.py` ran. Descriptive: the study's results are known. Marks: **[R]** read
from a file of this repository, **[A]** assumed.

Known beforehand: all published estimates, the urban arithmetic in `docs/checks/undercount/README.md`, and the
upper-bound run in `reports/sensibilidad/modelos_tema.csv`. One timing run refitted the published models and changed nothing.

## Mechanism

A household with an emigrant is recorded with probability `r`. Of the missing ones, a share `w` left whole and is absent
from the base too; the rest stayed and counts as a household without an emigrant. With `y` recorded and `n` counted
households: true emigrant households `y/r`, true base `n + w(1-r)y/r`. If `w = 1`, recorded odds are exactly true odds times `r`.

`r = min(1, c * exp(sum of g * x))`, x in standard deviations (SD) as in the study's models; `c` makes the total
recorded over the total true equal the average `R`. A second shape, logistic in x, checks that the answer is not the
shape's. A municipality whose corrected share passes 95% is held there. Both limits are counted and reported.

For sex, a missing emigrant has no person record at all: the correction adds the departure and 5 person-years [A].

## Inputs

| Input | Value | Basis |
|---|---|---|
| `R`, dated records (main) | triangular 0.43, 0.51, 0.63 | [R] undercount study; persons, applied to households [A] |
| `R`, everyone declared (set "declared") | uniform 0.56 to 0.83 | [R] same |
| `w` | uniform 0.10 to 0.60; tipping points at 0, 0.29 and 1 | [R] Mexico: 0.14 of missing households, 0.29 of missing migrants; upper end [A], family migration grew |
| Urban, recording ratio per 20 points | lognormal, centre 0.95, SD of the log 0.04 (95%: 0.88 to 1.03) | [R] Mexico 0.96, IOM survey 0.92; spread [A], leaves room for rural families leaving whole |
| Earlier emigration, border distance, education | `f` times the gradient seen inside the census, plus unseen part normal(0, 0.10) per SD | seen part [R]: published minus upper-bound estimate (+0.12, -0.15, +0.06 per SD); `f` uniform 0.5 to 1 [A], since the upper bound also takes in earlier departures; unseen part [A], its SD is the size of the harsh IOM reading per SD of urban share |
| Women's recording ratio against men's | lognormal, centre 0.70, SD of the log 0.22 (95%: 0.45 to 1.08) | [A] women may leave more often with the whole household; no source read |

The study plan expects more loss where emigration is highest, which is the opposite sign of the seen part for earlier
emigration [R]; the unseen part allows it.

Four sets of 5,000 draws, seed 20261226: **main**; **neutral** (all gradients centred on no difference, same spreads);
**wide** (main centres, spreads doubled); **declared** (main with the second `R`). All place gradients act together in each draw.

## What counts as changed

1. **Estimate:** crosses zero (odds ratio 1). 2. **Published:** the published 95% interval starts to include it.
3. **Leave-one-out:** the leave-one-department-out interval (t, 17 degrees of freedom) starts to include it. Where it already
does, this is written as "already", not as a tipping point.
For the odds ratio of women against men the published interval is 0.17 to 0.31, itself leave-one-department-out.

## Computations

- **Tipping gradient.** Algebra: the coefficient, or the interval end nearer zero, is itself the gradient. Check: refit
  `src/glmm.R` (gam, REML) on corrected, rounded counts at that gradient, for `w` 0, 0.29 and 1, and with the logistic
  shape. **Agree** = what is left of the coefficient (or interval end) is at most 0.05 per SD. If not, the refitted
  tipping gradient (one secant step) is the one reported. The leave-one-out line is checked with 18 refits for urban share and earlier emigration.
- **Probabilistic.** The shift of each coefficient comes from a generalised least squares projection of the change in
  municipal log-odds, with the published variance terms, in full and without each department. It is accepted if, over 40
  full refits (`bam`, fREML, the engine of the published stability runs), the largest error is at most 0.03 and the mean
  error at most 0.01. Otherwise every reported draw is a refit, with fewer draws. Reported: median and 95% range from bias alone; with
  random error added (published, and leave-one-out); share of draws changed under each criterion.
- **Sex.** The person-year cells are sealed, so the study's own Part 4 model is not refitted. The check refits a
  logistic model on the published tables sex by department and sex by age, and must land near 0.23 before correction.
- **Most fragile** = the largest share of main-set draws where the published interval includes no association; ties by sign flips.
- **Most plausible direction** = the sign of the median shift in the main set, and whether it survives the neutral set.

## Proof that it can fail

Simulated municipalities on the real inputs, 30 repetitions each, binomial recording, `R` 0.51, `w` 0.29:
(a) no urban association, but recording falls with urban share at the size of the published estimate: a false finding;
(b) the education association is real, but recording hides it.
Compared with the fit on the complete simulated data: the right gradient must be within 0.03 on average, the reversed gradient
must miss by at least 0.15. Also reported: right gradient with a wrong average (0.63). For sex: 200 simulated tables with a true odds ratio of 1 and a
recording ratio of 0.23; same rule.

## Limits set now

Development departments only. No municipality's count, rate, residual, fitted or corrected value is printed or saved: only
coefficients, shares of draws and numbers of municipalities at a limit. Associations, never causes, never about a person.

## Amendment 1 (2026-12-26, after the `tipping` and `draws` stages)

- **The projection failed its limit.** Over 40 refits per finding the largest error was 0.020 (limit 0.03), but the mean error was
  0.010, 0.014 and 0.015 for earlier emigration, education and border distance (limit 0.01). As the plan says, every reported
  draw is now a refit, with fewer draws: 300 in the main set, 120 in each other set, new seed. The leave-one-out width
  is held at its published value, because refitting it would take 18 times as many fits. The projected results were seen before this and
  stay in `draws.csv`, not reported as results.
- **Added:** for earlier emigration and border distance, one secant step left 0.09 and 0.07 per SD because recording cannot pass 100%.
  The secant is followed for up to 5 more steps, at `w` 0.29, in both shapes, to see whether any gradient reaches zero.

## Amendment 2 (2026-12-26, 09:25)

The Mac restarted at 09:14, while the refitted draws of amendment 1 were running. Nothing from that run had been printed, so none of its
results was seen. The outputs of `plant` (passed) and `further` had been read but not committed; both are run again, same code and seeds.
- **Faster fitter.** `fitter.py` is a byte-for-byte copy of `docs/checks/interval-coverage/fitter.py` (branch
  `feat/gtm-m9-interval-coverage`), which maximises the same criterion as mgcv `gam`. It is used for the draws only if it
  matches every mgcv fit already on record here (4 published, 32 tipping, 160 draws) and the 4 leave-one-out errors within 0.002.
- **More draws, not fewer:** if it does, 1,000 draws in each set, and the leave-one-out width is refitted in each draw,
  as first planned. If it does not, 60 draws a set with mgcv. The planted check keeps mgcv.
