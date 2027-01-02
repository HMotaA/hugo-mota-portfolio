# Results, Part 4: how often people with given traits left in 2008–2017 and were still abroad in 2018 (2026-12-14)

**Source tables:** `reports/probabilidades/` (amended, the main result), `reports/probabilidades_prereg/`
(pre-registered map, kept for comparison), `reports/robustez/`. **Code:** `src/person_years.py` and
`src/part4_*.py` / `src/part4_*.R` (briefs B-028 to B-047, logged in `briefs/LOG.md`). **Rules:** `docs/prereg-part4.md`, committed 2026-12-13 before any model was scored, with Amendment 1
(2026-12-14, after results). **Who is counted:** people aged 10 to 59 in each year. **Scope:** the 18 development departments; the 4 test departments are opened once, in
section 6.

**How to read every number here.** A rate is "people with these traits in 2008–2017 left at about X% a year": the
share of person-years that ended in a departure that year, counting only people who were still abroad in 2018 and
listed by their household. Household traits (area, size, children, identity and language) are 2018 values applied
back to 2008–2017, and municipal traits are 2002 values: both are proxies for the conditions people left from. These
are associations, not causes: patterns for groups and places, not facts about any person or household. The wording rule of prereg §7
names the window 2008–2018; the published rates use 2008–2017 because §5 leaves out 2018, a partial year.

## Answer

- **Who left:** men aged 15–29 left at about 0.4% a year, roughly four times the rate of women of the same age (observed rates; 3.4 times in the model), among the people households listed (section 3).
- **Fewer women than men left, by an uncertain margin.** Among people whom households listed as having left and still being abroad, women's odds were 0.23 times men's (0.17 to 0.31) in the model (2008–2018), 0.29 in the published rates (2008–2017). One US survey points to a narrower gap over 2016–2019: 0.59 for everyone, even families with nobody left to list them, and 0.45 for non-citizens with no spouse there (groups chosen after the figures were read). But in 2018 people living there without a spouse, partner, parent or child give about 0.25, close to the census (exploratory, one survey year; living so may itself select men). Border arrests, returns from Mexico and a remittance survey, each taken whole, do not clearly: 0.28 to 0.31. Returns from the United States point the other way, to a wider gap: 0.10. If the US survey is right, the gap is narrower than ours; if not, it may be near ours, or wider. Which source is right, we cannot tell: the survey counts people living there, arrests and returns count other people or events, and the remittance survey asks households too. We cannot tell whether households that left whole explain the difference.
  In the published rates, which come after the recalibration map, women's odds are 0.29 times men's, other listed traits equal; 0.23 is the model's coefficient before the map.
  (Changed on 2026-12-26: this said that the gap is firm. It is firm inside the census, where 0.23 holds with each department left out, other listed traits equal (section 4), and not against outside sources: `docs/checks/external-validation/`. Changed again on 2026-12-28: the text now says which source points where, and that the lean was a judgement; since 2027-01-01 we lean on no source. `CHANGELOG.md` keeps the old sentences.)
- **The rates themselves are probably too low:** households that left whole and emigrants nobody listed are not in them. How much too low, we cannot tell. Set against US survey data, one source, the census lists about 74 men for every 100 men the survey counts, taking those with a year, wherever they went (`docs/checks/external-validation/`).
- **The municipality's 2002 conditions are not firm.** None of the 12 passes a Holm adjustment when each department is left out in
  turn. With the model's own, narrower intervals, which assume the same association in every department, four do (section 4).
- **Household size is not read.** Its association reverses with the way emigrants are counted (section 4).
- **Corrected on 2026-12-26:** the published fit had lost its department effect. Rates by sex and age move by at most 1.2%; the
  municipal rows changed (`docs/checks/part4-variance/`).
- **Changed after the results were seen:** the map from scores to rates (section 2). Both versions are published.

## 1. Which model (the bake-off, prereg §3–§4)

Three models were fitted on the same 2,278,657 cells (86,968,189 person-years, 144,639 departures, 2008–2018) and
scored on each of the 18 development departments held out in turn
(`sealed/part4/bakeoff_out/comparacion.csv`; counts recomputed in R, equal).

| Model | Held-out log loss per person-year | Calibration slope (intercept) | After recalibration | Qualified |
|---|---|---|---|---|
| Logistic regression | 0.011137 | 0.836 (0.075) | 0.011253; slope 0.942 (−0.085) | **yes** |
| Gradient boosting | 0.011670 | 0.629 (−0.045) | 0.011510; slope 0.832 (−0.295) | no |
| MLP ensemble (5 seeds) | 0.010975 | 0.836 (−0.052) | 0.011174; slope 0.827 (−0.400) | no |

**Repeated with the corrected fit** (2026-12-26, `docs/checks/part4-variance/`): log loss 0.011132, slope 0.840 (0.105); after recalibration 0.011217, slope 0.972 (−0.036). It still qualifies, so the winner is
the same. The logistic row above and the tables of this section are as published, from the faulty fit.

**Winner: logistic regression**, the only model inside the calibration limits (slope 0.9–1.1, intercept within
±0.1) after recalibration. The paired comparison never ran, because no other model qualified.

Two things the table shows and the rule does not reward:
- **The MLP ensemble had the lowest log loss** before recalibration, 1.5% below the logistic model. It was excluded
  only on calibration: its probabilities were too spread out, and recalibration on 3 inner departments made its
  intercept worse (−0.400). The spread across its 5 seeds (0.011030 to 0.011111) is training variation, not a
  confidence interval.
- **Amendment 1 weakens the reason for that exclusion** (added 2026-12-28, after a review). It later judged a map from 3 departments too noisy for the published rates (section 2), and the bake-off
  still rests on such maps. A pooled map fitted on the same predictions gives any of the three models a slope of 1 and an intercept of 0 by construction, so all would qualify and
  the paired comparison would decide. **It was not run,** because it needs sealed predictions. On the scores as recalibrated here, the network is 0.7% ahead (0.4% against the corrected fit), under the
  rule's 1%; on the raw ones, 1.5%. So "logistic regression won" is what the rule says, not evidence that a network predicts worse. The odds
  ratios of section 4 come from the logistic model by design.
- **Recalibration made the logistic model's log loss slightly worse** (0.011137 to 0.011253, +1.0%) while it fixed
  the slope. The rule asks for calibrated probabilities first, because the published numbers are probabilities.

**Baselines (descriptive, computed after; `docs/checks/part4/audit_checks.txt`).** One rate for everyone, taken from
the other 17 departments, scores 0.012447; a rate per sex and 5-year age band scores 0.011768. The logistic model
(0.011137 raw, 0.011253 recalibrated) is 5.4% and 4.4% below the sex-and-age baseline. Of the raw model's gain over one rate,
sex and age alone give 52%.

All three models were too confident: a slope below 1 means that where two predictions differ by 1 on the log-odds
scale, the observed rates differ by less than 1 on that same scale, on average, in a department the model had not seen.

### Brier score and reliability (promised in prereg §3; added 2026-12-25)

Both were computed with the bake-off on 2026-12-14 but left out of this page. They decide nothing in the rule.
Source: `reports/part4_comparacion/` (`scripts/part4_scores.py`); DuckDB gives the same three raw scores.

| Model | Brier score, raw | Brier score, recalibrated |
|---|---|---|
| Logistic regression | 0.001654 | 0.001655 |
| Gradient boosting | 0.001711 | 0.001675 |
| MLP ensemble | 0.001654 | 0.001667 |

**The Brier score hardly separates the models.** Departures are rare (0.17% a year), so predicting one rate for
everyone, taken from the other 17 departments, already scores 0.001661 (computed after). The recalibrated logistic model is 0.3%
below that; recalibrated boosting and the recalibrated MLP are above it. The log loss, which decides, says more about rare events.

Reliability after recalibration, each cell predicted / observed departures in % a year. Group 1 holds the tenth of
person-years with the lowest predictions and group 10 the highest, about 8.7 million person-years each:

| Group | Logistic regression | Gradient boosting | MLP ensemble |
|---|---|---|---|
| 1 | 0.009 / 0.010 | 0.017 / 0.010 | 0.007 / 0.009 |
| 2 | 0.023 / 0.022 | 0.032 / 0.024 | 0.017 / 0.017 |
| 3 | 0.037 / 0.037 | 0.048 / 0.041 | 0.029 / 0.024 |
| 4 | 0.054 / 0.049 | 0.066 / 0.053 | 0.043 / 0.041 |
| 5 | 0.073 / 0.069 | 0.090 / 0.072 | 0.062 / 0.055 |
| 6 | 0.099 / 0.105 | 0.120 / 0.097 | 0.089 / 0.074 |
| 7 | 0.141 / 0.149 | 0.163 / 0.129 | 0.131 / 0.107 |
| 8 | 0.206 / 0.194 | 0.235 / 0.191 | 0.213 / 0.174 |
| 9 | 0.316 / 0.280 | 0.378 / 0.338 | 0.393 / 0.328 |
| 10 | 0.852 / 0.749 | 1.076 / 0.709 | 1.481 / 0.834 |

The logistic model is closest overall: its predictions are 0.94 to 1.14 times the observed rate in every group (0.32 to
1.09 before recalibration). In the top
group, boosting predicts 1.52 times the observed rate and the MLP ensemble 1.78 times.

This table judges the comparison, not the published rates. It uses one map per left-out department, and with it the
logistic model expects 157,396 departures against 144,639 observed, 8.8% too many. The published rates use the single
pooled map of section 2, which expects 6.6% too few.

**Did the network's convergence warning fire? No.** The rule promised to say, but the bake-off's Python messages were not
kept. On 2026-12-25 all 180 network fits were run again (90 on the held-out departments, 90 behind the recalibration),
and so were boosting's 36. They give back the stored predictions and the published recalibrated scores, and none gave a
warning; one planted to test the capture was caught. The 90 held-out network fits stopped by themselves after 15 to 16
epochs, against a limit of 20 (`docs/checks/part4/mlp_warnings.csv`, `docs/checks/part4/recal_warnings.csv`).

## 2. The recalibration map: pre-registered and amended (Amendment 1)

**From the faulty fit corrected on 2026-12-26** (`docs/checks/part4-variance/`): with the corrected fit the amended map is a = −0.797, b = 0.840, and the model expects 118,692
departures (−6.0%). The text below is as published.

The pre-registration fitted the final map on 3 development departments drawn at random (1, 14 and 22). Applied to the
final model, it predicted **199,966** departures in 2008–2017 against **126,202** observed (+58%). Held out, the
departments differ a lot: observed departures were 0.26 times (department 16) to 6.65 times (department 7) the
model's raw held-out prediction, before any map, and department 14, one of the three drawn, was 2.42 times
(`docs/checks/part4/heldout_departments.txt`). A map from 3 departments carries that one draw's noise.

**Amendment 1 (Hugo, 2026-12-14, after these results, disclosed):** the final map is fitted once on the pooled
held-out predictions of all 18 departments: a = −0.847, b = 0.836. With it the model predicts **117,883** departures
against 126,202 observed (−6.6%). As prereg §10 records, this pooled map was computed as a check before the
amendment, so its result (117,883, close to the observed total) was seen before it was chosen. Both versions are
published; the amended one is the main result. Refitting the pooled map with each department left out in turn gives
109,247 (without department 14) to 125,559 (without department 16) expected departures, 7.3% below to 6.5% above
117,883 and all below the observed 126,202 (descriptive, computed after).

| | Pre-registered map (3 departments) | Amended map (18 departments) |
|---|---|---|
| Map (a, b) | 0.336, 0.948 | −0.847, 0.836 |
| Predicted departures, 2008–2017, still abroad in 2018 | 199,966 (+58%) | 117,883 (−6.6%) |
| Cells whose observed rate is inside the 95% interval | from 0% to 44%, by table | from 67% to 90%, by table |

The last row is descriptive, computed after: these are the development cells the model was fitted on, so it is a
check of fit, not of prediction.

## 3. How often people with given traits left, and were still abroad in 2018 (amended map)

**From the faulty fit corrected on 2026-12-26** (`docs/checks/part4-variance/`): the rates by sex and age move by at most 1.2%, and every published rate stays inside its
interval. In the middle group of each table, the corrected interval is at most 10% narrower or 2% wider than the published one; 79 of 286 have an end that moves by
more than 10% of the rate, and no published rate lies outside its corrected interval. The tables below are as published.

In every table of sections 3 to 6, "left" means left in that year and still abroad in 2018. Of each emigrant the census gives only sex, age and year; the other traits are of the household or the place.
Rates are per year, 2008–2017, in the 18 development departments. "Model" is the person-year-weighted mean predicted
probability; the interval is the 2.5th to 97.5th percentile of 200 department-cluster refits. Every refit uses the
same map (a, b), so the intervals leave out the map's own uncertainty (−7.3% to +6.5% in total departures, section 2)
and the choice between maps (+58% with the pre-registered one).

**These intervals are too narrow (added 2026-12-28, computed after; `docs/checks/rates-coverage/`).** In simulations with known answers, intervals made this way held the true rate about 68% to 82% of the time, not 95%, and 43% for departments like these when a few places are extreme.
The main reason is the map (`docs/checks/map-refit/`), which stays fixed in every refit. The real data agree: the observed rate is outside the published interval in 70 of the 250 groups that are not single departments.
For what the census recorded in these 18 departments, read the observed rate. It counts only people whom a household listed and who were still abroad, so it is not the full rate of leaving. For departments like these, use the cautious interval in the last
column below. It held the average rate in 97% to 99% of cases in five of six settings and 84% in the sixth, where a few places are extreme, and less for some single groups (44% for the worst one, in the sixth setting). When it fails there, the average rate almost always lies above its
upper end: in a second simulation (`docs/checks/rates-intervals/`) it held in 85.3% of cases, with the rate above in 14.6% and below in 0.1%.

**Which place a rate describes.** Every prediction sets the department and municipality random intercepts to 0, as
the bake-off did for held-out departments; for the development cells this is a choice made in the code (B-037), not
stated in the pre-registration. Before the map, that gives the rate in a typical department and municipality, not the average over places. The map then moves it, by 1.13 times in total and by 0.93 to 2.5 times in single groups
(corrected fit), so a published rate is not the rate of a typical place. Without the map, the model expects about 105,000 departures (118,692 / 1.128) against 126,202 observed (−17%),
and part of what the map corrects is this gap.

**By sex and age** (`reports/probabilidades/cruce_1.csv`, selected rows):

| Group | Person-years | Observed | Model (95% interval, as published) | Cautious interval (added 2026-12-28) |
|---|---|---|---|---|
| Men 15–19 | 6,277,407 | 0.45% | 0.37% (0.31–0.60) | 0.21–0.63 |
| Men 20–24 | 5,146,123 | 0.45% | 0.38% (0.33–0.65) | 0.23–0.63 |
| Men 30–34 | 3,670,648 | 0.31% | 0.28% (0.25–0.53) | 0.17–0.47 |
| Men 45–49 | 2,112,625 | 0.13% | 0.13% (0.11–0.26) | 0.08–0.23 |
| Women 15–19 | 6,613,849 | 0.09% | 0.10% (0.08–0.21) | 0.06–0.18 |
| Women 20–24 | 5,620,878 | 0.12% | 0.11% (0.09–0.24) | 0.06–0.19 |
| Women 30–34 | 4,192,113 | 0.08% | 0.09% (0.07–0.20) | 0.05–0.16 |

The cautious intervals are in % a year, from the corrected fit, and were computed after the results had been seen. No point rate changes. **The intervals in `cruce_1.csv` to `cruce_7.csv` are the published, too narrow ones;** the cautious ones for all their
250 groups are in `docs/checks/rates-coverage/real_intervals.csv`. The table by department (`cruce_8.csv`) gets none.

Men aged 15–29 left at about 0.4% a year, roughly four times the rate of women of the same age, among the people households listed. By 45–49, men left at
about 0.13% a year. Whether the women's rates are too low by more than the men's depends on the outside source: by one US survey they are; by most others it is not clear, and one points the other way (section 4; changed on 2027-01-01, this said "probably").

**By year** (`cruce_7.csv`): men's rate fell from 0.27% in 2008 to 0.12% in 2009, then rose to 0.41% in 2016 (model
0.24%, 0.12%, 0.35%). Recall is shorter for recent years: a departure in 2016 is more likely to be remembered and
listed in 2018 than one in 2008, and people who left in 2008 and came back are not counted. The dates also pile up on 2008, perhaps from answers of "ten years ago": 11,122
dated departures, against 5,977 in 2007 and 4,995 in 2009, men and women together (`docs/checks/municipal-history/years_total.csv`; added 2026-12-28). So part of the fall from 2008 to 2009 may be a matter of dates, not of departures.

**By rural or urban home** (`cruce_2.csv`): rural men 15–19 left at 0.70% a year against 0.25% for urban men of the
same age; the model gives 0.48% and 0.28%. The model narrows the gap, possibly because the place intercepts are set to 0 or
because the municipal inputs (urban share and the indices) absorb part of it; no run separates the two.

**Intervals are skewed upward.** Of the 286 intervals, 63% have the point estimate in their lowest 25%, and 96% below their midpoint. Over all cells, the
200 refits predict a median of 122,267 departures (2.5th–97.5th percentile 104,807 to 223,258; from the refits, which are not published: `docs/checks/part4/refit_spread.txt`). Resamples that draw
high-emigration departments several times predict much more; the percentile interval keeps that skew. The observed
rate is below the interval's lower end in 74 of 286 published cells, and above its upper end in 8.

## 4. Associations with leaving and still being abroad in 2018, adjusted for the other listed traits (odds ratios)

**Corrected on 2026-12-26: the municipal rows below were wrong.** The published fit had lost its department effect while reporting convergence (`docs/checks/part4-variance/`). The rows about people do not
change. Corrected rates are 0.76 to 1.22 times the published ones, all inside the published intervals, which came from the faulty fit. The municipal rows are superseded by these, with the same kind of interval: earlier emigration 1.69 (1.20–2.39), Holm p = 0.024; education
1.35 (1.11–1.64), 0.024; farm work 1.35 (1.15–1.60), 0.005; urban share 0.71 (0.59–0.86), 0.005. **These intervals assume that each association is the same in every department.** For education it is not, and for the urban share it probably is
not. When each may differ, none of the 12 passes Holm (lowest p = 0.23), so the four are not confirmed (`docs/checks/part4-coverage/`, added 2026-12-27; until then this said that the urban share "does survive"). When each department is left out in turn, the intervals widen and none of the 12
municipal inputs survives: the smallest Holm p is 0.16. Added on 2026-12-26: a second program gives the same verdicts, with 0.17 as the smallest
(`docs/checks/part4-jackknife/`). **The urban share rests on one of the 18 departments:** without it the odds ratio is 0.82 instead of 0.71 and
it no longer survives (Holm p = 0.86), even with the model's own interval; without any other, it does. Earlier emigration is the most fragile of the four: its verdict depends on how much departments differ,
which 18 departments leave uncertain. A second program, written from scratch, gives the same answer (`docs/checks/part4-replication/`). The table is kept as it was published.

From the logistic model on all 18 development departments, before the recalibration map
(`reports/probabilidades/coeficientes.csv`; 95% intervals from mgcv's Bayesian covariance). The map multiplies every
log odds ratio by b = 0.836, so each odds ratio after the map is its value here raised to 0.836 (for example, women
against men, 0.23 becomes 0.29). Each one compares groups that share the other listed traits; none is an effect.

**The row for women, against outside sources (added 2026-12-26, computed after).** Among people whom households listed as having left and still being abroad, women's odds were 0.23 times men's (0.17 to 0.31) in the model (2008–2018), 0.29 in the published rates (2008–2017). One US survey points to a narrower gap over 2016–2019: 0.59 for everyone, even families with nobody left to list them, and 0.45 for non-citizens with no spouse there (groups chosen after the figures were read). But in 2018 people living there without a spouse, partner, parent or child give about 0.25, close to the census (exploratory, one survey year; living so may itself select men). Border arrests, returns from Mexico and a remittance survey, each taken whole, do not clearly: 0.28 to 0.31. Returns from the United States point the other way, to a wider gap: 0.10. If the US survey is right, the gap is narrower than ours; if not, it may be near ours, or wider. Which source is right, we cannot tell: the survey counts people living there, arrests and returns count other people or events, and the remittance survey asks households too. We cannot tell whether households that left whole explain the difference. The published 0.23 stays in the tables. In the US survey, 41.5% of the Guatemalans aged 10 to 59 who had entered in 2008–2018 were women in 2018,
and 40.1% over the surveys of 2016 to 2019; the census has 20.7% for departures of 2008–2017. For the groups compared first, the survey's own figure runs from 0.34 (non-citizens with no spouse there, 2016–2019, if newcomers are missed most) to 0.68 (people aged 26–59 in 2018, as counted), with the group and the undercount assumed, choices made after its figures were read: `docs/checks/external-validation/`. Matched to the census by age and years, those aged 26–59 give 0.71: [matching does not close the gap](checks/matched-cohort/README.md), and which source is right can't be told (added 2027-01-01, exploratory). The finer group, people there with no close family, falls below that range, with or without an undercount. [What it holds and cannot say](checks/external-validation/README.md#people-there-with-no-close-family), with the gap by period, age and home. The 0.34 is an assumption: it borrows undercount rates by sex measured for Mexicans, and nothing here shows that they hold for Guatemalans. At 0.45 the survey's odds that an emigrant is a woman are 1.9 times those of the census. At 0.34 they are 1.5 times, and 0.34 is close to the top of our interval for 0.23, which ends at 0.31. By the rule's words, which take the survey as right, the gap is still too wide there, by no more than the Mexican loss; in the survey of 2016 alone, at 0.31, it "agrees". That interval cannot test the difference: how many emigrants the census lists cancels out when a source's odds ratio is worked out. The World Bank (2022, [Figure 15](https://doi.org/10.1596/38444)) had already set this census beside this survey by sex: women are 23% of the emigrants listed and 45% of those who arrived in 2017–2019. It uses the same US survey, so it is not another independent source. Households that left whole: `docs/checks/whole-households/`.

**The census of 2002 (added 2026-12-30, after the results, from outside sources; no result changes).** Households reported 276,215 emigrants of the last ten years in it, 42.6% of them women ([Maguid 2008](https://repositorio.cepal.org/handle/11362/7226), table 7, p. 33). Our 2018 tables have 21.5% women among 150,278 (18 departments, all ages, left in 2008–2018); UNDP gives 22.5% for all 22 departments, 2002–2018. The forms differ in wording, in returned people and in period, so the two shares can be set side by side but not subtracted. Four readings, which can combine, are open and we choose none: emigration became more male; the 2018 form missed more women than the 2002 form; the forms counted different people ("permanently" may exclude temporary workers); or the 2002 split by sex may be wrong. The two questions, and a household survey taken near that census, are in `docs/checks/external-validation/`.

**These intervals are too narrow to read as uncertainty.** They assume that each association is the same in every
department, and it is not: the crude odds ratio of women against men runs from 0.06 in department 7 to 0.50 in department 1
(`reports/probabilidades/cruce_8.csv`, computed after). "If an association may differ by department", at the end of this section, gives wider ones: the main patterns by
sex, age and rural home hold, and no municipal input survives Holm. "Survives" in the last column means with the intervals
of this table only.

| Trait | Compared with | Odds ratio (95% interval) | Holm (municipal inputs only) |
|---|---|---|---|
| Woman | man | 0.23 (0.23–0.23) | |
| Age 20–24 | 10–14 | 10.0 (9.7–10.3) | |
| Age 45–49 | 10–14 | 2.6 (2.5–2.8) | |
| Rural home | urban | 1.25 (1.23–1.27) | |
| Maya, Spanish-speaking household | Maya, Mayan-speaking | 0.72 (0.70–0.74) | |
| Ladino household | Maya, Mayan-speaking | 0.99 (0.97–1.01) | |
| Household of 5–6 people | 1–2 people | 7.3 (7.1–7.6) | |
| 3 or more children under 10 | none | 0.42 (0.42–0.43) | |
| Earlier emigration 1992–2002, per SD (department level) | | 1.76 (1.51–2.04) | survives (p < 0.0001) |
| Education index (higher = more literate), per SD | | 1.49 (1.21–1.85) | survives (p = 0.002) |
| Farm-work index (higher = more farm work), per SD | | 1.43 (1.20–1.70) | survives (p = 0.0006) |
| Urban share of the municipality, per SD | | 0.78 (0.63–0.97) | does not survive (p = 0.17) |

Each 2002 index is the first principal component of its theme's shares, signed so that a named share loads
positively (`config/themes.json`): literacy for education, agricultural work for farm work.

**Household size is one of the largest associations, after age, and the least trustworthy.** Household size is rebuilt for each year by
adding listed emigrants back to their household (Part 3 rebuild). Every person who left is therefore counted in a
household that still includes them, while people who stayed are counted in households from which others may have
left, moved within Guatemala or died. This pushes emigrants into larger size bands, so the odds ratio of 7.3 is shaped
by how size is measured. Part 3 found the same problem for household types: without the add-back, the gap mostly
disappeared.

**Without the add-back, the size association reverses** (T-710, `docs/rule-part4-addback.md`, rule commit 018ac59,
written before the run; descriptive, computed after). The same model on the same risk set (78,047,224 person-years
and 126,202 departures in 2008–2017, equal to the main run), with each household counted only by the people listed
in it in 2018, gives odds ratios against 1–2 members of 0.64 (CI 0.63 to 0.65) for 3–4, 0.43 (CI 0.42 to 0.44) for
5–6 and 0.151 (CI 0.147 to 0.154) for 7 or more, against 4.57, 7.34 and 7.24 with the add-back. Crude rates in
the development departments without the add-back fall from 2.23 to 0.74 departures per 1,000 person-years from the
smallest band to the largest (`reports/robustez/sin_reagregar_tasas_crudas.csv`; the rule excluded other outputs, so these rates
are an extra check). Under the rule fixed before the
run, size does not hold. The two counts are biased in opposite directions by construction: with the add-back, every
person who left counts in a household that includes them; without it, each one counts in a household that leaves
out themselves and every other emigrant, and a household whose 2018 members were all born later falls in the 1–2
band. Neither count is shown to be a bound, so the true association with size is not identified, and size stays
reported but not read. Children reverse too (1.44 and 1.65 against 0.73 and 0.42).
All 41 terms were refitted in that run, 36 of them not about size or children (corrected 2026-12-24: this said they
were not). Three
readings move with the way size is counted (descriptive, computed after). Years: the odds ratio of 2016 against 2008 is 2.05
without the add-back, against 1.19 with it. Age: the odds ratio of ages 25–29 is 5.77 without the
add-back, against 9.79 with it. Municipal inputs (corrected 2026-12-26, `docs/checks/part4-robustness/`): earlier
emigration (Holm p = 0.02), education (p = 0.03), farm work (p = 0.01) and the urban share (p = 0.005) survive with and
without the add-back, with the model's own intervals, which assume the same association in every department. Housing survives in neither (p = 0.84 without it). Services does not survive with it (p = 0.13) and sits on
the line without it (p = 0.051), so it is not read. The published fit had lost its department effect and gave
services 0.03, housing 0.01 and the urban share 0.15. Published outputs: `reports/robustez/sin_reagregar_*.csv`.

**Municipal inputs** (12 per-SD coefficients, descriptive, computed after; Holm adjustment across the 12): earlier
emigration (adjusted p < 0.0001), the education index (p = 0.002) and the farm-work index (p = 0.0006) survive with the intervals above; the
urban share (p = 0.17), services (p = 0.09) and housing (p = 0.07) do not. These are the published values, superseded by the correction at the top of this section. The urban share keeps the direction found in
Part 2 (more urban, fewer departures). Earlier emigration varies only between the 18 departments, so it is a between-department
association resting on 18 values, as in Part 2.

### If an association may differ by department (descriptive, computed after; 2026-12-26)

An examiner's review said that the intervals above are too narrow, because the 18 departments differ. The same two checks as
in Part 2 were run on the same model (`docs/checks/cluster-intervals/part4_departments.py`; its method was committed at
24c9e43, before any of these fits):
- **Leaving out one department at a time:** 18 refits, jackknife intervals, t with 17 degrees of freedom.
- **A random slope:** the association may differ by department, for four terms chosen in advance.

The full refit gives the published table back, its fault included. Only the 18 development departments were read. All 23 fits
reported convergence, which proves little: the published fit did too with its department effect lost, and two of the slopes
lost their spread the same way. The corrected columns of the second table come from later fits (`docs/checks/part4-variance/`,
`docs/checks/part4-jackknife/`). R's one warning says that it used a single core.

| Trait | Published | Leaving out departments | Random slope |
|---|---|---|---|
| Woman, against man | 0.23 (0.23–0.23) | 0.23 (0.17–0.31) | 0.25 (0.19–0.34) |
| Age 20–24, against 10–14 | 10.0 (9.7–10.3) | 10.0 (6.6–15.2) | |
| Age 45–49, against 10–14 | 2.6 (2.5–2.8) | 2.6 (2.0–3.5) | |
| Rural home | 1.25 (1.23–1.27) | 1.25 (1.16–1.35) | |
| Maya, Spanish-speaking, against Mayan-speaking | 0.72 (0.70–0.74) | 0.72 (0.60–0.87) | |
| Ladino, against Maya, Mayan-speaking | 0.99 (0.97–1.01) | 0.99 (0.74–1.33) | |
| Household of 5–6 people, against 1–2 | 7.3 (7.1–7.6) | 7.3 (6.6–8.2) | |
| 3 or more children under 10, against none | 0.42 (0.42–0.43) | 0.42 (0.37–0.49) | |

Pooled over the 18 departments, women's odds were 0.23 times men's; in the average department, 0.25 times (0.19–0.34). In simulations the leave-out interval (0.17–0.31) held the average department's gap 87% to 91% of the time in the four deciding runs where the gap differs by department, partly because it is centred on the pooled gap, and 93% to 94% in the four where it does not. The other traits were not simulated (`docs/checks/part4-coverage/`, added 2026-12-27).

| Municipal input, per SD | Published | Corrected, leaving out departments | Holm | Corrected, random slope |
|---|---|---|---|---|
| Earlier emigration 1992–2002 | 1.76 (1.51–2.04) | 1.69 (0.96–2.99) | 0.67 | |
| Education index | 1.49 (1.21–1.85) | 1.35 (1.06–1.72) | 0.21 | 1.50 (1.03–2.17) |
| Farm-work index | 1.43 (1.20–1.70) | 1.35 (1.07–1.71) | 0.16 | 1.32 (1.04–1.67) |
| Urban share | 0.78 (0.63–0.97) | 0.71 (0.49–1.03) | 0.67 | 0.78 (0.60–1.02) |

- **What holds for groups of people, inside the census** (for sex, the direction holds and the size is open: one US survey gives a narrower gap, other outside sources do not clearly, and one gives a wider gap; see the note under the first table)**:** the differences by sex, by age up to 50–54, by rural home and for
  Spanish-speaking Maya households keep intervals that exclude 1. So do household size and children, but how size is counted still decides those (above), so they stay reported and
  not read.
- **What does not hold for groups of people:** households of "other" identity (1.10; now 0.78 to 1.55), the oldest
  age band (0.85; now 0.50 to 1.45), and 2014, 2016 and 2018 against 2008. For 2015 and 2017 the published intervals already
  included 1.
- **Municipal inputs** (changed 2026-12-27, `docs/checks/part4-coverage/`)**:** none of the 12 passes Holm with departments left out, or when each association in turn may differ by department. Four pass with the model's own intervals, corrected (earlier
  emigration, education, farm work and the urban share), but in simulations with differing associations that test declared something in 23% to 36% of datasets when every average association was zero.
  "None passes" is not proof of no association: if the published ones were real, in 36% of datasets the better test would still find none of the four.
  Added on 2026-12-26 (`docs/checks/part4-jackknife/`): the same holds without the add-back, without unlisted households and in the bounding run
  (5 of its 20 imputations). In the extended model one of the 12 survives with departments left out, education (1.48, 1.17 to 1.87; Holm
  p = 0.034); that run adjusts for schooling measured after people had left, so it is not read as a finding. When the slope may differ by
  department, none of the 12 survives.
- **A fault corrected the same day:** the first version of this table gave spreads near 0 for the slopes of farm work and the urban share. That was the lost variance again. They are 0.24 and 0.25.
- **The published table stays as it is.** The rates in section 3 do not use these intervals: theirs resample whole departments, and are still too narrow (section 3).

## 5. Robustness, people who left and were still abroad in 2018 (prereg §5; all with the amended map; `reports/robustez/`)

**Corrected on 2026-12-26.** These runs were fitted again without the fault (`docs/checks/part4-robustness/`). The reading of run (b) was wrong and is replaced below;
the files in `reports/robustez/` are as published.

| Run | What changes | Model rates against the main run |
|---|---|---|
| (b) bounding run | emigrants with an unknown year (9999) given a year drawn from their municipality's declared years, 20 imputations | 2% to 17% higher in crossings 1, 2, 5, 6 and 7; 2% to 15% higher in crossings 3 and 4, "other" identity households included; 1.01 to 1.14 times by department; the 20 imputations differ by up to 2.3% (crossing 1) and up to 1.6% (crossings 2 to 8), from the corrected fits (`docs/checks/part4-robustness/resumen.json`); the range of each group is kept only from the first, faulty fits (`b_cruce_*.csv`) |
| Without unlisted households | households that declared more emigrants than they listed are left out | from 2.4% lower to 0.5% higher (crossings 1 and 2) |
| Extended model | adult schooling added | from 4.2% lower to 2.9% higher (crossings 1 and 2) |

**What changes and what does not** (no pass rule was pre-registered for these runs). The pattern by sex, age, area
and year is the same in all three. Run (b) adds departures the main run leaves out, and every published rate rises, by 1% to 17%. An earlier version
said that rates for "other" identity households and four departments fell. That came from dividing by a main run that had
lost its department effect. Run (b) is still not a proven upper bound.

**Adult schooling (extended model, crossing 9), "possibly shaped by who left":** schooling is the highest level
among household members aged 25 and over in 2018, after the emigrants had gone. Men 20–29 in households whose adults
had no schooling or only pre-primary left at 1.23% a year, against 0.21% where an adult had secondary school or more (model 0.65% and
0.25%). The "no adult aged 25+ or not declared" group is not a schooling level and is not read: for men 30–44 it
shows 16.4% a year on 4,351 person-years, because a household whose only adult left has, by construction, no adult
left to report.

## 6. The locked departments, people who left and were still abroad in 2018 (opened once, 2026-12-14, after all other Part 4 outputs were committed)

**From the faulty fit corrected on 2026-12-26, and not redone** (`docs/checks/part4-variance/`): scoring the corrected model here would mean opening the sealed file again.

The final model (amended map, fitted on the 18 development departments) was scored on the 4 test departments drawn
on 2026-12-08 (2, 10, 12 and 15): 536,566 cells, 13,476,163 person-years, 29,286 departures in 2008–2018
(`reports/part4_bloqueados/bloqueados.json`).

| Measure | Locked departments | Limit |
|---|---|---|
| Calibration slope | 1.04 | 0.9–1.1 |
| Calibration intercept | 0.069 | within ±0.1 |
| Log loss per person-year | 0.013970 | (development held-out, with the pre-registered per-fold maps: 0.011253; the locked departments have a higher base rate) |
| Departures 2008–2017, predicted against observed | 23,879 against 25,835 (−7.6%) | |

Pooled over the 4 departments, the model is calibrated and under-predicts by −7.6% (−6.6% in development). By age it
fits less well (`bloqueados_cruce_1.csv`, model over observed): men 15–29 are under-predicted (0.81 to 0.88 times),
women 15–24 too (0.68 to 0.75 times); men 10–14 are over-predicted 2.39 times, women from 30–34 on 1.23 to 3.52 times,
and men from 45–49 on 1.25 to 2.00 times. The over-predicted groups have few departures, so they weigh little in the
pooled slope. This is a sanity check only; nothing was changed after it. These departments' municipal emigration shares had already been opened at Part 2's step 9,
so this is not a clean holdout for the outcome's municipal level (`docs/design-part4.md` §7, disclosed 2026-12-15, after the results). The opening is guarded by the code, which refuses a second run; no separate access log was kept.

## 7. Fit warnings and other disclosures (ds-audit)

- **mgcv on this Mac has no OpenMP, so each bam fit runs on one thread; the fit itself is unchanged, and parallel fits run as separate R processes.** Every R fit printed this note (bake-off, final fit and refits, robustness and locked runs).
- **2 of the 200 refits (84 and 151) logged NaNs in sqrt(family$dev.resids) during fitting; every prediction of both is finite and between 0 and 1, and their expected departures in 2008–2017 rank 41st and 135th of the 200 refits, from the lowest.**
- **Amendment 1 was made after the pre-registered outputs were seen.** Both versions are published side by side
  (section 2).
- **The refits are department resamples:** 4 of the 200 expect more than twice the median number of departures in
2008–2017, which is what
  drawing a high-emigration department several times does. They are kept; they make the intervals skew upward.
- **The random-effect variances were not checked for collapse to zero, and the department's had collapsed** (found and corrected on 2026-12-26, section 4), and the 200 refits' own convergence flags were
  deleted with their temp files; only their predictions (finite, between 0 and 1) were checked.
- **Hand check** (prereg §6, done on 2026-12-13, said here since 2026-12-31): three cells of crossing 2 were counted again from the raw files by a separate query (`docs/checks/part4_hand_check.py`); person-years and departures were equal.
- **Temporary files:** the amended run first left 240 GB of fit files on disk; they were moved to the Trash and the
  code now removes each fit's files once its result is saved (briefs B-046, B-047). No result changed.

## 8. What this does not show

- **Who left and came back, and who left with the whole household,** are not in the census: rates count only people
  still abroad in 2018 and listed by a household still in Guatemala. They are probably too low, but the rates by household size could err either way (section 4).
- **Recall:** departures early in the window are more likely to be forgotten or to have returned, so part of the
  rise over time may be recall.
- **Traits are 2018 values** applied back to 2008–2017. Household size, children and schooling are measured after the
  emigrants left; size is rebuilt with them added back (section 4).
- **Ages can be off by one year** (said since 2026-12-31). The census was taken in the middle of 2018 and ages are moved back in whole years, so a person near a birthday can fall in the next age band. How many do was not measured.
- **No outside check of the rates** (for how much the census misses, see `docs/checks/undercount/README.md`): no published figure gives departures per person-year to compare with. Blanton (2026, *Population Research and Policy Review* 45, 29) finds that this census and apprehensions at the US border move together over time (r = 0.90 in the article) and rank departments in a similar order, which supports the timing and the broad geography, not the level. The study's own check of outside sources is split
  (computed after, `docs/checks/external-validation/`): returns from the United States in 2017 rank departments alike (rank correlation 0.95), but the IOM remittance survey of 2016 shows no such agreement (0.11). The totals tie to the
  census file.
- **No person-level reading.** A rate for a group is a pattern for the group, not a fact about any person in it
  (prereg Amendment 2, 2026-12-19: published wording).
- **Department differences are large and mostly not explained by the listed traits** (held out, 0.26 to 6.65 times
  the prediction). The published rates set the department and municipality intercepts to 0, so a group's rate is not the rate in any one department. After the map it is not the
  rate in a typical place either (section 3).
- **The intervals hold the map fixed** (section 3): they cover department resampling, not the map's uncertainty, and are too narrow for it (section 3).
