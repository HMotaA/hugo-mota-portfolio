# Can finding 1 be broken? ("No model beat earlier emigration")

**Exploratory, computed after.** The rule ([RULE.md](RULE.md), commit d5c4e3be on the author's computer; public copy made on 2026-12-28) was committed before any result here; the public history was condensed, so it cannot show that order ([why](../../../CHANGELOG.md#2026-12-27-about-this-days-history)). 266 municipalities in the
18 development departments. The 4 test departments and every sealed file stayed closed. No department is named.

## Answer

- **The sentence is true with the 18 departments together, but the verdict is fragile.** Leave one department out of the whole comparison, training included, and boosting (d) beats the baseline by the study's own
  rule: +0.73 points (0.1 to 1.2), also above 0 on the stricter interval (0.1 to 1.4). `RULE.md` calls that a break; the pages say fragile, because one deletion of 18 can do it by chance.
- **It does not turn into "conditions beat history", nor into "the models are useless".** One deletion of 18 can do this by chance (section 1). In the middle deletion (d) gains 0.2.
- **"No model" is too wide.** Three models never tried before gain 0.24 to 0.46 points, and none passes the rule. The plain average of (b) and the published models is above 0,
  +0.24 (0.0 to 0.4), but not after adjusting for the three tries (Holm).
- **The fair reading is "too little data to tell".** Gains of 0.5 points, the size the study asked for, are not ruled out for three of the four richer published models.

| Question | Holds? |
|---|---|
| No published model beats (b), all departments, any of 7 measures of error or rank over all municipalities | yes |
| The same without any one department | **no**: one deletion lets (d) pass the rule |
| No new model beats (b) | yes; two deletions let the hierarchical model (H) pass |
| (b) does not detectably beat one national rate | fragile: 4 deletions of 18 change it, none on the stricter interval |

## 1. One department at a time

Each department leaves the training sets and the score: 153 refits a model. Gains over (b) in points of mean absolute error.

| Model | All 18 | Without one: range | Beats (b) in | Smallest gain the rule finds |
|---|---|---|---|---|
| (a) one national rate | −0.6 | −0.7 to −0.2 | 0 of 18 | 0.6 to 0.9 |
| (c) multilevel, map term | 0.0 | not run for all | 0 of 2 tried | not run for all |
| (d) gradient boosting | 0.2 | −0.1 to **0.73** | **1 of 18** | 0.8 to 1.4 |
| (e) Gaussian process, first fits | −0.5 | −0.7 to **0.6** | **1 of 18**, weak | 0.7 to 1.4 |
| (e-linear), first fits | 0.3 | 0.1 to 0.4 | 0 of 18 | 0.7 to 1.1 |
| H, new (section 5) | 0.4 | 0.2 to 0.7 | 2 of 18 | 0.6 to 0.8 |

- **The same department** does it for (d), (e) and H. (e)'s flip is weak: its stricter interval reaches just below 0.
- **The two Gaussian processes were searched again** from at least 200 random starts a fit (2026-12-28, `docs/checks/gp-starts/`): 38 of 306 fits had stopped short. At the best fits the counts of this table are the same, 1 of 18, weak, and 0 of 18.
  The other figures of their two rows are from the first fits.
- **(e-linear), the published best, never passes.**
- **"Shaken", the rule's milder word** (added 2026-12-31): a gain detectable on both intervals without one department. It happens for H in 3 of 18 deletions and for (d) in 1, and for none of (a), (e) and (e-linear). For (c) it is not known: it was refitted for two deletions only.
- **By chance,** in 1,000 simulated sets of departments with predictions kept, one deletion of 18 makes (d) pass a rule that it did not pass whole:
  - in 23% of them if its true gain is the observed 0.19 points;
  - in 10% if its true gain is 0, and in 25% for at least one of the four richer models (the independent review got 21%).
  With refits these rates are unknown.
  No chance rate was worked out for a lead that only becomes detectable, nor for the baseline against one national rate (added 2026-12-31).
- **The baseline against one national rate:** without one department its lead becomes detectable in 4 of 18 deletions, in none on the stricter interval. No deletion turns it against the baseline.
- **The rule also asked for deletions with the published predictions kept.** They were run: no published model passes in any of the 18. Their values are not given.
- **It can fail:** a planted table where one department hides a gain is flagged, the same gain spread evenly is not (`yardstick.csv`).

## 2. Other measures of error

Fixed in advance: absolute error with each municipality counted once (decides) and weighted by households (reported, decides nothing). The others are new. Holm over 35 tests, jackknife intervals.

- **No model wins under any measure of error, or of rank over all municipalities.** The closest is (e-linear): households 0.6 (−0.4 to 1.6), log-odds 0.1 (−0.1 to 0.2).
- **By households (d) and (e-linear) both gain 0.6 points,** more than the bar, but the intervals are wide (−0.6 to 1.9; −0.4 to 1.6).
- **Inside a department (b) cannot order the municipalities at all,** because it gives them all the same value. Boosting partly orders them: mean rank correlation 0.34 (0.15 to 0.52). The other three reach 0.1 to 0.2.
  **This is a description, not a significant result:** adjusted by Holm, its p-value is just under 0.05 over these 35 tests but above 0.05 over all 48, and a sign-flip test over the departments gives about 0.11 over the 35.
  By the rule's word the other three are leans (added 2027-01-01): the stricter interval of each, taken alone, is above 0, and none passes Holm over the 35 tests.
- (a)'s negative rank correlation is an artefact: leaving out a high department lowers the national rate used to predict it.

## 3. Other targets

Already published, and unchanged: without split municipalities, 2009–2018, upper bound; no model beat (b). New, all models refitted:

| Model | Any emigrant, any date: gain | Emigrants of 2008–2018 per 100 households: gain |
|---|---|---|
| (a) one national rate | −0.8 (−1.6 to −0.1) | −0.8 (−1.5 to 0.1) |
| (c) | 0.0 (−0.9 to 0.6) | 0.1 (−1.0 to 1.0) |
| (d) | 0.1 (−0.9 to 0.8) | 0.5 (−0.6 to 1.4) |
| (e) | −0.8 (−1.8 to −0.1) | −0.6 (−1.6 to 0.1) |
| (e-linear) | 0.4 (−0.1 to 0.9) | 0.5 (−0.1 to 1.1) |
| H (extra, not in the rule) | 0.5 (−0.1 to 1.0) | 0.7 (0.1 to 1.4) |

- **No published model beats (b) on either target** (Holm over 10: none under 0.05). For emigrants per 100 households, (d) and (e-linear) gain 0.5 points, about the bar, with intervals that hold 0. (b) misses by 5.1 there.
- **H passes the 0.5-point rule for emigrants per 100 households,** 0.7 (0.1 to 1.4), but its stricter interval reaches just below 0.

## 4. What a gain means in households

- **The bar of 0.5 points** is about 31 households in the median municipality (6,224 households). (b)'s typical miss is about 140 households.
- **In total,** (b) misplaces about 84,000 households (the miss of each municipality times its households, added up) out of 2.84 million. (e-linear) misplaces about 18,000 fewer, with an interval from about 10,000 more to 50,000 fewer; (d) about
  18,000 fewer, from about 20,000 more to 50,000 fewer (stricter intervals). So the size that would matter in practice cannot be told from 0.
- **For choosing places the models barely help:** the municipalities with the highest predicted share, up to a fifth of all households, hold 41% of the households with an emigrant by (b), 44% by (e-linear), 40% by (d).
  The perfect order would hold 58%, one national rate 8%.
- **Is "no detectable gain" fair?** Yes, if it says the other half. The intervals reach 0.57 (c), 0.78 (d) and 0.72 (e-linear), so a gain at the bar is not ruled out. The smallest gain found reliably
  (0.70 to 1.31) moves by up to 0.1 either way with the random numbers alone (20 other streams).

## 5. Three challengers, fixed before any result

| Model | Error | Gain over (b), 95% interval | Stricter interval | Under 0.05 after Holm, 3 tests | Smallest gain found reliably |
|---|---|---|---|---|---|
| **H**, hierarchical linear model | 3.0 | 0.43 (0.0 to 0.8) | −0.1 to 0.9 | no | 0.7 |
| **M**, half (b), half the mean of the four published models | 3.2 | 0.24 (0.0 to 0.4) | 0.0 to 0.5 | no | 0.6 |
| **S**, super learner (stacking) | 3.0 | 0.46 (−0.2 to 1.0) | −0.2 to 1.1 | no | 0.9 |

- **None passes the rule.** M's gain has the narrowest interval, just above 0, but is under the bar. H's interval reaches just below 0.
- **H's gain comes mostly from the conditions, not the form:** the same model with earlier emigration only gains 0.1 (−0.1 to 0.3); adding the 11 conditions adds 0.3 (0.0 to 0.6).
- **S gives (b) a weight of 0 in every fold;** H and (e-linear) get about 0.4 each, (d) about 0.2 on average. These all hold earlier emigration inside.
- I chose H knowing that (e-linear) did well, so three tries understate the search. The study had scored the municipalities of these departments many times before.

## 6. Error in the baseline

The 1992–2002 rate is a full count, so it has no sampling error, but households that left whole or forgot someone are missing. Nobody knows how unevenly.
- **More error makes (b) worse and does not change H's lead:** a random error of 20% by department takes (b) from 3.4 to 3.6 points and its lead over one national rate from 0.6 to 0.4; H's gain over (b) stays at 0.4.
- **Taking error out** (SIMEX, if the present error were 20%): (b) 3.3, its lead over the national rate 0.7, H's gain 0.5. So a noisy rate can help explain why the baseline barely beats one national rate; it does not
  explain why the models fail to beat the baseline. This rests on an assumed error, even across places, and an extrapolation.
- **The other levels the rule asked for** (added 2026-12-31): random errors of 10%, 30% and 50% take (b) to 3.5, 3.7 and 4.1 points, and H's gain is 0.4, 0.4 and 0.6 (`error_added.csv`). If the present error were 10% or 30%, taking it out gives (b) 3.4 or 3.1 and H's gain 0.4 or 0.5 (`error_removed.csv`).

## What changed on the published pages

One sentence each in the README (finding 1), `docs/results-prediction.md` (the answer, and what the municipality's own history means for it) and `docs/model-card.md`: the verdict is fragile, and boosting partly orders municipalities inside
departments. All are labelled exploratory. No published number changed. The chance rates of section 1 stay on this page.

## Independent review

An independent statistician (another Claude agent) wrote their own code and reproduced the deletion that matters (+0.73, 0.2 to 1.3; 0.1 to 1.2 here), two other deletions, the chance rate and the rank correlation. Corrected after it:
- **Holm over the 48 tests had read p-values rounded to three decimals.** The rank correlation's is above 0.05, not under it, so nothing here calls it significant. The sign-flip test is the review's; I repeated it.
- **"By chance about 1 time in 4" assumed a true gain of 0.19 (the published one) and kept predictions.** The rates for no true gain are now beside it.
- The households now have their intervals, (c) says "0 of 2 tried", and (e) said that its best fit was not checked (it is now: `docs/checks/gp-starts/`).

## Methods, by exact name

- **Gain:** pooled mean absolute error of (b) minus the model's, leave-one-department-out cross-validation, 18 folds. **Interval:** percentile cluster bootstrap, 2,000 resamples of departments, the published stream. **Stricter interval and
  p-values:** delete-one-department jackknife, Student's t with departments minus 1 degrees of freedom. **Adjustment:** Holm. **Smallest gain:** simulation of `docs/rule-mde.md`.
- **H:** linear mixed model on the empirical logit with known binomial variance; one normal prior for the 11 condition slopes; department and municipality random effects; restricted maximum likelihood (REML), Nelder-Mead from five starts.
  Checked by a second program (Henderson's mixed-model equations, L-BFGS-B, four other starts): the criterion agrees within 0.0001 in all 36 fits of H and its control, and no SD is near 0. The 90 standard deviations agree within 0.3%; they are, to the nearest 0.2, in `docs/checks/fit-audit/fits.csv`.
- **M:** mean of logits. **S:** super learner, non-negative weights adding to 1, least absolute error by linear programming (HiGHS), on the 17 inner held-out departments.
- **Rank correlation inside departments:** Spearman's, mean over departments weighted by municipalities; sign-flip test over all 2^18 signs of the departments.
- **Error in the baseline:** SIMEX, lognormal error, 200 draws a level, quadratic extrapolation in the variance.

## Checks

- **The published numbers came back** from my own scoring code: all errors, gains, intervals and detectable gains (`published.csv`).
- **The deletion that matters** was scored again with the study's `src/compare.py`: 0.73 (0.1 to 1.2), passes.
- **A pair fit equals the study's own fold** on a table without the other department (boosting, one pair: difference 1e-16). H's predictions equal those of the second program's equations (1e-12), and changing a held-out department's outcome
  does not change its prediction (`verify.py`).
- Checked against the suppression rule (`docs/data-card.md`).

## Not finished

- **Model (c) was refitted for 2 of the 18 deletions,** the two that the rule names. The other 16 are unknown.
- **The fits of the two Gaussian processes on the new targets were not checked for their best fit;** those without a department were, on 2026-12-28 (`docs/checks/gp-starts/`).
- **The refits of H** without pairs of departments and on the new targets were not checked with the second program.
- **There is no chance rate with refits:** it would need thousands of fits.

## Limits and changes from the rule

- The tolerances and planted tests on this page were printed by the scripts, not saved in a table.
- The first check compared detectable gains from another random stream and stopped, by up to 0.05 points. It now uses the published stream and gives the published values.
- H was refitted in the deletions, as the rule asks. The verdict above rests on (d), a published model.
- In the simulations of section 6, H keeps the variances of its error-free fit; only its coefficients are refitted.
- H on the new targets was not in the rule. It is shown, not counted.
- The 90 new rows in `docs/checks/fit-audit/fits.csv` (36 fits) are in the later totals of that check's page, not in those of its first two rounds.
- Places, not people; prediction, not cause.

## Files

`common.py`, `fixed.py` (tests 1, 2, 4), `fits.py` (`pairs`, `targets` or `deletions`), `hier.py`, `refits.py` (tests 1, 3, 5), `lone.py`, `error_in_baseline.py` (test 6), `verify.py`. Tables: `published`, `influence_whole`, `lone_department`,
`yardstick`, `measures`, `households`, `targets`, `challengers`, `blend_weights`, `error_added`, `error_removed`, `holm_all` (`.csv`). Predictions stay in `~/gtm-work/finding3/`, outside the repository.
