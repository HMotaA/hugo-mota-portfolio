# Pre-registration, Part 4: probability of leaving by traits (committed 2026-12-13, before any model is scored)

**Status: binding.** Written from `docs/design-part4.md` (v2) and plan §6b. It changes only by dated amendments
appended at the end. The plan's winner rule, calibration limits and wording rule are copied here, not changed.

## 0. What existed before this commit (disclosed)

- **Cells** (`src/person_years.py`, B-028; `sealed/person_years/`). Only totals were read. Run (a): 100,444,352
  person-years, 173,925 events, 6,640,397 cells, equal to an independent recount from the raw files. Run (b): 20
  imputations, 100,499,447 to 100,501,102 person-years, 182,178 to 182,401 events.
- **Timing run** (design step 4): one logistic fit with department and municipality random intercepts on the 18
  development departments (2,278,657 core cells) took **39.4 s** and converged. The 30-minute limit is not reached,
  so **the municipality random intercept stays**. No coefficient was read.
- **Timing probe** for the other two models on 17 departments, fit only: gradient boosting 28.9 s; one MLP epoch
  8.3 s. Nothing was predicted or scored.
- No Part 4 model has been scored and no association between a trait and the outcome has been read.

## 1. Data

- **Risk set (plan §6b, design step 3, copied):** ages 10–59. A stayer (2018 member of a private household) gives
  one row for each year 2008–2018 in which their age, PCP7 − (2018 − t), is 10–59, with event 0. A listed emigrant
  who left in year y in 2008–2018 gives one row for each t from 2008 to y in which PEI4 − (y − t) is 10–59, with event
  1 only in row t = y. People enter at the later of 2008 and the year they turn 10 and leave at 60. Emigrants who
  left under 10 count only as household children. Run (a) gives year-9999 emigrants no rows. Run (b) draws their year
  from their 2002 municipality's declared years 2002–2018 (20 imputations, D-29); a draw in 2008–2018 enters as
  above. Unlisted emigrants have no rows (a stated undercount).
- **Bake-off data:** run (a) cells of the 18 development departments, keyed by department, `muni_2002` and the core
  keys (sex, 5-year age band, year 2008–2018, area, identity-language, size band, children band), with the 12
  municipal inputs of plan §4 (`src/part4_data.py`, B-029). The PCA fit and z-scores use all 266 development
  municipalities. That span includes each held-out fold's municipalities; this is by design, since the fit uses no
  outcome.
- **Unit of fit:** the cell (person-years `py`, events `ev`). The binomial fit on cells equals the person-year fit.

## 2. Models (same inputs, same cells, same folds)

1. **Logistic regression** (`src/part4_glm.R`, B-030): mgcv `bam`, binomial on `cbind(ev, py − ev)`, the 7 keys as
   factors, the 12 inputs linear, `s(dep, bs = "re")` and `s(muni_2002, bs = "re")`, fREML, `discrete = TRUE`.
   Held-out cells get both random intercepts at 0.
2. **Gradient boosting:** scikit-learn `HistGradientBoostingClassifier(max_iter=300, learning_rate=0.1,
   max_leaf_nodes=31, early_stopping=False, random_state=0)`, the 7 keys as native categorical features, the 12
   inputs numeric, no department input.
3. **MLP ensemble:** 5 × `MLPClassifier(hidden_layer_sizes=(64, 32), activation="relu", solver="adam",
   learning_rate_init=0.001, alpha=0.0001, batch_size=8192, max_iter=20, early_stopping=False)`, keys one-hot, the
   12 inputs as z-scores, no department input. Seeds: stream 2 of `SeedSequence(20261209)`, spawned 5 times. The
   ensemble prediction is the mean of the 5 probabilities. 20 epochs is fixed from the timing probe (5 seeds × 20
   epochs ≈ 15 min per fold); a convergence warning at 20 epochs is reported, not acted on. The same 5 seeds are
   used in every fold. The spread of held-out L across the 5 members is reported, labelled "training variation, not
   a confidence interval".
- **Rows for models 2 and 3:** each cell gives a row with label 0 and weight `py − ev`, and, if `ev > 0`, a row with
  label 1 and weight `ev`. Weights are divided by their mean within each fit (a fixed convention).

## 3. Validation and score

- **Leave one department out** over the 18 development departments, folds ordered by department code (fold index
  0–17): each fold fits all three models on 17 and predicts the held-out department's cells.
- **Score:** held-out log loss per person-year, pooled over all folds:
  L = −Σ [ev · log p + (py − ev) · log(1 − p)] / Σ py, with p clipped to [1e-12, 1 − 1e-12].
- **Winner rule (plan §6b, unchanged).** Order of simplicity: logistic, gradient boosting, MLP ensemble. The incumbent
  starts as the logistic model; gradient boosting, then the MLP ensemble, replaces the incumbent only if, for
  D = L(incumbent) − L(challenger), the **lower bound** of the 95% department-cluster bootstrap interval of D is
  above 0 **and** the point estimate D is at least 0.01 × L(incumbent). Bootstrap: 2,000 resamples of the 18
  departments with replacement, over the fixed held-out predictions (no refit), stream 3; within a resample,
  L = Σ numerator / Σ py over the drawn departments' cells (a department drawn twice counts twice); 2.5 and 97.5
  percentiles.
- The predictions scored are each model's final held-out predictions: recalibrated ones for a recalibrated model
  (§4), raw ones otherwise.
- Only qualified models (§4) take part; a disqualified model is skipped in the order.

## 4. Calibration (plan §6b, unchanged limits)

- On the pooled held-out cells: **slope** b from the binomial fit logit E[ev/py] = a + b · logit p; **intercept** a′
  from logit E[ev/py] = a′ + offset(logit p). Limits: 0.9 ≤ b ≤ 1.1 and |a′| ≤ 0.1. Brier score per person-year and a
  reliability curve over person-year-weighted deciles of p are reported for every model.
- **Recalibration** only for a model outside the limits: in each outer fold, 3 of the 17 training departments are
  drawn as an inner validation set (stream 1, child = fold index of 19, `rng.choice(sorted departments, 3,
  replace=False)`); the model is refitted on the other 14, predicts the 3, and a + b · logit p is fitted there; that
  map is applied to the fold's held-out predictions from the model fitted on all 17. Still outside the limits after
  recalibration: disqualified.
- A recalibrated model is recalibrated everywhere it is used: its L and bootstrap use the recalibrated predictions,
  and the final fit, the 200 refits, the extended model and the locked departments apply a map fitted the same way
  on 3 of the 18 development departments (stream 1, child 18).
- **Brier score per person-year:** Σ [ev (1 − p)² + (py − ev) p²] / Σ py.

## 5. Final fit and outputs

- **Final model:** the winner, refitted on all 18 development departments, predicting every development cell.
- **Published probabilities:** for a group, the person-year-weighted mean predicted probability over its cells in
  **2008–2017** (2018 is a partial year). The observed rate (events / person-years) is shown beside it.
- **Intervals (dated deviation, Hugo 2026-12-13, "200 refits"):** 95% percentile intervals from **200**
  department-cluster bootstrap refits of the winner (resample the 18 departments with replacement, refit, predict
  every development cell), stream 4. A department drawn twice enters as two distinct `dep` levels (and its
  municipalities as distinct `muni_2002` levels) in the logistic refit. If the winner is the MLP ensemble, each refit
  uses one MLP with a seed from stream 5 (child = resample index): this was part of the option Hugo approved ("MLP
  ensemble refitted with one seed per resample"), and the intervals are labelled as from single-MLP refits. Reason: design step 5 fixes 2,000 resamples; 2,000 refits take about 22 h for
  the logistic model and far longer for the ensemble. The 2,000 resamples stay for the comparison (§3).
- **Fixed crossings** (age groups: 10–14, 15–19, 20–29, 30–44, 45–59):
  1. sex × 5-year age band;
  2. sex × age group × area;
  3. sex × age group × identity-language;
  4. sex × age group × area × identity-language;
  5. sex × age group × household size band;
  6. sex × age group × children band;
  7. sex × year (2008–2017);
  8. sex × department (development departments);
  9. extended model only: sex × age group × adult schooling.
- **Publication rule (plan §6b):** a cell is shown only with ≥ 1,000 person-years and ≥ 10 events, counted on the
  observed run (a) development cells, 2008–2017; then complementary suppression within each table. Layout: rows are
  sex × age (band or group); columns are the remaining key(s) of the crossing (their combinations, for crossing 4);
  any row or column left with exactly one hidden cell hides its smallest shown cell, repeated until none is left. Never a probability for a named person or household.
- **Logistic coefficients**, from the core logistic model on all 18 departments, as odds ratios with 95% intervals
  from mgcv's Bayesian covariance, titled "associations adjusted for the other listed traits".
- **Extended model:** the logistic model (and the winner, if different) with adult schooling added; crossing 9 and
  the change in crossings 1–2 are reported beside the core model, labelled "possibly shaped by who left".
- **Bounding run (b):** the winner refitted on each of the 20 imputations; crossings 1–8 averaged over imputations,
  reported beside run (a) with the range across imputations.
- **Sensitivity:** the winner without households where `PEI2` > `PEI2_E`; crossings 1 and 2 reported beside.
- **Locked departments,** opened once after everything above is committed: the final winner (inputs for their
  municipalities from the same development PCA fit) scored there (L, calibration slope and intercept), and crossing 1
  observed vs predicted. Reported as a sanity check, never used to change a model.

## 6. Hand check (fixed before any output is read)

Three observed cells of crossing 2 (men 15–19 rural; women 20–29 urban; men 30–44 rural), development
departments, 2008–2017, recomputed from the raw CSVs by a separate DuckDB query (not via `src/person_years.py`);
person-years and events must match exactly.

## 7. Wording (plan §6b)

"People with these traits in 2008–2018 left at about X% a year", "left in that year and still abroad in 2018" in
every title; household and municipality traits are stated as proxies measured in 2018 or 2002. Never a prediction
for a person.

## 8. Seeds (`SeedSequence(20261209)`)

Stream k is `SeedSequence(20261209).spawn(6)[k]`; child i of n is `stream.spawn(n)[i]`; its integer seed is
`child.generate_state(1)[0]` (as `src/person_years.seed4`; `spawn(n)[i]` is the same child for any n > i). Random
draws use `numpy.random.default_rng(integer seed)`; `MLPClassifier` gets the integer seed as `random_state`.

| Stream | Use | Children |
|---|---|---|
| 0 | year-9999 imputations (D-29) | 20, child i = imputation i |
| 1 | inner recalibration split | 19: child f = fold f (0–17), child 18 = final fit |
| 2 | the 5 MLP seeds | 5, the same in every fold and fit |
| 3 | comparison bootstrap | 1 child; 2,000 × `rng.integers(0, 18, 18)` in order |
| 4 | refit bootstrap resamples | 200, child b = resample b; `rng.integers(0, 18, 18)` |
| 5 | single-MLP seeds inside refits | 200, child b = resample b |

The bootstrap draws index the 18 development departments sorted by code.

## 9. What the cold review changed (2026-12-13, before commit)

A fresh-context review found 1 blocker and 5 major issues, all fixed above: recalibrated predictions were not tied
to the scores and outputs (§4); the 1% test was ambiguous (§3); municipality was missing from the cell key (§1); the
seeds were not fully derived (§8); the risk set was not copied in (§1); duplicated departments in refits were
undefined (§5). Five minor ones were fixed too: table layout, the Brier formula, the MLP spread, the weights note,
and the PCA span.

## 10. Amendment 1 (2026-12-14): the final recalibration map (after results; Hugo's decision)

**What changes.** §4's last rule fitted the final map on 3 development departments (stream 1, child 18). From
now on the final map, used by the final fit, the 200 refits, the extended model, run (b), the sensitivity run and
the locked departments, is fitted **once** on the pooled held-out predictions of the 18 bake-off folds: for each
fold, the winner's raw predictions for the held-out department from the model fitted on the other 17; a binomial
fit of logit E[ev/py] = a + b · logit p over all 18 departments' cells. The same (a, b) is applied everywhere,
including to the extended model (a disclosed approximation: its own held-out predictions do not exist).

**Why, and what was seen first.** This amendment was made **after** the pre-registered outputs were computed, and
it is disclosed as such. The 3 departments drawn (1, 14 and 22) gave a = 0.336, b = 0.948. Applied to the final
fit, it predicted 199,966 events in 2008–2017 against 126,202 observed (+58%). Department 14 alone had 2.42 times
its held-out prediction, and the 18 departments range from 0.26 to 6.65 times, so a 3-department map inherits one
draw's noise. The pooled map uses every held-out department; computed before this amendment as a check, it gives
a = −0.847, b = 0.836 and 117,883 expected events (−7%). The pre-registered outputs are kept (in `sealed/`) and
are shown beside the amended ones, labelled.

**What does not change:** the winner (decided on the per-fold maps of §4), the bake-off scores, the refit draws,
the seeds, the publication rules and the wording rules.

## 11. Amendment 2 (2026-12-19): published wording (after results; Hugo's decision at stop S4)

**What happened.** At stop S4 (2026-12-18) Hugo chose publication rule B for the project: tables by identity and
language are published, and the lines "never a probability for a named person or household" and "not for screening
people" are dropped from published copy. His reason: the project is read as a record of the work, not used on
anyone. §5 (publication rule) and §7 (wording) carry those lines.
**Change.** The sentence "Never a probability for a named person or household." in §5 and "Never a prediction for a
person." in §7 no longer bind published copy. Everything else stays: the thresholds (1,000 person-years, 10
events), complementary suppression, the "still abroad in 2018" titles, the proxy statements, and the ecological
sentence that a group's rate is a municipal pattern, not a fact about any person or household.
**Disclosed.** The results were seen before this change. It changes words only: no threshold, cell, model, score or
published number moves, so it cannot be fitted to a result.
**Re-scored.** All candidates: nothing to re-score; no estimate depends on these sentences.
