# Part 3, step 3.1: municipality types from 2002 conditions

**Design:** `docs/design-part3.md` §2, approved by Hugo on 2026-12-09 before any fit.
**Source tables:** `reports/tipos_municipios/`. **Code:** `src/gmm_types.py` (B-014) and `src/types_muni.py` (B-015).

**What was clustered:** 266 development municipalities, using 11 standardised 2002 inputs:
- the 6 theme indices;
- urban share, Maya share and Mayan-language share;
- distance to the capital and distance to the Mexican border.

**What was not:** no emigration figure was an input. The 2018 shares below were computed after the types existed.

## Answer

**By the pre-registered rule, no number of types is stable.** The rule falls back to 2 types, reported as
**unstable**. The two types are still informative, as long as this status is kept in view.

**Corrected on 2026-12-26: the two types on this page are not the best two-type answer** (`docs/checks/fit-audit/`; found by an audit and confirmed by a second program). The published fit used too few random starts. A better split
exists, 11 log-likelihood units higher, with 95 and 171 municipalities. It agrees little with the published one (adjusted Rand index 0.27).
- **The conclusion stands:** no number of types is stable, also when any one department is left out. The better split returns in resamples less often (median 0.28, under the bar of 0.8), but that figure is not firm: without one department, the best split passes this test in 11 of 18 refits (10 with other random seeds), and in 7 of the 18 the best split is the published one again (computed after, `docs/checks/part3-lean/`).
- **What it looks like:** 95 municipalities where few people are Maya or speak a Mayan language, farther from the Mexican border, against all the others.
- **Emigration afterwards:** 2.36% and 5.37% of households. With whole departments resampled, the ratio is 2.28 (95% CI 0.98 to 3.74), so the data still cannot rule out no gap. The types change when some departments are left out, so the size of the gap should not be read.
- **The published split is a second-best answer, not nonsense.** If no type may be very tight (every variance over 0.01), the best answer is almost the published one (index 0.90).

The tables below are as published.

| k | BIC gain to k+1 | Passes BIC test (gain < 118.5) | Median ARI of 200 refits | Passes ARI ≥ 0.8 | Smallest type | Passes size ≥ 15 |
|---|---|---|---|---|---|---|
| 2 | 594.0 | no | **0.84** | **yes** | 108 | yes |
| 3 | 713.4 | no | 0.71 | no | 56 | yes |
| 4 | 235.7 | no | 0.76 | no | 50 | yes |
| 5 | 189.2 | no | 0.69 | no | 47 | yes |
| 6 | 138.5 | no | 0.71 | no | 19 | yes |
| 7 | 29.5 | yes | 0.71 | no | 19 | yes |
| 8 | 38.5 | yes | 0.66 | no | 19 | yes |

The threshold is 10% of the gain from 1 to 2 types (1,184.7), which is 118.5.

**What fails, in plain words:**
- **Two types, as published:** they pass the resampling test (median 0.84) and are both large (108 and 158 municipalities), but fail the
  BIC test, because adding a third type still improves the fit a lot. **The pass is partly luck** (computed after, 2026-12-26):
  in 1,500 fresh refits, 52% bring the two types back well (0.8 or more) and a quarter score 0.25 or less, so the median of
  200 refits falls between 0.56 and 0.90 and passes about 3 times in 4. A blind replication got 0.63, a fail
  (`docs/checks/types-stability/`, `docs/checks/replication/`).
- **Three or more types:** none passes the resampling test (0.66–0.76).
- **Together:** three types fit better than two, but 266 municipalities are not enough to pin down a finer split that holds.
  From 4 types on, the fits hold a type with almost no spread, so their BIC is no evidence for more types (`docs/checks/fit-audit/`).
  "Fits better" is not proof of more types. The mixture treats the inputs as uncorrelated within a type, while some
  are strongly correlated (Maya identity and Mayan language r = 0.93; services and urban share 0.79). Extra types can
  then just model those correlations. A full-covariance check, run later, is the last section.
- **Seeds (descriptive, computed after; `docs/rule-seeds.md`):** with 3 more seed streams, the k = 2 stability is
  0.88 to 0.90 (0.84 originally) and k = 3 is 0.62 to 0.63 (0.71 originally). The verdicts do not change (`reports/semillas/ari.csv`). A blind replication's three streams gave 0.66, 0.86 and 0.90 for k = 2, so the seeds alone can turn
  this test into a fail (`docs/checks/replication-2/`).

## The two types

Profiles are mean standardised inputs over development municipalities (0 = development average; ±1 = one standard
deviation). Types are numbered by urban share, which uses no outcome.

| Input | Type 1 | Type 2 |
|---|---|---|
| Services (higher = better) | +0.29 | −0.43 |
| Housing (higher = poorer: dirt floors) | −0.40 | +0.59 |
| Education | +0.44 | −0.64 |
| Farm work | −0.17 | +0.25 |
| Labour market (activity) | +0.25 | −0.36 |
| Age and households (higher = larger households) | −0.50 | +0.73 |
| Urban share | +0.16 | −0.24 |
| Maya share | −0.72 | +1.05 |
| Mayan-language share | −0.79 | +1.15 |
| Distance to the capital | −0.12 | +0.18 |
| Distance to the Mexican border | +0.45 | −0.65 |

**In words:**
- **Type 1, 158 development municipalities:** mostly Ladino, better services, more schooling, smaller households,
  farther from the Mexican border.
- **Type 2, 108 development municipalities:** Maya and Mayan-speaking majority, poorer housing, less schooling,
  larger households, more farm work, closer to the Mexican border.

## Emigration afterwards (2008–2018, listed with a year, household-weighted)

| Type | Sample | Municipalities | 2018 share (95% interval) | Earlier emigration 1992–2002 (department rate, mean) |
|---|---|---|---|---|
| 1 | development | 158 | 2.87% (2.37 to 3.55) | 6.21% |
| 1 | test | 53 | 3.78% (3.1 to 4.5) | 6.44% |
| 2 | development | 108 | **6.03% (4.79 to 7.55)** | 6.26% |
| 2 | test | 12 | **8.28% (5.1 to 11.7)** | 6.50% |

**Reading (descriptive, computed after the types).**
- In development, 6.0% of households in type 2 municipalities had an emigrant who left in 2008–2018, against 2.9%
  in type 1 (a ratio of 2.1), and the intervals do not overlap. Those intervals resample municipalities, not
  departments, and 88 of the 108 type-2 municipalities sit in 5 departments (13, 14, 7, 16 and 9). Part of the gap
  may be department-level, so the intervals are narrower than a department-aware interval would be. **When whole
  departments are resampled, the ratio is 2.11 (95% CI 0.91 to 3.61), so the data cannot rule out no gap**; type 2
  is higher in 5 of the 9 departments that have both types (added 2026-12-24, computed after;
  `reports/tipos_municipios/razon.json`, `scripts/type_ratio.py`). The types change when some departments are left
  out, so the size of the gap should not be read (`docs/checks/part3-lean/`). The 65 test municipalities, assigned
  afterwards, point the same way (8.3% against 3.8%), but only 12 of the 65, which sit in 4 departments, are type 2, so this confirms nothing.
- Earlier emigration, a department-level figure, averages 6.2% and 6.3% in the two types. With departments as the
  unit, the difference could be anywhere from −3.5 to 3.5 points with these types, and from −5.6 to 5.7 if the types
  are fitted again each time, so these data cannot say whether the 2018 gap is simply "places that already sent
  people" (corrected 2026-12-28; `docs/checks/part3-lean/`). A department-level rate
  is also a coarse measure.
- This is an ecological comparison of places. It describes which group of municipalities had the higher share of
  households with an emigrant in these data, not that being Maya or poor makes people leave. The type 2 profile also mixes several conditions
  (identity, housing, schooling, household size and border distance) that this step cannot separate; Part 2's
  per-theme models are the place for that.
- The status stays **unstable by the rule**. The published two-type split passes the resampling test, partly by luck, and the better one found later does not (top of this page); the rule asks
  for more than that, and the result is reported as the rule says.

## Checks

- **Exact reproduction:** the official run's 5 output files are byte-identical to an independent reference run.
- **Independent recompute:** the shares and municipality counts per type were recomputed in R from the assignment and
  the dataset, and agree to 8 decimals. BIC was recomputed from the log-likelihood and parameter count
  (2kd + k − 1). It equals scikit-learn's value at k = 2 and k = 3.
- **Tests:** 13 tests; 38 planted bugs, 37 caught. The one missed is equivalent code, not a bug.
- **Not done yet:** the map of the two types (site work). The gap map's numbers are in the next section.

## Gap map: more or less emigration than 2002 conditions predicted (plan step 10)

Descriptive, computed after the comparison, under `docs/rule-gap-map.md` (committed before the map). Each
municipality's share of households with an emigrant (2008–2018, lower bound) is compared with model (c)'s prediction
from 2002 conditions, made without its own department's 2018 outcomes (development: the fold that left the
department out; test: the step-9 fit). A municipality is flagged only when the 90% interval of the gap excludes 0.
Gaps are in percentage points, observed minus predicted (`reports/gap_map.csv`, `reports/gap_map_resumen.json`).

**What the map shows.**
- **33 of 331 municipalities are flagged at 90%:** 15 with more emigration than predicted and 18 with less. At 95%,
  23 of the 266 development municipalities are flagged (10 more, 13 less). The 298 not flagged at 90% stay uncoloured.
- **Less than predicted is mostly one department:** 11 of Alta Verapaz's 16 municipalities are flagged "less",
  for example Cahabón, −5.55 (−19.92 to −1.28) points, and Lanquín (flagged; its gap is not shown, see the note
  below). The
  prediction sets every department's own effect to 0, so a whole department with less emigration than the pattern of the
  other development departments shows up as many flagged municipalities. This is a department-wide difference, not 11 separate findings.
- **More than predicted clusters in the western highlands:** Sololá (5), Quiché (5) and Quetzaltenango (2) hold 12
  of the 15. The largest gaps are both in Quetzaltenango: San Miguel Sigüilá, +30.35 (+20.51 to +32.08) points,
  and Cajolá, +27.61 (+8.89 to +31.42) points, where 32% of households listed an emigrant who left in 2008–2018, against about
  2–5% predicted.
- **Test departments:** 2 of 65 municipalities are flagged, both "less" (El Jícaro in El Progreso and Zunilito in
  Suchitepéquez). The 95% counts above cover the development departments only, and the 95% flag is empty for every
  municipality whose count is hidden (D-43).

**Note added 2026-12-19 (D-35).** 17 municipalities (15 development, 2 test) have fewer than 1,000 households or
fewer than 10 households with an emigrant. Their emigrant count, observed share and gap are now hidden in
`reports/gap_map.csv` and in the prediction files, as the suppression rule requires; their flags and predictions stay.
The counts above and in `reports/gap_map_resumen.json` include them and are unchanged. Lanquín's gap, quoted here
before, was removed for the same reason.

**Limits, beside the numbers.**
- Model (c), as published (a point below gives the other reading of its graph), is miscalibrated on the development folds (pooled slope 0.70, outside 0.8–1.2), and its 90% intervals
  covered 88.3% of development and 100% of the 63 test
  municipalities whose count is shown (D-40). The flags inherit that: a slope below 1 means
  that differences between predictions are larger than the matching differences in outcomes. Separately, the predictions
  vary less than the outcomes, so large observed shares tend to sit above their prediction (corrected 2026-12-24).
- **Some flags depend on how the graph rule of model (c) is read** (exploratory, computed after, 2026-12-30, [check](checks/fold-graph/README.md)). The map drops the edges that touch a municipality left out of the fold; the rule also allows a new triangulation in each fold.
  With that, 6 of the 266 development municipalities change class at 90%, none from "more" to "less" or back, and the model is calibrated in 4 of 4 runs; it still beats the baseline (b) in none (0.20, −0.13 to 0.52). The runs share most of their data, so this is close to one result. The new graph's advantage over the published one comes from one fold; over the others together it is slightly worse. The study's own record from before any prediction ([D-20](data-decisions.md)) points to the published reading, though the rule does not say it. The published map stays, and the test departments were not predicted again.
- The intervals are wide and lopsided (they are built on the logit scale), so a flag says the gap's sign is clear,
  not that its size is known.
- The interval leaves out the binomial noise of the observed share; every municipality has at least 545 households,
  so this matters only at the margin.
- This describes places, not people: a flagged municipality had a larger or smaller share of households with an
  emigrant than its 2002 conditions predicted. It does not say why, or who left.

**Blind readings** (added 2027-01-01). The site's plan asked for a blind reading of the gap map against a rubric written before. It was done late, on 1 January 2027, after the results, by AI readers, not people. The first reader scored 3 of 4, not passed: it missed that the map says nothing about single people or households. That sentence was then put under the map's key, and a new reader of the changed page scored 4 of 4, passed. An extra reading of a phone screen, which the plan did not ask for, also scored 4 of 4. The same AI agent wrote the rubric and scored all three. After these readings the hatching and the spacing of the page were changed, not the words. Later that day this step was put in another order, "places to look at, not findings" first, and its caution was reworded; the map was not read blind again after that.

**Checks.** `src/gap_map.py` (B-048) matched the hidden reference byte for byte on the real files. The flag counts at
90% and 95% and every gap were recomputed independently in R from the two prediction files; they agree (gaps to
1e-14).

## Remittances: households receiving them regularly, by municipality (T-P305)

Descriptive, a 2018 description of places, under `docs/rule-remittances.md` (committed before the module existed).
The share is households answering "yes" to `PCH15` ("¿Recibe remesas con regularidad por parte de personas que viven
en el extranjero?") out of those answering yes or no, with a Wilson 95% interval (`reports/remesas/`). It is never an
input to any model: remittances follow emigration.

**What it shows.**
- **Nationally, 278,057 of 3,275,931 households (8.5%) receive remittances regularly;** no household left the
  question unanswered. In the development departments it is 235,726 of 2,835,795 (8.3%), the same total as the
  household types' table (`reports/tipos_hogares/bienes.csv`).
- **The middle municipality's share is 8.25%;** one in ten is below 2.64% and one in ten above 20.29% (325
  municipalities shown).
- **The two highest shares are where the gap map found more emigration than predicted:** San Miguel Sigüilá, 39.66%
  (37.19% to 42.18%), and Cajolá, 37.28% (35.54% to 39.05%), both in Quetzaltenango. Next come three municipalities of
  Huehuetenango's Cuchumatanes, which the gap map does not mark (Todos Santos Cuchumatán 36.86% (35.65% to 38.08%)).
- **The lowest are in Alta Verapaz,** where the gap map found less emigration than predicted: Lanquín 0.37%
  (0.22% to 0.59%), Senahú 0.42% (0.33% to 0.53%) and Tamahú 0.58% (0.38% to 0.89%).
- Remittances and emigration describe the same places from two sides; this agreement is expected and is not a test
  of the gap map.

**Hidden.** 6 municipalities, all with fewer than 1,000 households (Santa Catarina Barahona in Sacatepéquez; San José
Chacayá, Santa María Visitación, Concepción, Santa Catarina Palopó and San Marcos La Laguna in Sololá): their base
and not-declared count are shown, the share is not. All 6 are in development departments, so the complementary step
was not needed. The suppression audit (`docs/rule-suppression.md`) finds no hidden value recoverable from the
published totals: each hidden count can lie anywhere from 0 to at least 10.

**Limits.**
- "Regularly" is self-reported: households that receive money now and then may answer "no", so this is
  probably below the share that ever receives remittances.
- Remittances can come from emigrants who left before 2008, so the share is not a measure of 2008–2018 emigration.
- Places, not people: the share says nothing about which households in a municipality receive money.

**Checks.** `src/remittances.py` (B-050) matched the hidden reference value for value on the real household file (the
reference wrote the yes-count as a decimal, a formatting slip; the coder kept whole numbers). The development total
equals the one published in `bienes.csv`, computed by another module.

## Full-covariance check of the two types (robustness check, computed after)

Under `docs/rule-full-cov.md`. The types come from a mixture with a separate variance per input and no correlations
(diagonal covariance). Some inputs move together (the Maya and Mayan-language shares, for example), and a diagonal
model can split such inputs into extra types. The check refits the same 266 development municipalities with full
covariance matrices, using the same seeds (`reports/tipos_municipios/full_cov.csv`, `full_cov_resumen.json`).

**What it shows.**
- **At two types, the published split held, but the best ones do not agree** (corrected 2026-12-26): with better fits of both mixtures the adjusted Rand index is 0.59, under the bar of 0.8. This is fragile. As published: the full-covariance assignment agrees with the diagonal one with an adjusted Rand
  index of 0.81 (bar: 0.8). The full-covariance type matching type 2 again has the higher share of households with an
  emigrant: 5.78% (4.59% to 7.11%) against 2.81% (2.32% to 3.51%), close to the main run's 6.03% and 2.87%. The types
  hold 121 and 145 municipalities, against 108 and 158.
- **The lowest BIC moves, but it can't be read:** with full covariance it is at 4 types; with diagonal covariance it keeps
  falling up to 9. From 4 types on, the published fits of both kinds hold a type with almost no spread, so their BIC says
  nothing about the number of types (`docs/checks/fit-audit/`). The main run did not choose k by the lowest BIC (its rule needs a gain, stability and a
  minimum size), so this does not change it.

**Limits.** The ARI is just over its bar, so "holds" is close. The main run's status ("unstable by the rule") is not
changed by this check.

**Disclosure.** The judge saw the reference's result once before the rule was committed (`docs/rule-full-cov.md`,
`docs/plans/BUILD-LOG.md`); the rule was not changed after it.
