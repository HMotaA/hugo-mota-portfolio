# Model card: Guatemala emigration study

One row per model or AI component: what it does, its role, its headline result and where the rule and the numbers
live. **Roles:** *pre-registered* (its rule was committed and pushed before any result), *sensitivity* (a check of a
pre-registered result, said so where shown), *post hoc* (chosen after results; descriptive only). Every result is at
the municipal or group level and describes association, not cause. The 4 test departments were opened at step 9 of
the plan and are not a clean holdout for anything after it.

## Parts 1 to 3: what 2002 conditions say about 2008–2018 emigration

| Model | Role | Headline | Rule / results |
|---|---|---|---|
| Part 1: five predictors of a held-out department's emigration: (a) national mean, (b) earlier emigration only, (c) multilevel model with a spatial term, (d) gradient boosting, (e) Gaussian process | pre-registered | No model beat baseline (b) in development: the best gain was +0.32 points of MAE (−0.13 to +0.72), under the 0.5-point bar. Fragile: without one department, (d) gains 0.73 (0.1 to 1.2; exploratory). The 4 test departments, opened once afterwards, question it, weakly: there (d) gained +0.79, over the bar, and (c) +0.50 after rounding, just under it (step 9); with no better model the rule would say so for 30% to 63% of groups of 4 (computed after, `docs/checks/committee/`) | `docs/plan-emigration-drivers.md` §5; `docs/results-prediction.md` |
| (e) with earlier emigration as a linear mean | pre-registered (second GP form) | The best of the comparisons on MAE (3.13 points), still not a detectable gain over (b) | `docs/results-prediction.md` |
| (d) tuned on municipality MAE | post hoc (its own rule committed first) | The verdict held: tuned on the metric it is scored on, (d) still does not beat (b) | `docs/rule-posthoc-d.md`; `docs/results-prediction.md` |
| A municipality's own 2002–2007 record from the 2018 census, alone and with the 2002 conditions | post hoc (exploratory, computed after; rule committed before its result) | Alone it misses by 2.04 points against 3.45 for (b), +1.41 (0.75 to 1.97). With it known, the 2002 conditions do add: the multilevel model does 0.64 points better than the record alone (0.35 to 0.94), over the bar, and so do both Gaussian processes; boosting falls just short. Not a forecast: the record comes from the same census as the outcome. Reporting that is uneven along the conditions could look the same | `docs/checks/municipal-history/`; `docs/results-prediction.md` |
| Part 2: one generalized additive model per theme, department and municipality random effects | pre-registered | 5 of 16 rows stable, 4 distinct associations: border distance and urban share (negative), earlier emigration and education (positive); urban share is the firmest, but its interval assumes no gap between town and country in reporting emigrants (1% fewer recorded per 20 points more urban is enough to include no association; exploratory, `docs/checks/committee/`), and part of it rests on one of the 18 departments (without it −0.19 instead of −0.29, Holm p = 0.13; computed after), and when each department is left out in turn none survives Holm (computed after); in Part 4 urban share passes only if its association is the same in every department (p = 0.005), not with departments left out or a slope that may differ, and it rests on the same department: without it the odds ratio is 0.82 instead of 0.71 and it no longer survives, even with the model's own interval | `docs/prereg-part2.md`; `docs/results-part2.md` |
| Part 2 with a spatial term (Delaunay and k = 5 graphs) | sensitivity (Delaunay: computed after; k = 5: pre-registered graph) | Border distance and earlier emigration lose their signal, and under k = 5 education too; urban share holds, but so it would in 93% to 100% of simulations where one of two unmeasured conditions makes the whole association, and in 59% with a third (`docs/checks/committee/`) | `docs/results-part2.md` (spatial sections) |
| Part 3.1: municipality types (Gaussian mixture on 11 standardised 2002 inputs) | pre-registered | By the rule no number of types is stable; 2 types reported as unstable. The ratio of their shares, 2.1, has a 95% interval from 0.91 to 3.61 when departments are resampled (computed after) | `docs/design-part3.md` §2; `docs/results-part3-municipios.md` |
| Part 3.4: household types (latent class analysis on 2,835,795 rebuilt households) | pre-registered | 3 types, stable. The type with the largest households had an emigrant in 7.2% of them if emigrants are counted back into their household, 3.95% if not, so that result depends on the count | `docs/design-part3.md`; `docs/results-part3-households.md` |
| Part 3.6: look-alike municipalities | pre-registered | A label shows only where the look-alike count is at least 50 (D-31); all 266 counts are, so none is hidden | `docs/results-part3-households.md` |
| Multiple-comparison adjustments of Part 2 (Holm, Benjamini–Hochberg) | post hoc (computed after) | Only 2 of the 4 distinct findings survive Holm with the published intervals; none does when each department is left out in turn | `docs/results-part2.md` (Multiple comparisons) |
| Part 2 spatial stability refits | sensitivity (computed after) | No finding falls below the 80% sign rule | `docs/rule-spatial-stability.md`; `docs/results-part2.md` |
| Part 3.1 full-covariance check of the municipality types | sensitivity (computed after) | As published, the two-type split held (adjusted Rand index 0.81 against the 0.8 bar); at the best fits of both mixtures it does not (0.59; corrected 2026-12-26, `docs/checks/fit-audit/`) | `docs/rule-full-cov.md`; `docs/results-part3-municipios.md` |
| Minimum detectable effect of the Part 1 rule | post hoc (computed after) | The rule finds a real gain 4 times in 5 only from 0.70 to 1.31 points | `docs/rule-mde.md`; `docs/results-prediction.md` |

## Part 4: how often people with given traits left, 2008–2017

| Model | Role | Headline | Rule / results |
|---|---|---|---|
| Bake-off: logistic regression, gradient boosting, MLP ensemble on 2,278,657 person-year cells | pre-registered | Logistic regression won, the only model inside the calibration limits after recalibration (repeated with the corrected fit on 2026-12-26: same winner). The network had the lowest raw log loss; with the pooled map of Amendment 1 all three would qualify and the paired comparison, not run, would decide | `docs/prereg-part4.md`; `docs/results-part4.md` §1 |
| Recalibration map, pooled over all held-out departments | post hoc (Amendment 1, after results, disclosed) | Replaces the pre-registered map fitted on 3 departments; both are published side by side | `docs/results-part4.md` §2 |
| Robustness runs: bounding run (years not declared imputed), without unlisted households, extended model (adult schooling) | pre-registered sensitivity, no pass rule | The pattern by sex, age, area and year is the same in all three | `docs/results-part4.md` §5 |
| Associations with each department left out in turn (jackknife, t with 17 degrees of freedom), and with a random slope | post hoc (computed after) | Women against men: 0.23 (0.17 to 0.31) pooled; 0.25 (0.19 to 0.34) in the average department. In the published rates, which come after the recalibration map, women's odds are 0.29 times men's, other listed traits equal; 0.23 is the model's coefficient before the map. Inside the census the gap holds; outside sources disagree on its size: see the next row. None of the 12 municipal inputs passes Holm when its association may differ by department; four pass if it may not (corrected: the published fit had lost its department effect) | `docs/results-part4.md` §4; `docs/checks/part4-coverage/` |
| The gap between men and women against US survey data, arrests, returns and an IOM survey (ratio of odds; no model fitted) | post hoc (computed after; rule committed before the outside figures were read; the exact survey group named after them) | Among people whom households listed as having left in 2008–2017 and still being abroad, women's odds were 0.23 times men's (0.17 to 0.31) in the model, 0.29 in the published rates. One US survey points to a narrower gap over 2016–2019: 0.59 for everyone, even families with nobody left to list them, and 0.45 for non-citizens with no spouse there, closest to those a household can still list (groups chosen after the figures were read). Border arrests, returns and a remittance survey, each taken whole, do not clearly: 0.10 to 0.31. We lean towards the US survey, a judgement: it counts people living there, while arrests and returns count other people or events, and the remittance survey asks households too. We cannot tell whether households that left whole explain the difference. The World Bank (2022, [Figure 15](https://doi.org/10.1596/38444)) had already set this census beside this survey by sex: women are 23% of the emigrants listed and 45% of those who arrived in 2017–2019. It uses the same US survey, so it is not another independent source. | `docs/checks/external-validation/`; `docs/checks/whole-households/` |
| Coverage of the published rates' 95% intervals, in simulated data with known answers | post hoc (computed after; rule committed before the coverage was read) | Too narrow: they hold the true rate about 70% to 80% of the time, and 43% for departments like these when a few places are extreme. A cautious interval stands beside seven rates by sex and age; no rate changes. A rate is not that of a typical place | `docs/results-part4.md` §3; `docs/checks/rates-coverage/` |

Rates read: "people with these traits in 2008–2017 left at about X% a year, and were still abroad in 2018".

## Reading the scanned 2002 report

| Component | Role | Headline | Rule / results |
|---|---|---|---|
| Readers: Vision OCR, Qwen (local), Claude (blind sheets), a whole-row Qwen baseline | pre-registered | Qwen misread 2.8% and Claude 2.2% of eligible cells; neither meets the 0.5% bar unaided, and Vision OCR has no score (it failed its decoy gate), so published values keep a human in the loop | `docs/prereg-extraction.md`; `docs/results-extraction.md` |
| Reader network (convolutional and recurrent, trained on the Mac) | pre-registered | R1 miss: 28 of 2,500 wrong (1.12%) against the 1.0% bar; it does not join the desk | `docs/prereg-reader.md`; `docs/results-reader.md` |
| Reading desk: router over recorded readings, local Qwen explainer | pre-registered | The router reproduces M1's vote; the explainer's first run is a miss (D3), the rerun descriptive | `docs/prereg-desk.md`; `docs/results-desk.md` |
| Error budget: 200 draws of the recorded alternatives under the printed totals | pre-registered | Every graded claim held in 200 of 200 draws by construction (no draw changed a model input); it trusts the printed totals | `docs/prereg-error-budget.md`; `docs/results-error-budget.md` |

## Answering questions about the study

| Component | Role | Headline | Rule / results |
|---|---|---|---|
| "Ask the study": local Qwen agent with three read-only tools and a number checker | pre-registered | Missed 4 of 7 bars in its one sealed run of 80 questions: exact numbers (29 of 40), right sources (35 of 45), wording (1 violation) and valid format (75 of 80). It refused 29 of the 30 questions it had to refuse. Only recorded answers are shown | `docs/prereg-agent.md`; `docs/results-agent.md` |

## Limits that apply to every row

- Municipal and group results only; never a statement about a person or a household.
- 266 development municipalities in 18 departments: comparisons at the department level rest on 18 independent
  units, which limits what any comparison can detect (`docs/results-prediction.md`, minimum detectable effect).
- The outcome misses households that left entirely, people who came back, and early departures forgotten by recall;
  Part 4 applies 2018 traits back to 2008–2017 (`docs/data-card.md`, Known biases and limits).
- Audit cards: `docs/ds-audit-parts1-3.md`, `docs/ds-audit-part3-households.md`, `docs/ds-audit-part4.md`,
  `docs/ds-audit-reader.md`, `docs/ds-audit-error-budget.md`, `docs/ds-audit-extraction.md`, `docs/ds-audit-desk.md`,
  `docs/ds-audit-agent.md`. Six checks stay failed: `docs/checks/open_fails.json`.
