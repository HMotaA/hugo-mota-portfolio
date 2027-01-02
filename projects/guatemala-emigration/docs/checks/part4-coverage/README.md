# How far can Part 4's intervals be trusted with 18 departments? (2026-12-26)

**Descriptive, computed after.** Part 4's results were already known. The rule was committed before any simulated interval was compared
with its truth (`RULE.md`, a450c84 on the author's computer; public copy made on 2026-12-28; the public history was condensed, so it cannot show that order, [why](../../../CHANGELOG.md#2026-12-27-about-this-days-history)). Two arms were added later, each before it ran: `c_match` after five arms had been read, and `g_tied` after all the others and an independent review (the two addenda; public copies made the same day).

## Verdict

**Quote the interval that lets the slope differ by department, with t on 17 degrees of freedom.** In the
first seven arms that decide, it is the only one of the four that covers at least 93% for all 13 terms (women against men and the 12 municipal conditions): 93.0% to 98.8%.

**One exception, from the eighth arm (`g_tied`).** If slopes are lower where more people leave (correlation −0.7, a stress value), this interval is too narrow for the **distance to the Mexican border**: 91.2%. The other 12 terms
stay at 93.0% or more. For that distance, leaving out departments holds in all eight arms (95.3% or more), so both are given below. Both include 1.

- **The model's own interval assumes that each association is the same in every department. It is too narrow when they differ,** as they seem to. For education and for women against men that
  is clear. For the urban share and farm work it is weaker: their model intervals cover 93.6% and 93.2% in the arm built to look like the data, and 86.5% and 84.9% only in an arm where their own slopes differ (`c`).
- **For education, it holds the truth 69% of the time in the arm built to look like the data,** not 95%. t with 17 degrees of freedom does not repair that (73%).
- **For women against men, two gaps must be told apart.** The model's interval aims at the gap pooled over these 18 departments, 0.23. It holds that 95.7% of the time (300 datasets of the independent review), and the gap of the
  average department only 3.7%. So the 4% in the table below is mostly another target, not a broken interval.
- **Leaving out departments is nearly right for the conditions** (92.0% to 97.4%). For women, in the four deciding runs where the gap differs by department, it holds the average department's gap 87% to 91% of the time, partly because it aims at the pooled gap; in the four where it does not, 93% to 94%.
  In the first four it is also short: it holds the average of its own estimates only 90% to 91% of the time.
- **"Four conditions pass Holm" is true only if associations do not differ by department.** With the model's own interval and slopes that differ, Holm declares something in 23% to 36% of
  datasets when every average association is zero, against the 5% it promises. With the recommended interval it does so in 1% to 3%, and **none of the 12 passes** (lowest Holm p: services, 0.23).
- **"None passes" is fragile too.** For the urban share it depends on whether its own slope varies. If it does not, 0.71 (0.59–0.86) passes (p = 0.005). Slope SDs as large as the real one (0.25)
  came up in 3% of datasets with equal slopes, so equal slopes are unlikely, not refuted.
- **"None passes" is also weak evidence that nothing is there.** If the published associations were all real, the recommended
  procedure would still find none of the four in 36% of datasets, and in 57% if the slopes differ more. It would find all four in about 1%.
- **Women against men: print both numbers, 0.23 first.** Pooled over the 18 departments, women's odds were 0.23 times men's: that is the published number, the coefficient behind the rates. In the average department they were
  0.25 times (0.19–0.34). That interval belongs to the 0.25, never to the 0.23.

## Coverage

Percent of 2,000 simulated datasets per arm in which the 95% interval holds the truth. The Monte Carlo error is about ±1 point near
95%, and ±2 near 70%. For the 12 conditions: lowest to highest.

| Arm | Term | Model, normal (published) | Model, t17 | Departments left out, t17 | **Slope may differ, t17** | Faulty fit, normal |
|---|---|---|---|---|---|---|
| Looks like the data (`c_match`) | women | 3.8 | 4.0 | 87.9 | **95.2** | 3.8 |
| | 12 conditions | 69.4–94.1 | 72.6–95.9 | 92.0–96.6 | **93.4–98.0** | 49.8–90.6 |
| As `c_match`, slopes tied to the level (`g_tied`) | women | 3.8 | 4.3 | 91.0 | **94.7** | 3.8 |
| | 12 conditions | 68.9–96.0 | 72.6–97.2 | 93.9–97.4 | **91.2–98.0** | 56.2–92.0 |
| Four slopes differ (`c`) | women | 3.6 | 3.8 | 87.4 | **94.8** | 3.6 |
| | 12 conditions | 68.8–95.9 | 72.2–97.0 | 93.4–96.2 | **94.0–98.8** | 54.6–91.0 |
| Two slopes differ (`c_two`) | women | 3.8 | 4.3 | 86.7 | **95.4** | 3.8 |
| | 12 conditions | 67.6–96.2 | 70.2–97.6 | 92.5–96.6 | **93.0–98.6** | 59.2–93.3 |
| Equal slopes, department SD 0.59 (`a`) | women | 95.0 | 96.6 | 94.4 | **97.5** | 95.0 |
| | 12 conditions | 92.4–95.4 | 94.0–97.0 | 93.8–96.0 | **95.3–97.2** | 57.4–93.1 |
| Equal slopes, SD 0.39 (`b_low`) | women | 94.0 | 95.7 | 92.6 | **96.6** | 94.0 |
| | 12 conditions | 92.6–95.3 | 94.0–96.7 | 94.2–96.0 | **94.7–97.1** | 70.2–93.4 |
| Equal slopes, SD 0.95 (`b_high`) | women | 95.0 | 96.7 | 92.7 | **97.3** | 95.0 |
| | 12 conditions | 92.9–96.2 | 94.1–97.7 | 94.2–96.0 | **95.2–97.8** | 47.3–89.8 |
| Heavy-tailed department effects (`d`) | women | 95.2 | 96.4 | 93.7 | **97.0** | 95.2 |
| | 12 conditions | 92.7–95.6 | 95.0–96.8 | 94.4–97.0 | **95.6–97.5** | 64.6–93.2 |
| *Does not decide:* slopes, all tails heavy (`h_hard`) | women | 4.8 | 5.3 | 89.3 | **94.3** | 4.8 |
| | 12 conditions | 72.2–94.2 | 75.6–95.4 | 92.3–94.9 | **92.2–97.2** | 56.6–89.4 |

- **The size of the department effect hardly matters** (0.39, 0.59 or 0.95), nor do its heavy tails. What makes the published intervals too narrow is slopes that differ.
- **Do they differ in the data?** Yes. With equal slopes (arm `a`), none of 2,000 simulated fits gave a slope SD for education or for women as large as the real
  one (0.55 and 0.56); for farm work and the urban share, 2% and 3% did (`slope_sd_if_equal.csv`).
- **Near things.** The recommended interval covers 93.0% for Mayan identity in `c_two` (1,861 of 2,000) and in `g_tied`, and 93.0% for education in `g_tied`. For ten of the 12
  conditions it covers over 97% somewhere: wide, not wrong.
- **Why leaving out departments misses the average department's gap for women.** The fit behind it weighs departments by their departures, and where women leave more there are
  more departures of women. In three of the four arms with such slopes that moves the estimate 0.11 to 0.12 (log-odds) away from the average department; not in `g_tied`. Its width is also short: it holds its own average only 90% of the time.
  In the real data the two estimates are 0.11 apart, the other way (0.23 against 0.25), so the departments with most departures seem to have a larger gap.
- **Also near by the rule's words,** because the Monte Carlo interval crosses 93% (added 2026-12-31): housing in `g_tied` (93.6%), earlier emigration in `c_match` (94.0%), and Mayan identity in `c_match` (93.4%) and `c` (94.0%).

Every term, with bias and widths: `coverage.csv`. The worst arm of each interval: `stands.csv`.

## What to quote

| Term (per standard deviation, SD, for conditions) | Odds ratio, slope may differ, t17 | p | Holm over the 12 | Lowest coverage in the deciding arms |
|---|---|---|---|---|
| **Women against men, average department** (pooled: **0.23**, the published number) | 0.25 (0.19–0.34) | <0.0001 | | 94.7% |
| Services | 1.53 (1.08–2.17) | 0.019 | 0.23 | 96.0% |
| Earlier emigration | 1.57 (1.07–2.29) | 0.023 | 0.26 | 94.0% |
| Farm work | 1.32 (1.04–1.67) | 0.027 | 0.27 | 96.3% |
| Education | 1.50 (1.03–2.17) | 0.033 | 0.29 | 93.0% |
| Urban share | 0.78 (0.60–1.02) | 0.067 | 0.53 | 96.2% |
| Indigenous language | 0.65 (0.37–1.14) | 0.13 | 0.89 | 94.1% |
| Mayan identity | 0.81 (0.49–1.33) | 0.39 | 1.00 | 93.0% |
| Distance to the Mexican border | 0.86 (0.63–1.17) | 0.31 | 1.00 | **91.2%**; departments left out: 0.86 (0.56–1.31), 95.3% |
| Labour, age, housing, distance to the capital | 1.00 to 1.05, every interval includes 1 | over 0.6 | 1.00 | 93.6% or more |

These estimates differ from the published coefficients because this model weighs departments more evenly.

**Why a digit differs from `real_intervals.csv`.** Women, farm work, education and the urban share are printed as already published (`../part4-variance/pendientes.csv`). For the urban share the fast fitter gives
0.79 (0.61–1.02). Its SDs are not the same: the published search stopped at a slope SD of 0.249, and the fast one goes on to 0.254 (the exact program: 0.259, 0.787). Held at the published SDs, the fast
fitter gives the published 0.7832 (0.6032–1.0170) to the last digit. The gap is 0.03 standard errors and changes no verdict. The p and Holm values are the fast fitter's; the exact program moves them by at most 0.006 and 0.03
(lowest Holm p 0.24; `../part4-jackknife/pendientes.csv`).

**Earlier emigration needs care.** It has one value per department, so its own slope cannot be told apart from the department effect; in this fit the slope
takes the whole department effect (department SD 0). The interval still held the truth 94.0% to 97.2% of the time, but that is a near thing, and leaving out departments, which also stands
(95.4% to 97.4%), gives 1.69 (0.96–2.99), which includes 1. Say that the evidence is weak.

**Leaving out departments also stands for the urban share, 0.71 (0.49–1.03), and farm work, 1.35 (1.07–1.71).** On the real data it is about as wide for farm work and about 40% wider for the urban share, on the log scale; for the urban share it is narrower only in the simulated data (corrected 2026-12-31: this said slightly narrower for both).
The rule prefers one interval for the whole table when one stands everywhere. That was so before `g_tied`; the second addendum changes the choice only for the term that fails there. All numbers: `real_intervals.csv`, `recommended_intervals.csv`.

## Holm over the 12 conditions

| | Model, normal | Model, t17 | Departments left out | **Slope may differ** | Faulty fit |
|---|---|---|---|---|---|
| **Something declared when every average association is zero** (should be 5 or less), equal slopes (`e`) | 6.6 | 2.0 | 6.6 | **1.4** | 52.8 |
| same, four slopes differ (`e_slopes`) | 24.6 | 13.6 | 5.3 | **2.2** | 65.6 |
| same, looks like the data (`c_match`, estimates minus truth) | 36.2 | 21.4 | 7.0 | **2.4** | 74.8 |
| same, slopes tied to the level (`g_tied`, estimates minus truth) | 32.6 | 18.6 | 5.9 | **3.4** | 67.8 |
| **At least one of the four found, when real:** equal slopes (`a`) | 97.2 | 90.0 | 87.9 | **86.1** | 99.2 |
| same, looks like the data (`c_match`) | 96.4 | 89.6 | 73.1 | **63.8** | 97.4 |
| same, slopes tied to the level (`g_tied`) | 98.2 | 93.6 | 82.9 | **76.8** | 99.6 |
| same, four slopes differ (`c`) | 90.3 | 80.6 | 51.2 | **43.0** | 96.8 |
| **All four found** (`c_match`) | 18.6 | 9.0 | 1.2 | **1.4** | 20.2 |

- By the rule, the model's own interval breaks Holm's promise (over 7%) when associations differ by department, with normal or t17. With equal slopes it is slightly over (6.6%) or under (2.0%). Leaving out departments goes slightly over.
- **The 36% comes from `c_match`, the arm added later.** The arms of the first rule with slopes that differ give 23% (`c_two`), 25% (`e_slopes`) and 26% (`c`).
- One by one, in `c_match`, the recommended procedure finds the urban share in 35% of datasets, farm work in 30%, earlier emigration in 25%
  and education in 12% (`holm_by_condition.csv`).
- **The same in the two arms the rule named** (added 2026-12-31): with equal slopes (`a`), farm work 52%, urban share 49%, earlier emigration 41%, education 35%, all four 7%. With four slopes that differ (`c`): 11%, 14%, 24%, 7%, and never all four.
- **An arm this page left out until 2026-12-31** (`f_four`, equal slopes, only the four published conditions real, 2,000 datasets): at least one of the other eight passes in 1.4% of datasets with the recommended interval, 4.6% with departments left out and 5.1% with the model's own.
- **The faulty fit** (department SD held at 0.02) covers earlier emigration only 47% to 70% of the time. So the simulation can fail, and
  the published correction was needed.

## Sentences changed on the pages (2026-12-27)

Changed in `docs/results-part4.md` (answer, section 4), `README.md` (findings 2 and 5), `docs/model-card.md`, `docs/ds-audit-part4.md`, the checks `part4-variance`, `part4-jackknife`, `part4-robustness` and
`part4-replication`, and the site's note on the urban share. They now say that the four conditions pass only if each association is the same in every department, and print both numbers for women, 0.23 pooled first. A first draft of this page asked for 0.25 in place of
0.23; that was wrong, because 0.23 is the published estimand.

## Independent review (2026-12-26 and 27)

A second agent, acting as a statistician, checked this page with a generator and a fit of its own, 1,000 datasets per arm.
- **Coverage reproduced.** For women, normal, departments left out and own slope: 4.8%, 86.1% and 94.8%, against 3.8%, 86.7% and 95.4% here (`c_two`).
- **Two targets for women.** In 300 datasets, the model's interval held the pooled gap 95.7% of the time and the average department's 3.7%. That changed the verdict above.
- **A weak spot found:** slopes that correlate −0.7 with the department's level. It got 92.2% for earlier emigration and 93.2% for Mayan identity. That arm was then run here (`g_tied`, second addendum of `RULE.md`; its heading says 00:05, the commit is of 00:00).
- **Wording:** "too narrow" now has its condition, and "nothing is real" became "every average association is zero".

**What our run of that arm gave** (2,000 datasets, no failed fit). Earlier emigration held: 97.2% (96.4–97.9), so the reviewer's 92.2% did not come back. We do not know why the two differ. Mayan identity agrees: 93.0% (91.8–94.0).
Education gave 93.0% (91.9–94.1). **The weak spot was another one, distance to the Mexican border: 91.2% (89.9–92.4).** For women the interval held (94.7%).

## Can the simulation be believed?

- **The gate set beforehand passed.** With equal slopes, the model's interval for women covers 95.0% (93.5 to 96.5 asked). The average department SD is 0.57 (true 0.59) and
  the municipality SD 0.82 (true 0.82). The faulty fit covers badly, as it should.
- **The fast fitter agrees with the exact one** (`proof.csv`): on the real data at most 0.009 standard errors apart, on 6 simulated datasets at most 0.004; the errors differ by at most 1.4%.
  With the department SD held at 0.02 it also gives back the faulty published numbers (urban share −0.245, earlier emigration 0.562).
- **The 14 real-data fits behind the table to quote were done again by the exact program** (`confirm.py`, `confirmed.csv`): no estimate moves by more than 0.009 standard errors. Their SDs are in
  `docs/checks/fit-audit/fits.csv`, for the fit gate.
- **Counted twice.** Coverage and Holm recomputed from p-values by other code agree to the rounding (`recount.py`). A truth moved on purpose by 0.3 drops the
  coverage for farm work from 97% to 11% in arm `a`. Datasets made again from their seeds give the same fit.
- **Failed fits:** none in the eight arms that decide, nor in the three others with normal effects. In `h_hard`, 40 of 2,000 (2%) failed, probably because the fitter takes full steps and extreme municipalities throw them off.
  They count as misses, so that arm's coverage is up to 2 points too low.

The planted errors, the counts of failed fits and the figures of the independent review on this page were printed by the scripts, not saved in a table.

## Limits, and what was not done

- **"The truth" is the average department** of a population like these 18, not the average person who left.
- **Not simulated:** neighbouring departments alike, a missing condition, slopes tied to how many people a department has, and the intervals of age, household size, children, home area and identity groups.
  In Part 2 the first two made every interval too narrow.
- **The intervals of the published rates** (200 resamples of departments) were not tested here. They are a different method. Tested on 2026-12-28: too narrow (`../rates-coverage/`).
- **`c_match` is one setting that looks like the data, not the only one** (`calibration.csv`; 4 tried). Its slopes were chosen to match 15 estimated SDs, without looking at intervals.
- `h_hard` was not run again with a fitter that takes smaller steps.

## Files and method

**Method:** parametric simulation from the corrected fit, on the real cells; a binomial logit with department and municipality random intercepts, fitted by PQL with REML for the variances
(Nelder-Mead), the method of mgcv's `bam`; delete-one-department jackknife; one random slope at a time; Holm. 24,000 datasets, at least 33 fits each, about 2 hours with 4 processes.
Seeds: `SeedSequence([20261226, 4, arm code, dataset])`.

`fitter.py`, `run.py` (`rebuild` makes any dataset again), `prove.py`, `calibrate.py`, `apply.py`, `judge.py`, `recount.py`, `confirm.py`; `coverage.csv`, `holm.csv`, `holm_by_condition.csv`, `checks.csv`,
`stands.csv`, `real_intervals.csv`, `recommended_intervals.csv`, `proof.csv`, `calibration.csv`, `confirmed.csv`, `slope_sd_if_equal.csv`. To repeat, from the project root:
`part4.py load <folder>` (in `../fit-audit`), then `run.py arm <folder> <arm> 2000 4 23:30` for each arm, `run.py summary <folder>`, `apply.py <folder>` and `judge.py`.
