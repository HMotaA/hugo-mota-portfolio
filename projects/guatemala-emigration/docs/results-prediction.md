# Prediction comparison: can 2002 conditions predict a held-out department's 2008–2018 emigration?

Pre-registered: plan §5 steps 5–7, `docs/prereg-part2.md` amendments 2 and 3 (committed before any prediction was
scored). Source tables: `reports/prediccion/` (`src/compare.py`, `src/predict_*.py`, `src/glmm_pred.R`). 18 folds,
each holding out one whole development department; 266 held-out predictions in all. The locked test departments were
not used.

## Answer

**In development, none of the study's main models predicted detectably better than earlier emigration, the baseline (b).** With all 18 departments, no later model built on the same 2002 conditions passed the 0.5-point rule for this outcome (the best gained about 0.5, with an interval that includes zero); one passes when either of two departments is left out (exploratory, `docs/checks/finding3/`, `docs/checks/gp-starts/`, `docs/checks/theme-gains/`). For another, an average, half the earlier-emigration baseline and half the mean of the four main models, the interval is above zero, but not after adjusting for the number of tries. The finding is fragile: without one department, boosting gains 0.73 points (0.1 to 1.2) and passes the rule (exploratory). Searched from many more starts, the two Gaussian processes keep their verdicts: (e) also passes without one department, but weakly, as its stricter interval includes zero, and (e-linear) never does (exploratory, `docs/checks/gp-starts/`). That baseline is the department's rate; a municipality's own history, tried later, does far
better (section "A municipality's own history"). The 4 test departments,
opened once afterwards, **question** that finding (step 9 below). The rule needed a gain of at least 0.5 points in
mean absolute error with a 95% interval above zero. The best gain was +0.32 points (−0.13 to +0.72, 95% interval):
"no detectable improvement at this sample size". How large a gain could it have detected? By simulation (computed
after, 2026-12-16; section "What the comparison could detect"), the rule finds a real gain 4 times in 5 only from **0.70 to 1.31 points**,
depending on the model; the observed gains (+0.19 and +0.32) are well below that. In simulations
(exploratory, computed after, 2026-12-30, `docs/checks/design-power/`), if conditions act in a simple, straight-line way, a gain of 1.5 points would probably have been found and one of half a point in roughly 3 to 4 of 10 cases; for 1 point the answer runs from under half to nearly always, depending on assumptions.
**So this argues against a large, simple gain, not against a small one, nor against one that comes only from conditions in combination (there, 1 point would be found in roughly 1 to 4 of 10 cases).**

(a), called the national mean, is one mean of the departments fitted on, not of the whole country.

**Reading error** (M4, `docs/results-error-budget.md`, rule 5d6375d), for the finding that no main model beat (b): Reading
error: 0 of 200 draws changed a model input, and the claim held in 200 of 200. Not covered: table 16, the department
totals, single misreads (the column totals rule them out) and readings not on record. Table 16 is the only input of
(b).

| Model | MAE, points (municipality-weighted, primary) | MAE, points (household-weighted) | Gain over (b), 95% interval | Calibration slope | 90% interval coverage | Calibrated |
|---|---|---|---|---|---|---|
| (a) national mean | 4.00 | 3.39 | −0.56 (−1.11 to +0.02) | not meaningful* | 90% | no |
| **(b) earlier emigration only** | **3.45** | 2.95 | — | 1.16 | 89% | **yes**† |
| (c) multilevel model, all inputs, spatial term | 3.46 | 2.53 | −0.01 (−0.80 to +0.57) | 0.70 | 88% | no (slope) |
| (d) gradient boosting | 3.25 | 2.33 | +0.19 (−0.59 to +0.78) | 0.75 | 89% | no (slope) |
| (e) Gaussian process, all inputs | 3.95 | 3.19 | −0.51 (−1.26 to +0.01) | 0.06 | 79% | no |
| (e) Gaussian process, earlier emigration as linear mean | 3.13 | 2.31 | +0.32 (−0.13 to +0.72) | 0.76 | 83% | no (slope) |

\* (a) predicts one value per fold, so its slope only reflects 18 fold means; it is shown, not read.
† "Calibrated" means the pre-registered rule only: a slope within 0.8–1.2 (1.16) and 90% intervals covering 80–97%
of held-out municipalities (89%). It does not cover the level: like every model, (b)'s municipality-weighted mean
prediction is 1.28 points below the mean municipal share (calibration-in-the-large, below). Footnote added
2026-12-15 (T-005); no number changed.

**Model (c)'s row depends on how its graph rule is read** (added 2026-12-30, `docs/checks/fold-graph/`). The rule says that the graph of neighbours is "rebuilt over the training municipalities" in each fold, and not how.
The published row uses the graph of all municipalities without the edges that touch one left out. The words also allow a new triangulation of the training municipalities. Both rows, the second exploratory and computed after:

| (c) | MAE, points | MAE, household-weighted | Gain over (b), 95% interval | Slope | Coverage | Calibrated |
|---|---|---|---|---|---|---|
| **Edges dropped (published)** | 3.46 | 2.53 | −0.01 (−0.80 to +0.57) | 0.70 | 88% | no (slope) |
| Triangulated again (computed after) | 3.24 | 2.16 | +0.20 (−0.13 to +0.52) | 0.87 | 88% | yes |

**No model beats (b) by the 0.5-point bar in either reading.** That (c) is not calibrated does depend on the reading, and the new slope is loosely known (its interval, with departments resampled, is on the check's page). One fold holds more than all of the main run's gain in error; over the other 17 together the new graph is slightly worse (both computed after, from a cold audit). It is calibrated in 4 of 4 runs with the new triangulation and in none as published; the runs share most of their data, so this is close to one result. The study's own record from before any prediction ([D-20](data-decisions.md)) points to the published reading, though the rule does not say it. The published row stays the study's answer; the test departments were not predicted again.

## Reading

- Base rate is 3.83%; an average miss of 3.1 to 4.0 points is close to the rate itself. Once a department is
  unseen, the 2002 inputs account for little of how municipal emigration varies.
- The richer models (c, d, e-linear) do better on the **household-weighted** score (2.3–2.5 vs 2.95 points): they
  fit large municipalities better. That score is secondary by pre-registration and decides nothing.
- They are **over-confident**: slopes of 0.70–0.76 mean that where two of their predictions differ by 1 on the log-odds
  scale, the outcomes differ by only 0.70–0.76 on average. Their predictions still vary less than the outcomes do
  (standard deviation 0.67 to 0.94 against 1.16 on that scale, over the 251 municipalities whose count is shown;
  the slopes are over all 266).
  Corrected 2026-12-24: this said the predictions vary more.
- The Gaussian process with earlier emigration inside the kernel fails (slope 0.06): a department-level value acts
  like a department label, which a held-out department cannot use. Putting it in the linear mean fixes that, as the
  plan anticipated.
- Boosting's inner tuning stopped early in every fold (50 to 200 trees at learning rate 0.05; depth 2 in 11 folds).
  **50 is the smallest count tried** (the search steps by 50), and it was chosen in 7 of 18 folds and on the test
  fit, so the best count may be lower than the grid allows.

## Disclosures from the ds-audit (descriptive, computed after; `docs/ds-audit-parts1-3.md`)

- **GP limits (C3).** The automatic input weighting switched some inputs off, with their length scales at the
  1,000 upper bound: Labour in 16 of 18 folds and Age in 11. In the seed rerun, the noise level sat at its 10⁻⁶
  floor in 39 of 108 fits. There the GP fits training points almost exactly, so its intervals come from the kernel
  alone. (e)'s 90% coverage is 78.6% in development (too narrow; a replication found that the optimiser missed a better fit in 2 of 18 folds, and with it coverage is 81.2%, inside the limits, while the slope still fails) and 95.2% on the 63 shown test municipalities. In the stored notes, earlier
  emigration's length scale in (e) reached its 0.01 floor in fold 9: the department-label failure above. The seed
  rerun hit the 0.01 floor in 4 of 108 fits, on input 9. That is earlier emigration in (e) or distance to the
  capital in e_lineal; the log does not say which model.
- **Seeds (E2;** `docs/rule-seeds.md`, B-017**).** Three more seeds per fold change no verdict. e_lineal's MAE is 3.13
  to 3.20 points over 4 seeds, and (e)'s slope is 0.04 to 0.14. Neither is calibrated with any seed
  (the three added seeds: `reports/semillas/gp_puntajes.csv`; the published one: `reports/prediccion/puntajes.csv`). Of the other scores, e_lineal's household-weighted error is 2.31 to 2.35 points and its 90% coverage 83.1% to 83.5%; (e)'s are 3.15 to 3.24 points and 78.6% to 81.2%.
- **Calibration-in-the-large (D3).** Every model's municipality-weighted mean prediction is below the mean
  municipal share, by 0.8 to 1.5 points in development: (a) −1.50, (b) −1.28, (c) −1.24, (d) −0.81, (e) −1.35,
  e_lineal −1.08. Household-weighted, the gaps are small (−0.45 to +0.19). The models fit the household rate (3.83%),
  but small municipalities have higher shares (mean municipal share 5.29%), so the municipality-weighted score
  carries a level gap. This is part of every model's MAE, and its size differs by model.
- **What (c) predicts (D).** For a held-out department, (c) sets the department and municipality effects to zero.
  That predicts a typical municipality (median prediction 3.07%, against a median observed share of 3.26%), not the
  mean. It suits a median-type error such as MAE, but it is a different target from (b) and (d).
- **The interval method (D5).** The gain intervals resample 18 unequal departments (5 to 31 municipalities each). A
  percentile bootstrap over so few clusters tends to give intervals that are too narrow. "No detectable gain" stands,
  but the intervals are approximate.
- **Test better than development (F2).** All six models miss by less on the test departments than in development
  (for example (d): 2.03 against 3.25 points). Two development departments, 13 and 9 (55 municipalities), carry
  much of the development error. Without them, development MAE is 2.4 to 3.1 points, close to the test values. So
  the likely reason is that the 4 test departments are easier, not that the models are better; 4 departments can't show which.

## Checks

- **Exact reproduction:** the committed code's four output files are byte-identical to the hidden reference run.
- **Independent recompute:** the MAE of (a) and (b) recomputed in R with its own fold loop: 4.002887 and 3.447077,
  equal to six decimals.
- **Rules before results:** amendment 3 (comparison details) was committed and pushed before any prediction was
  scored; one run was stopped for processor overload before it wrote any result, and restarted with the same models and only one math thread per worker.
- **Test departments** were locked until plan step 9 (below).

## Second readings (`src/summaries.py`, B-012)

**Length-scale rule (plan §5 (e), first GP run).** An input is read only if it ranks in the top 3 by shortest length
scale in at least 80% of the 18 folds (`reports/prediccion/escalas_gp.csv`): distance to the Mexican border (18 of 18),
distance to the capital (17) and earlier emigration (17). No theme index passes (Services and Mayan language 1 each).
**Caveat:** this run is the miscalibrated one (slope 0.06), so the reading says what that GP leaned on, not what drives
emigration; it agrees with the per-theme models only in pointing at geography and earlier emigration.

**Errors per held-out department** (`reports/prediccion/errores_departamento.csv`, mean absolute error in points):
- Department 13 (31 municipalities, the largest fold) has the largest misses for (a) and (b), and large ones
  for every model: 5.7 (e, linear) to 9.5 (a). Department 9 (24 municipalities) follows, 5.0 to 8.1, the largest for
  (e). The largest are in department 17 for (c), 7.1, and in department 8 for (d) and (e, linear), 6.5.
- Model (c) fails on department 17 (12 municipalities): 7.1 points against 0.75 to 1.6 for the others; its fixed part
  extrapolates badly there. Model (d) fails on department 8 (8 municipalities): 6.5 against 1.7 for (a).
- No model is best everywhere, which is what the wide intervals of the comparison already say.

## Step 9: the 4 test departments, opened once (2026-12-09)

Rule committed before opening: `docs/rule-step9.md`. Each model was fitted once on all 266 development municipalities
and scored on the 65 municipalities of San Marcos, El Progreso, Suchitepéquez and Baja Verapaz (test base rate
4.82%, from the sealed file and not reproducible from a clone, against 3.83% in development). With 4 departments there is no interval and no ranking (plan §5 step 9).
Source: `reports/prueba/` (`src/step9.py`, B-013).

| Model | Test MAE, points (municipality-weighted) | Worst development department | Gain over (b) on test | Calibration slope ‡ | 90% coverage ‡ | Calibrated, all 65 |
|---|---|---|---|---|---|---|
| (a) national mean | 3.12 | 9.48 | −0.31 | 0.50 | 100% | no |
| (b) earlier emigration only | 2.82 | 7.13 | — | 1.46 | 98% | no (slope) |
| (c) multilevel model, spatial term | 2.32 | 7.10 | +0.50* | 0.82 | 100% | yes |
| (d) gradient boosting | **2.03** | 6.53 | **+0.79** | 0.94 | 100% | withheld |
| (e) Gaussian process, all inputs | 2.75 | 8.13 | +0.06 | 0.97 | 95% | yes |
| (e) Gaussian process, earlier emigration linear | 2.69 | 6.47 | +0.13 | 0.88 | 92% | yes |

\* Just under the 0.5-point threshold before rounding.

Weighted by households, as the rule also asked (added 2027-01-01), the test errors are 2.9 (a), 2.6 (b), 2.3 (c), 2.0 (d), 2.5 (e) and 2.5 (e, linear) points.

‡ Over the 63 municipalities whose count is shown (computed after, D-40). The
suppression rule withholds them over all 65. "Calibrated" is still the pre-registered verdict over all 65, except
(d)'s, which the same rule withholds.

**What the pre-registered rule says.**
- **Consistent:** every model's test error is well inside its range across the 18 development departments.
  This check is weak by design: it could only fail above each model's worst development department (6.5 to
  9.5 points), against test errors of 2.0 to 3.1. It rules out a breakdown, not a small shift.
- **Development conclusion "questioned":** on the test departments, gradient boosting (d) misses by 0.79 points
  less than (b), at or above the 0.5-point threshold. The rule says this questions the development finding; it does
  not declare a winner.
- **That verdict is weak evidence** (exploratory, computed after, 2026-12-28; `docs/checks/committee/`). Over all 3,060 ways to pick 4 of the 18 development departments, with the
  models' gain taken away, some model still reaches 0.5 points in 30% to 63%, depending on how the gain is removed, on whether (a) counts and on the size of the departments. With the gains as observed it is 43% to 51%,
  so the rule hardly tells the two cases apart. Boosting's own +0.79 is less ordinary: by chance it reaches that in 4% to 15%. But boosting was not named in advance, and some model reaches 0.79 in 12% to 37%. The test departments seem easier than these 18, so the
  rates there may be lower.

**Reading (descriptive, computed after the rule).**
- Gradient boosting's error is lower than (b)'s in all 4 test departments. In development it was lower in 12 of 18,
  with a mean gain of +0.19 (−0.59 to +0.78) points, 95% interval.
- Taken together, the richer models may help a little, but 18 + 4 departments cannot show it at the
  pre-registered bar. The honest claim is: "no detectable improvement over earlier emigration in development; the
  test departments lean towards the richer models (gradient boosting and the multilevel model)".
- On the test departments (b) fails calibration (slope 1.46 over the 63 shown), while (c) and both GP variants pass.
  (a) also fails by the rule, but it predicts one value for every municipality, so its slope is not read.
  This differs from development and is read only as a warning that 4 departments make calibration unstable.
- No model or rule changes because of these numbers, and nothing is refitted.

**Checks.**
- **Exact reproduction:** the accepted code's outputs (4 files and the combined dataset) are byte-identical to an
  independent reference run.
- **Independent recompute in R:** all test MAEs, gains and per-department errors equal to six decimals. The observed
  counts match `sealed/target_2018_test.csv` (65 municipalities).
- The GP printed convergence warnings (length scales and noise level at their bounds), as in development; they are
  explained under "Disclosures from the ds-audit" above and listed in `reports/disclosed_warnings.json`.

## Post hoc: model (d) tuned on the scored metric (post hoc, computed after, 2026-12-16)

The pre-registered (d) chose its depth and tree count by the inner binomial deviance, which weights municipalities
by their households, while the comparison scores the municipality-weighted MAE. This run asks whether tuning (d) on
the scored metric changes the verdict. Rule committed and pushed first: `docs/rule-posthoc-d.md` (commit e1afed7).
Code `src/predict_ml_posthoc.py` (B-054); output `reports/prediccion/posthoc_d_mae.csv`. Same 18 folds, fold frames
and boosting settings; only the choice changes, to the lowest pooled inner MAE over the whole grid (ties to fewer
trees, then depth 2). It never replaces the pre-registered (d) above.

| Model | MAE, points (municipality-weighted) | MAE, points (household-weighted) | Gain over (b), 95% interval | Calibration slope | 90% interval coverage | Calibrated |
|---|---|---|---|---|---|---|
| (d) gradient boosting, pre-registered | 3.25 | 2.33 | +0.19 (−0.59 to +0.78) | 0.75 | 89% | no (slope) |
| (d) tuned on municipality MAE, post hoc | 3.23 | 2.31 | +0.22 (−0.62 to +0.82) | 0.83 | 89% | yes |

- **The verdict held:** tuned on the metric it is scored on, (d) still does not beat (b) detectably. The gain moves by 0.02
  points and its interval still spans 0.
- **The calibration slope moved into the pre-registered range** (0.75 to 0.83), so the post-hoc (d) passes the
  calibration rule. This is a post-hoc reading and does not change the pre-registered result; it does show that
  (d)'s calibration verdict depends on a tuning choice.
- The chosen settings are small in every fold: 50 to 350 trees, depth 2 in 13 of 18 folds.
- **Checks:** the accepted code's three output files are byte-identical to an independent reference run, and a
  second run gives the same hashes. MAEs, coverage, the gain's point estimate and the slope were recomputed in
  DuckDB and agree to 12 decimals; the pre-registered (d) row equals `puntajes.csv` and `comparacion.csv`. The run
  printed no warnings; a warning planted through the same capture path was found (ds-audit C1).

## What the comparison could detect: minimum detectable effect (computed after, 2026-12-16)

Rule committed and pushed first: `docs/rule-mde.md` (commit efc8546). Code `src/mde.py` (B-055); output
`reports/prediccion/mde.json`. For each model, the per-municipality error differences from (b) are centred (true gain
0, the observed spread and department clustering kept). 1,000 samples of 18 departments drawn with replacement each
get the pre-registered rule (gain at least 0.5 points, lower bound of 2,000 department resamples above 0). A true
gain shifts the estimate and every resample by the same amount, so each sample has an exact gain above which the rule
fires; the minimum detectable effect (MDE) is the gain at which it fires in 80% of samples.

| Model | Observed gain over (b), points | MDE at 80% power, points | Chance the rule fires if the true gain equals the observed one | SD of the simulated estimate, points |
|---|---|---|---|---|
| (a) national mean | −0.56 | 0.80 | 0% | 0.30 |
| (c) multilevel model, spatial term | −0.01 | 1.31 | 4% | 0.37 |
| (d) gradient boosting | +0.19 | 1.10 | 15% | 0.36 |
| (e) Gaussian process, all inputs | −0.51 | 1.23 | 0% | 0.36 |
| (e) Gaussian process, earlier emigration as linear mean | +0.32 | 0.70 | 20% | 0.22 |

- **Reading:** with 18 departments, the rule needs a real gain of about 0.7 to 1.3 points, about a fifth to two fifths
  of (b)'s 3.45-point error, to be found reliably. Even if the observed gains were the true ones, the rule would have
  fired only 15% (boosting) to 20% (GP with the linear mean) of the time. "No model beat (b)" therefore says the
  design could not detect gains of the size seen; it does not show that the richer models do not help.
- **The low end, 0.70, is optimistic** (added 2026-12-30, `docs/checks/design-power/`). The simulation above moves every error by the same amount, so the estimate is as noisy at a large gain as at none.
  Refitting the models on simulated data gives, for e-linear, the model behind the 0.70, 0.95 points at the study's own noise, and 1.26 if the noise is left to grow with the gain as it does in the simulations (one program only).
- The MDE exceeds the 0.5-point bar for every model. For most, the interval condition sets what can be detected. For
  e-linear, the best model, the bar matters as much: on the 251 shown rows the bar alone gives 0.70 points, the interval alone
  0.67 and both together 0.72, against 0.70 on all 266 (computed after, 2026-12-26; `docs/checks/second-look/detectable_gain.py`).
- **Limits:** the simulation treats the 18 departments as exchangeable and resamples them with their observed
  municipality counts; it uses the errors already read, so it is descriptive, not pre-registered.
- **Checks:** the accepted code's output is byte-identical to an independent reference run, and a rerun gives the
  same hash. For 100 samples each of (d) and e_lineal, the rule applied directly at municipality level, just above
  and just below each sample's threshold, agreed in 400 of 400 cases. The run printed no warnings; a warning planted
  through the same capture path was found (ds-audit C1).

## A municipality's own history predicts far better (exploratory, computed after, 2026-12-26)

The baseline (b) knows only the department's 1992–2002 rate. The 2018 census also dates departures from 2002, so each municipality's share of households
with someone who left in 2002–2007 can be built. Rule and code: `docs/checks/municipal-history/` (rule committed at 4c00b33, before any relation with the
outcome was computed; amended at 90cc498 after a restart). Development departments only.

| Model | MAE, points | Gain over (b), 95% interval | Calibrated |
|---|---|---|---|
| (b) department's 1992–2002 rate | 3.45 | — | yes |
| (h) the municipality's own 2002–2007 history, alone | 2.04 | +1.41 (0.75 to 1.97) | yes |
| The department's 2002–2007 rate | 3.05 | +0.40 (−0.07 to 0.81) | yes |

- **It passes the 0.5-point rule,** which no published model did in development. It also passes when households with departures in both periods are left out, +0.81 (0.38 to 1.18),
  and for 2009–2018, +1.27 (0.63 to 1.81).
- **With a place's past known, 2002 conditions do add:** the multilevel model with history misses by 1.40 points, +0.64 (0.35 to 0.94) better than history alone, and both
  Gaussian processes pass the rule too (+0.63 and +0.57 at the best fits found, corrected 2026-12-26; published 0.66 and 0.58); boosting, +0.48 (0.20 to 0.76), just does not. A simple model with
  history and all 12 conditions reaches 1.46, so the gain is not only the form of the models.
- **Nobody could have used it in 2002 or in 2008.** The history comes from the same 2018 census as the outcome. It is a benchmark, not a forecast.
- **Uneven reporting could make part of this gain: roughly a fifth,** at the unevenness the 2018 census suggests, as if 90% of municipalities listed between 22% and 78% of their emigrants. It
  could make all of it only if places listed anywhere from about 9% to 91%. The census cannot rule that out, because it does not show households that never declare an emigrant.
- **The same households are not counted twice:** with history from one half of a municipality's households and the outcome from the other, the gain is 1.35 points, and it passes the rule in all 200
  random splits.
- **Part of the gain is newer and more local data.** Of the 1.41 points, 0.40 comes with the department's own 2002–2007 rate and 1.01 with the municipal detail. The 2002 report gives
  no emigration by municipality. The gain is smaller without the three departments that carry most of it (0.79).
- **What it means for "Answer" above:** no 2002 condition added detectably to the *department's* earlier emigration in average error. Boosting did partly order municipalities inside departments (mean rank correlation 0.34, 0.15 to 0.52; exploratory), which (b) cannot do. The municipality's own past predicts better than either. That fits places that persist, but does not show why: distance, land or networks would leave the same trace.
- **With that history held fixed,** the urban share keeps its association, −0.18 (−0.25 to −0.10), and it survives a Holm adjustment over six tests. Corrected for noise in the history it is −0.16 (−0.22 to −0.10). The border distance
  falls to half. Education changes sign, and the department's earlier emigration is no longer distinguishable from zero. This is another question: where emigration was higher than a place's past
  suggests. History comes after 2002, so this is not an effect of the urban share.

## The three promised sensitivity runs (2026-12-26)

Rule `docs/rule-sensitivity.md` (937ce94); the runs are described in `docs/results-part2.md`. Development departments only.
Gain over (b), earlier emigration alone, in points of mean absolute error:

| Model | Published | Without split municipalities | 2009–2018 | Upper bound |
|---|---|---|---|---|
| (a) one mean | −0.56 (−1.11 to +0.02) | −0.54 (−1.07 to +0.02) | −0.51 (−1.03 to +0.04) | −0.68 (−1.33 to −0.01)* |
| (c) logistic | −0.01 (−0.80 to +0.57) | +0.09 (−0.47 to +0.53)* | +0.03 (−0.72 to +0.59)* | +0.08 (−0.72 to +0.70)* |
| (d) gradient boosting | +0.19 (−0.59 to +0.78) | +0.34 (−0.37 to +0.85) | +0.32 (−0.40 to +0.86) | +0.25 (−0.69 to +0.92) |
| (e) Gaussian process | −0.51 (−1.26 to +0.01) | −0.56 (−1.27 to −0.05)* | −0.41 (−1.11 to +0.08) | −0.40 (−1.35 to +0.20) |
| (e-linear) | +0.32 (−0.13 to +0.72) | +0.24 (−0.32 to +0.69) | +0.31 (−0.12 to +0.68) | +0.42 (−0.08 to +0.86) |
| **Corrected 2026-12-26:** (c) | no change | no change | no change | +0.10 (−0.68 to +0.70)* |
| (e), corrected | −0.47 (−1.22 to +0.06) | −0.53 (−1.24 to −0.02)* | −0.40 (−1.10 to +0.08) | −0.53 (−1.43 to +0.09) |
| (e-linear), corrected | no change | +0.32 (−0.13 to +0.71) | no change | +0.35 (−0.23 to +0.86) |

**Corrected on 2026-12-26** (`docs/checks/fit-audit/`, computed after): nine of the 162 fits of (c), (e) and (e-linear) in these runs had stopped before a better answer. The rows (c), (e) and (e-linear) are
as published; the corrected rows have every fold at the best answer found (141 starts for each Gaussian process), and are the ones to read. No verdict changes. `reports/sensibilidad/` keeps the published values.

**With the graph of (c) triangulated again** (computed after, 2026-12-30, `docs/checks/fold-graph/`) its gains are +0.12 (−0.19 to +0.46), +0.23 (−0.10 to +0.53) and +0.24 (−0.24 to +0.60), and it is calibrated in all three runs, where the published fits are not (the runs share most of their data, so this is close to one result). It still beats (b) in none.

**"No model beat (b)" held in the three runs.** No gain reaches the 0.5-point bar with an interval above 0; the largest is
0.35 (−0.23 to 0.86), model (e-linear) in the upper-bound run (published as 0.42, −0.08 to 0.86).

Five of the 15 gains changed (*) by the rule. For (c), the sign flips in every run, from −0.01 to between 0.03 and 0.10 (published as 0.09):
no signal in either. The Gaussian process (e) without split municipalities, and the one mean (a) in the upper-bound
run, are now worse than (b) with an interval below 0. For the Gaussian process this is at the edge, not firm: with every fold at the best answer found its interval ends at −0.02, and in a
second replication at 0.00 (`docs/checks/replication-2/`, computed after). In the main run, too, two of its 18 folds had stopped early: at their best the error is 3.91 points, not 3.95, and it still does not beat (b)
(`docs/checks/fit-audit/`). Boosting (d), not calibrated in the main run (slope 0.75), is calibrated in all three (0.87, 0.86 and 0.81). Scores, slopes and coverage are in
`reports/sensibilidad/puntajes.csv`.

**Warnings.** The Gaussian process again printed convergence warnings: length scales and the noise level at their
bounds, the same kinds explained under "Disclosures from the ds-audit" above
(`docs/checks/sensibilidad/warnings.txt`).
