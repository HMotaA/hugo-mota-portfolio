# Results, Part 4: how often people with given traits left, 2008–2017 (2026-12-14)

**Source tables:** `reports/probabilidades/` (amended, the main result), `reports/probabilidades_prereg/`
(pre-registered map, kept for comparison), `reports/robustez/`. **Code:** `src/person_years.py` and
`src/part4_*.py` / `src/part4_*.R` (briefs B-028 to B-047, logged in `briefs/LOG.md`). **Rules:** `docs/prereg-part4.md`, committed 2026-12-13 before any model was scored, with Amendment 1
(2026-12-14, after results). **Scope:** the 18 development departments; the 4 test departments are opened once, in
section 6.

**How to read every number here.** A rate is "people with these traits in 2008–2017 left at about X% a year": the
share of person-years that ended in a departure that year, counting only people who were still abroad in 2018 and
listed by their household. Household traits (area, size, children, identity and language) are 2018 values applied
back to 2008–2017; municipal traits are 2002 values. These are associations, not causes, and never a prediction
for a named person or household.

## 1. Which model (the bake-off, prereg §3–§4)

Three models were fitted on the same 2,278,657 cells (86,968,189 person-years, 144,639 departures, 2008–2018) and
scored on each of the 18 development departments held out in turn
(`sealed/part4/bakeoff_out/comparacion.csv`; counts recomputed in R, equal).

| Model | Held-out log loss per person-year | Calibration slope (intercept) | After recalibration | Qualified |
|---|---|---|---|---|
| Logistic regression | 0.011137 | 0.836 (0.075) | 0.011253; slope 0.942 (−0.085) | **yes** |
| Gradient boosting | 0.011670 | 0.629 (−0.045) | 0.011510; slope 0.832 (−0.295) | no |
| MLP ensemble (5 seeds) | 0.010975 | 0.836 (−0.052) | 0.011174; slope 0.827 (−0.400) | no |

**Winner: logistic regression**, the only model inside the calibration limits (slope 0.9–1.1, intercept within
±0.1) after recalibration. The paired comparison never ran, because no other model qualified.

Two things the table shows and the rule does not reward:
- **The MLP ensemble had the lowest log loss** before recalibration, 1.5% below the logistic model. It was excluded
  only on calibration: its probabilities were too spread out, and recalibration on 3 inner departments made its
  intercept worse (−0.400). The spread across its 5 seeds (0.011030 to 0.011111) is training variation, not a
  confidence interval.
- **Recalibration made the logistic model's log loss slightly worse** (0.011137 to 0.011253, +1.0%) while it fixed
  the slope. The rule asks for calibrated probabilities first, because the published numbers are probabilities.

All three models were too confident: a slope below 1 means the predicted differences between groups were larger than
the observed ones in a department the model had not seen.

## 2. The recalibration map: pre-registered and amended (Amendment 1)

The pre-registration fitted the final map on 3 development departments drawn at random (1, 14 and 22). Applied to the
final model, it predicted **199,966** departures in 2008–2017 against **126,202** observed (+58%). Held out, the
departments differ a lot: observed departures were 0.26 times (department 16) to 6.65 times (department 7) the
model's prediction, and department 14, one of the three drawn, was 2.42 times
(`docs/checks/part4/heldout_departments.txt`). A map from 3 departments carries that one draw's noise.

**Amendment 1 (Hugo, 2026-12-14, after these results, disclosed):** the final map is fitted once on the pooled
held-out predictions of all 18 departments: a = −0.847, b = 0.836. With it the model predicts **117,883** departures
against 126,202 observed (−6.6%). Both versions are published; the amended one is the main result.

| | Pre-registered map (3 departments) | Amended map (18 departments) |
|---|---|---|
| Map (a, b) | 0.336, 0.948 | −0.847, 0.836 |
| Predicted departures, 2008–2017 | 199,966 (+58%) | 117,883 (−6.6%) |
| Cells whose observed rate is inside the 95% interval | from 0% to 44%, by table | from 67% to 90%, by table |

The last row is descriptive, computed after: these are the development cells the model was fitted on, so it is a
check of fit, not of prediction.

## 3. How often people with given traits left (amended map)

Rates are per year, 2008–2017, in the 18 development departments. "Model" is the person-year-weighted mean predicted
probability; the interval is the 2.5th to 97.5th percentile of 200 department-cluster refits.

**By sex and age** (`reports/probabilidades/cruce_1.csv`, selected rows):

| Group | Person-years | Observed | Model (95% interval) |
|---|---|---|---|
| Men 15–19 | 6,277,407 | 0.45% | 0.37% (0.31–0.60) |
| Men 20–24 | 5,146,123 | 0.45% | 0.38% (0.33–0.65) |
| Men 30–34 | 3,670,648 | 0.31% | 0.28% (0.25–0.53) |
| Men 45–49 | 2,112,625 | 0.13% | 0.13% (0.11–0.26) |
| Women 15–19 | 6,613,849 | 0.09% | 0.10% (0.08–0.21) |
| Women 20–24 | 5,620,878 | 0.12% | 0.11% (0.09–0.24) |
| Women 30–34 | 4,192,113 | 0.08% | 0.09% (0.07–0.20) |

Men aged 15–29 left at about 0.4% a year, roughly four times the rate of women of the same age. By 45–49, men left at
about 0.13% a year.

**By year** (`cruce_7.csv`): men's rate fell from 0.27% in 2008 to 0.12% in 2009, then rose to 0.41% in 2016 (model
0.24%, 0.12%, 0.35%). Recall is shorter for recent years: a departure in 2016 is more likely to be remembered and
listed in 2018 than one in 2008, and people who left in 2008 and came back are not counted.

**By rural or urban home** (`cruce_2.csv`): rural men 15–19 left at 0.70% a year against 0.25% for urban men of the
same age; the model gives 0.48% and 0.28%. The model narrows the gap because it excludes the department and
municipality intercepts (prereg §2), so part of the rural gap is where rural households are.

**Intervals are skewed upward.** Of the 286 intervals, 63% have the point estimate in their lowest 25%, and 96% below their midpoint. Over all cells, the
200 refits predict a median of 122,267 departures (2.5th–97.5th percentile 104,807 to 223,258). Resamples that draw
high-emigration departments several times predict much more; the percentile interval keeps that skew. The observed
rate is below the interval's lower end in 74 of 286 published cells, and above its upper end in 8.

## 4. Associations adjusted for the other listed traits (odds ratios)

From the logistic model on all 18 development departments, before the recalibration map
(`reports/probabilidades/coeficientes.csv`; 95% intervals from mgcv's Bayesian covariance). The map multiplies every
log odds ratio by b = 0.836, so each odds ratio after the map is its value here raised to 0.836 (for example, 0.23
becomes 0.29). Each one compares groups that share the other listed traits; none is an effect.

| Trait | Compared with | Odds ratio (95% interval) |
|---|---|---|
| Woman | man | 0.23 (0.23–0.23) |
| Age 20–24 | 10–14 | 10.0 (9.7–10.3) |
| Age 45–49 | 10–14 | 2.6 (2.5–2.8) |
| Rural home | urban | 1.25 (1.23–1.27) |
| Maya, Spanish-speaking household | Maya, Mayan-speaking | 0.72 (0.70–0.74) |
| Ladino household | Maya, Mayan-speaking | 0.99 (0.97–1.01) |
| Household of 5–6 people | 1–2 people | 7.3 (7.1–7.6) |
| 3 or more children under 10 | none | 0.42 (0.42–0.43) |
| Earlier emigration 1992–2002, per SD (department level) | | 1.76 (1.51–2.04) |
| Urban share of the municipality, per SD | | 0.78 (0.63–0.97) |

**Household size is the largest association, and the least trustworthy.** Household size is rebuilt for each year by
adding listed emigrants back to their household (Part 3 rebuild). Every person who left is therefore counted in a
household that still includes them, while people who stayed are counted in households from which others may have
left, moved within Guatemala or died. This pushes emigrants into larger size bands, so the odds ratio of 7.3 is shaped
by how size is measured. Part 3 found the same problem for household types: without the add-back, the gap mostly
disappeared. No run without the add-back exists for Part 4; until one does, size is reported but not read.

**Municipal inputs** (12 per-SD coefficients, descriptive, computed after; Holm adjustment across the 12): earlier
emigration (adjusted p < 0.0001), the education index (p = 0.002) and the farm-work index (p = 0.0006) survive; the
urban share (p = 0.17), services (p = 0.09) and housing (p = 0.07) do not. The urban share keeps the direction found in
Part 2 (more urban, fewer departures). Earlier emigration varies only between the 18 departments, so it is a between-department
association resting on 18 values, as in Part 2.

## 5. Robustness (prereg §5; all with the amended map; `reports/robustez/`)

| Run | What changes | Model rates against the main run |
|---|---|---|
| (b) bounding run | emigrants with an unknown year (9999) given a year drawn from their municipality's declared years, 20 imputations | 1% to 12% higher in crossings 1, 2, 5, 6 and 7; 0.83 to 1.13 times by identity and language; 0.80 to 1.29 times by department; the 20 imputations differ by under 1% |
| Without unlisted households | households that declared more emigrants than they listed are left out | from 2.4% lower to 0.5% higher (crossings 1 and 2) |
| Extended model | adult schooling added | from 3.9% lower to 3.0% higher (crossings 1 and 2) |

**Finding held.** None of the three runs changes the pattern by sex, age, area or year. Run (b) raises the rates
because it adds departures the main run leaves out (it is an upper bound, not a correction).

**Adult schooling (extended model, crossing 9), "possibly shaped by who left":** schooling is the highest level
among household members aged 25 and over in 2018, after the emigrants had gone. Men 20–29 in households whose adults
had no schooling left at 1.24% a year, against 0.21% where an adult had secondary school or more (model 0.63% and
0.25%). The "no adult aged 25+ or not declared" group is not a schooling level and is not read: for men 30–44 it
shows 16.4% a year on 4,351 person-years, because a household whose only adult left has, by construction, no adult
left to report.

## 6. The locked departments (opened once, 2026-12-14, after all other Part 4 outputs were committed)

The final model (amended map, fitted on the 18 development departments) was scored on the 4 test departments drawn
on 2026-12-08 (2, 10, 12 and 15): 536,566 cells, 13,476,163 person-years, 29,286 departures in 2008–2018
(`reports/part4_bloqueados/bloqueados.json`).

| Measure | Locked departments | Limit |
|---|---|---|
| Calibration slope | 1.04 | 0.9–1.1 |
| Calibration intercept | 0.069 | within ±0.1 |
| Log loss per person-year | 0.013970 | (development held-out: 0.011253; the locked departments have a higher base rate) |
| Departures 2008–2017, predicted against observed | 23,879 against 25,835 (−7.6%) | |

The model held up outside the departments it was built on: calibrated, and under-predicting by
−7.6% against −6.6% in development. By age (`bloqueados_cruce_1.csv`), it under-predicts men and women aged 15–24 (men 15–19:
0.48% against 0.60% observed) and over-predicts people over 45 (men 50–54: 0.11% against 0.06%). This is a sanity
check only; nothing was changed after it.

## 7. Fit warnings and other disclosures (ds-audit)

- **mgcv on this Mac has no OpenMP, so each bam fit runs on one thread; the fit itself is unchanged, and parallel fits run as separate R processes.** Every R fit printed this note (bake-off, final fit and refits, robustness and locked runs).
- **2 of the 200 refits (84 and 151) logged NaNs in sqrt(family$dev.resids) during fitting; every prediction of both is finite and between 0 and 1, and their mean predictions rank 26th and 134th of the 200 refits.**
- **Amendment 1 was made after the pre-registered outputs were seen.** Both versions are published side by side
  (section 2).
- **The refits are department resamples:** 6 of the 200 have a mean prediction above twice the median, which is what
  drawing a high-emigration department several times does. They are kept; they make the intervals skew upward.
- **Temporary files:** the amended run first left 240 GB of fit files on disk; they were moved to the Trash and the
  code now removes each fit's files once its result is saved (briefs B-046, B-047). No result changed.

## 8. What this does not show

- **Who left and came back, and who left with the whole household,** are not in the census: rates count only people
  still abroad in 2018 and listed by a household still in Guatemala. They are lower bounds.
- **Recall:** departures early in the window are more likely to be forgotten or to have returned, so the rise over
  time is partly recall.
- **Traits are 2018 values** applied back to 2008–2017. Household size, children and schooling are measured after the
  emigrants left; size is rebuilt with them added back (section 4).
- **No person-level reading.** A rate for a group is not a probability for any person in it, and the model is not a
  screening tool.
- **Department differences are large and mostly not explained by the listed traits** (held out, 0.26 to 6.65 times
  the prediction). The published rates exclude the department and municipality intercepts, so a group's rate is the
  average over places, not the rate in any one department.
