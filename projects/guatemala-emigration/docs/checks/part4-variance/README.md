# Part 4's published fit had lost its department effect (found and corrected 2026-12-26)

**What was wrong.** The model behind Part 4 has an effect for each department. In the published fit that effect had vanished, and the software still reported success. So the odds ratios of the **municipality's 2002 conditions** were wrong.

**What changes:**
- **Urban share:** 0.71 (0.59–0.86) per standard deviation, not 0.78 (0.63–0.97). With this kind of interval it passes Holm (p = 0.005; we had published 0.17), but that interval assumes one association for all departments. If it may differ, it is 0.78 (0.60–1.02) and does not pass (`docs/checks/part4-coverage/`).
- **That does not confirm it.** None of the 12 conditions passes that adjustment when each department is left out in turn, though farm work and education keep intervals that exclude 1. With 18 departments, that is the stricter test.
- **The urban share rests on one of the 18 departments** (added 2026-12-26): without it the odds ratio is 0.82 instead of 0.71 and it no longer passes, even with the model's own interval (`docs/checks/part4-jackknife/`).
- **The other municipal conditions** move too, housing most: 1.12 (0.90–1.41), not 1.33 (1.08–1.64).
- **When unknown departure years are filled in, every published rate rises,** by 1% to 17%. We had said that some fell.

**What does not change:**
- **Everything about people:** sex, age, home area, identity, household size and children, to 3 decimals.
- **The yearly rates** by sex and age move by at most 1.2%, and all 286 published rates stay inside their published intervals.
- **The choice of model:** the logistic model is still the only one that passes the calibration rule.

## Results

| | Published | Corrected |
|---|---|---|
| Spread (standard deviation, SD) between departments, on the log-odds scale | 0.02 | 0.60 |
| Spread between municipalities | 0.95 | 0.80 |
| Fit score (fREML, lower is better) | 2,301,150.05 | 2,301,124.58 |
| 29 coefficients of people's traits and years | | the same to 3 decimals |
| Rates by sex and age (20 groups) | | 1.2% lower to 1.1% higher |
| All published rates (286) | | 0.76 to 1.22 times; every one inside its published interval |
| Departures expected in 2008–2017, against 126,202 observed | 117,883 (−6.6%) | 118,692 (−6.0%) |
| Log loss in departments held out | 0.011137 | 0.011133 |
| Recalibration map (a, b) | −0.847, 0.836 | −0.797, 0.840 |

Municipal conditions, odds ratio per standard deviation:

| Condition | Published | Holm | Corrected, same kind of interval | Holm | Corrected, departments left out | Holm |
|---|---|---|---|---|---|---|
| Earlier emigration | 1.76 (1.51–2.04) | <0.0001 | 1.69 (1.20–2.39) | 0.024 | 1.69 (0.96–2.99) | 0.67 |
| Education | 1.49 (1.21–1.85) | 0.002 | 1.35 (1.11–1.64) | 0.024 | 1.35 (1.06–1.72) | 0.21 |
| Farm work | 1.43 (1.20–1.70) | 0.0006 | 1.35 (1.15–1.60) | 0.005 | 1.35 (1.07–1.71) | 0.16 |
| **Urban share** | 0.78 (0.63–0.97) | **0.17** | 0.71 (0.59–0.86) | **0.005** | 0.71 (0.49–1.03) | 0.67 |
| Housing | 1.33 (1.08–1.64) | 0.07 | 1.12 (0.90–1.41) | 1.00 | 1.12 (0.80–1.58) | 1.00 |

- **The verdict on earlier emigration is fragile.** Its Holm value goes from 0.0002 to 0.40 as the department SD goes from 0.39 to 0.95, the range that 18 departments allow. Farm work, the urban share and education pass at both ends.
  With a rough allowance for having only 18 departments (t, 17 degrees of freedom), only farm work and the urban share pass (`docs/checks/part4-replication/`).
- **Slopes that may differ by department** (t, 17 degrees of freedom; `pendientes.csv`): women against men 0.25 (0.19–0.34), education 1.50 (1.03–2.17), farm work 1.32 (1.04–1.67), urban share 0.78 (0.60–1.02).

**Intervals of the rates.** The 200 refits were repeated on the same resamples of departments, with the department spread searched again in each (`RULE-refits.md`, amendment 1; `intervalos.csv`). **The published intervals are close to the corrected ones** (until 2026-12-28 this said "close to right"; both are too narrow: `../rates-coverage/`)**:** in the
middle group of each table the corrected one is 0.90 to 1.02 times as wide, and no published rate lies outside its corrected interval. By the rule set beforehand (an end that moves by more than 10% of the rate), 79 of the 286
intervals changed.

| Table (`reports/probabilidades/cruce_N.csv`) | Groups | Corrected width over published width, lowest to highest | Median | Changed |
|---|---|---|---|---|
| 1 | 20 | 0.88 to 1.30 | 0.97 | 6 |
| 2 | 20 | 0.78 to 1.19 | 1.00 | 6 |
| 3 | 40 | 0.85 to 1.08 | 0.99 | 4 |
| 4 | 80 | 0.74 to 1.21 | 1.02 | 18 |
| 5 | 40 | 0.85 to 1.24 | 0.97 | 12 |
| 6 | 30 | 0.81 to 1.23 | 0.98 | 7 |
| 7 | 20 | 0.79 to 1.04 | 0.90 | 11 |
| 8 | 36 | 0.72 to 1.24 | 1.01 | 15 |

A first version held the department spread at 0.60 in every refit and gave narrower intervals (`intervalos_fijo.csv`). A sensitivity run showed that their width depends on that value, so it was replaced. In the 200 resamples the spread
runs from 0.05, the lowest value allowed (reached in 11), to 1.33, with a median of 0.51. The spread between municipalities was held at 0.80.
The sensitivity run, on 40 of the resamples and the first table (numbers added 2026-12-31): with the spread held at 0.36 the intervals are 0.534 to 0.715 times as wide as at 0.60, and at 0.66 they are 1.094 to 1.158 times as wide (`intervalos_fijo.json`). In the final run no refit was left out: all 200 were used. **Whether each one converged was not recorded.** `intervalos.json` only says that the score curved upwards at the last step of the search in all 200, and that 11 stopped at the lowest spread allowed.

**The control the rule asked for before those refits** (added 2026-12-31; until then no page gave its result). On the full data the search had to give a department SD within 0.03 of 0.60 and a score within 0.2 of 2,301,124.58.
It ran on 2026-12-26 and passed: SD 0.598, score 2,301,124.58, after 2 rounds, not at a limit (`control.json`).
- **The record:** the program's own line, kept in the work session's log on the author's computer and copied into `control.json`. The commit of the amendment and `search.R` says "control passes". The run ended at 12:56 and the first searched refit at 12:59. The limits and the result entered git in that same commit, so git does not show which came first.
- **What it shows:** started from an SD of 0.5, the search finds the known answer on the full data. It does not show that it found the best answer in each of the 200 resamples, nor that the model is right.

**The comparison of the three models, repeated** (`comparacion_modelos.json`; an exact Laplace REML fit of the logistic model for every department held out, a different method from the rest of this page). With the published call
it gives the published scores back to the last printed digit.

| Logistic model, departments held out | Log loss | Calibration slope (intercept) | After recalibration |
|---|---|---|---|
| Published | 0.011137 | 0.836 (0.075) | 0.011253; slope 0.942 (−0.085) |
| Corrected | 0.011132 | 0.840 (0.105) | 0.011217; slope 0.972 (−0.036) |

It still passes the calibration rule, and the other two models never used this call, so the choice stands.

## How sure is the correction?

- **A second program, written from scratch and run blind, agrees** (`docs/checks/part4-replication/`): SDs of 0.591 and 0.818, and the same four conditions pass Holm with the model's own intervals.
- **The search kept its starting values,** 0.60 and 0.80: its last step did not improve the score by more than the noise. The second program puts the best at 0.59 and 0.82, 0.10 score units better. The coefficients differ by
  at most 0.045 standard errors. By the same exact criterion, the worst of the 18 fits that leave a department out is 0.22 units short (`docs/checks/fit-audit/`).
- **Made-up data with known answers** (`validacion.csv`): the usual call finds a department SD of 0.46 with few rows and 0.0006 when the same data are split into many sparse rows, and says "converged" both times. The
  corrected search gives 0.4639 in both.
- **The department SD itself is uncertain:** 95% interval 0.39 to 0.95.

**The side runs were fitted again too** (`docs/checks/part4-robustness/`). What we had said about filling in the unknown departure years was wrong: every rate rises (1% to 17%), and none falls. Without the add-back, the urban share
passes Holm and housing no longer does, with the model's own intervals, which assume one association for all departments.

**Not redone:** the score on the 4 departments set aside, which would mean reading the sealed file again. Those 4 are not a clean holdout.

**How it was missed.** The fit reported convergence. The audit card noted that the variances had not been read (C3, a flag), and nobody read them. **Rule for the next fit:** print every variance, and fail a fit whose variance is near 0
until a second search agrees.

---

# Method, as committed after trial fits and before the final numbers

What was known by then: a review of other scripts, not published here,
suspected the fault on made-up traits; on the real development cells, the published fit has a department SD of 0.02 and a score (fREML, lower is
better) of 2,301,150.05, and fixing the SDs at 0.5 and 0.8 gives 2,301,124.89. Those trial fits also showed women against men unchanged (−1.474), urban share near
−0.33 (published −0.245) and education near 0.31 (published 0.401).

## The fault

`src/part4_glm.R` and `src/part4_coef.R` call `bam(..., method = "fREML", discrete = TRUE)`, as the pre-registration says. On 2.28 million sparse rows the search for
the variances stopped with the department SD near 0 and still reported convergence. The model written in the rule has a department effect; the fitted one
in effect had none. `docs/results-part4.md` section 7 said that these variances had not been checked.

## The correction

- **Same model, data, terms and engine.** Only the search changes: the SDs are fixed, the score is read, and a quadratic on the log SDs finds the lowest
  score (`fit.R`), repeated until the SDs move by less than 10%.
- **Data:** the 18 development departments, from a file of cells extracted before (not in this repository). No sealed file is read again, so the
  score on the 4 departments set aside is **not** redone here.
- **Outputs:** the 41 coefficients; intervals leaving out each department (t, 17 degrees of freedom) with Holm over the 12 conditions; the four slopes that may differ by department; the
  held-out predictions of the 18 folds with their calibration; the recalibration map of Amendment 1 and the rates it gives; then the 200 refits behind the published intervals.
- **Reading:** this is a correction of a computing fault, made after the results. The published tables stay, marked as superseded where they differ. A published statement changes if its number moves beyond
  its last printed digit, and a verdict changes if its interval or its Holm value crosses the line it was judged by. Everything that changes is listed.

## Can it be trusted?

`validate.R`: simulated data with known SDs, once with few rows (where the usual call works) and once with every cell split into many sparse rows (where it fails). The corrected fit must give the same answer in both.

## To repeat

- **From a clone,** the simulated data only, from the project folder, with `DIR` an existing folder outside the repository (it needs about 0.8 GB):
  `Rscript docs/checks/part4-variance/validate.R DIR`, then `Rscript docs/checks/part4-variance/fit.R DIR/few.csv DIR/few 0 none` and the same with `many` in place of `few`
  (2 and 13 minutes on a busy Mac). The SDs are in `DIR/usual.csv`, `DIR/few_coef.csv` and `DIR/many_coef.csv`; compare them with `validacion.csv`.
- **Not from a clone:** the fits on the real cells (`fit.R`, `final.R`, `search.R`, `assemble.py`, `refit_intervals.py`). Their input, called `TRAIN_CSV` or `train.csv` in the scripts, is made from
  INE's 2018 microdata and is not in this repository. The aggregate tables here can be checked against each other.
