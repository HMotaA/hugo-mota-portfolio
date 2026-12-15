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
- **Two types:** stable under resampling (0.84) and both large (108 and 158 municipalities). They fail only the BIC
  test, because adding a third type still improves the fit a lot.
- **Three or more types:** they never reproduce under resampling (0.66–0.76).
- **Together:** a finer split fits better, but 266 municipalities are not enough to pin one down that holds.
  "Fits better" is not proof of more types. The mixture treats the inputs as uncorrelated within a type, while some
  are strongly correlated (Maya identity and Mayan language r = 0.93; services and urban share 0.79). Extra types can
  then just model those correlations. A full-covariance check was not run.
- **Seeds (descriptive, computed after; `docs/rule-seeds.md`):** with 3 more seed streams, the k = 2 stability is
  0.88 to 0.90 (0.84 originally) and k = 3 is 0.62 to 0.63 (0.71 originally). The verdicts do not change
  (`reports/semillas/ari.csv`).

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

## Emigration afterwards (2008–2018, lower bound, household-weighted)

| Type | Sample | Municipalities | 2018 share (95% interval) | Earlier emigration 1992–2002 (department rate, mean) |
|---|---|---|---|---|
| 1 | development | 158 | 2.87% (2.37 to 3.55) | 6.21% |
| 1 | test | 53 | 3.78% (3.12 to 4.49) | 6.44% |
| 2 | development | 108 | **6.03% (4.79 to 7.55)** | 6.26% |
| 2 | test | 12 | **8.28% (5.13 to 11.75)** | 6.50% |

**Reading (descriptive, computed after the types).**
- In development, 6.0% of households in type 2 municipalities had an emigrant who left in 2008–2018, against 2.9%
  in type 1 (a ratio of 2.1), and the intervals do not overlap. Those intervals resample municipalities, not
  departments, and 88 of the 108 type-2 municipalities sit in 5 departments (13, 14, 7, 16 and 9). Part of the gap
  may be department-level, so the intervals are narrower than a department-aware interval would be. The 65 test municipalities, assigned
  afterwards, show the same gap (8.3% against 3.8%).
- Earlier emigration, a department-level figure, is about the same in both types (6.2% and 6.3%). The 2018 gap is
  therefore not simply "places that already sent people", though a department-level rate is a coarse measure.
- This is an ecological comparison of places. It says which kinds of municipalities lost more households to
  emigration, not that being Maya or poor makes people leave. The type 2 profile also mixes several conditions
  (identity, housing, schooling, household size and border distance) that this step cannot separate; Part 2's
  per-theme models are the place for that.
- The status stays **unstable by the rule**. The two-type split is the only one that reproduces, but the rule asks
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
  24 are flagged (10 more, 14 less). The other 298 are within their interval and stay uncoloured.
- **Less than predicted is mostly one department:** 11 of Alta Verapaz's 16 municipalities are flagged "less",
  for example Cahabón, −5.55 (−19.92 to −1.28) points, and Lanquín, −4.66 (−16.84 to −1.14) points. The
  prediction sets every department's own effect to 0, so a whole department that emigrated less than the national
  pattern shows up as many flagged municipalities. This is a department-wide difference, not 11 separate findings.
- **More than predicted clusters in the western highlands:** Sololá (5), Quiché (5) and Quetzaltenango (2) hold 12
  of the 15. The largest gaps are both in Quetzaltenango: San Miguel Sigüilá, +30.35 (+20.51 to +32.08) points,
  and Cajolá, +27.61 (+8.89 to +31.42) points, where 32% of households reported an emigrant against about 2–5%
  predicted.
- **Test departments:** 2 of 65 municipalities are flagged, both "less" (El Jícaro in El Progreso and Zunilito in
  Suchitepéquez); at 95%, only El Jícaro.

**Limits, beside the numbers.**
- Model (c) is miscalibrated on the development folds (pooled slope 0.70, outside 0.8–1.2), and its 90% intervals
  covered 88.3% of development and 96.9% of test municipalities. The flags inherit that: a slope below 1 means the
  model's predictions spread less than the outcomes, so large observed shares tend to sit above their prediction.
- The intervals are wide and lopsided (they are built on the logit scale), so a flag says the gap's sign is clear,
  not that its size is known.
- The interval leaves out the binomial noise of the observed share; every municipality has at least 545 households,
  so this matters only at the margin.
- This describes places, not people: a flagged municipality had a larger or smaller share of households with an
  emigrant than its 2002 conditions predicted. It does not say why, or who left.

**Checks.** `src/gap_map.py` (B-048) matched the hidden reference byte for byte on the real files. The flag counts at
90% and 95% and every gap were recomputed independently in R from the two prediction files; they agree (gaps to
1e-14).
