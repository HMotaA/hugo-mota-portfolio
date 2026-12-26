# Rule: does earlier emigration from the same municipality go with later emigration?

The scripts were tried on invented histories only.
Written and committed 2026-12-26, before any relation between the 2002-2007 departures and the outcome was computed.
**Exploratory, computed after:** every published result of the study was already known. The commit is local only (nothing
is pushed), so its date rests on this repository's history. Development departments only; the 4 test departments are
dropped inside the query and never read here.

## 1. Definitions

Source: the household and emigrant files of the 2018 census, joined on the household key. Municipalities are those of 2002
(split ones go back to their parent), as in `src/target2018.py`.

- **Municipal history (main, "any"):** households with at least one listed emigrant who left in 2002-2007, over all
  households in 2018. A household with departures in both periods counts in **both** the history and the outcome.
- **One-period version ("one"):** households with departures in both periods are removed from the history, the outcome
  and the base. No household can then be on both sides.
- **Window 2009-2018 ("w09"):** history as in "any", outcome 2009-2018. Reason: years are rounded ("ten years ago" is
  2008), so some earlier departures may sit in 2008.
- Departures with no declared year count in neither period.
- **Form in the models:** the empirical logit of the share, log((k + 0.5) / (n - k + 0.5)), because the outcome is modelled
  on the same scale. For the history-alone model the share in percent, the form (b) uses, is shown as a sensitivity. It decides nothing.

## 2. Known biases, stated before the numbers

1. **Same answers.** One person in 2018 reports both periods. A place that reports emigrants less fully does so in both,
   which creates or inflates a positive link. The one-period version does not remove this.
2. **Older departures are forgotten more**, and long absent people may no longer be named. That adds noise (toward 0)
   and, if uneven by place, bias of unknown sign.
3. **Dates move.** An earlier departure dated 2008 or later puts the same event in the outcome (inflates).
4. **Survivors only.** Households that left whole, and emigrants who came back, are missing from both periods.
5. **2002-2007 is not "before 2002".** It follows the 2002 conditions, so it may carry part of their association
   with later emigration. A condition that shrinks when history is added is not thereby explained away.
6. **It is not a forecast.** At prediction time a user would have had this information only from a census taken in
   2018, the same one that gives the outcome. (b) uses the 2002 census. History is a same-source benchmark here, never
   a baseline that was available in 2002.

## 3. Prediction comparison

The study's 18 folds, scores (`src/compare.py`), 0.5-point rule, calibration limits (slope 0.8-1.2, coverage 80-97%) and interval (2,000 resamples of
whole departments, the published seed stream). First the published (b) must come back: every prediction within 1e-9 of
`reports/prediccion/predicciones.csv` and the error 3.447077 at six decimals. If not, stop.

| Model | Inputs |
|---|---|
| (b) | published: the department's 1992-2002 rate |
| (h) | municipal history alone: (b)'s binomial GLM with history as its input |
| (hd) | the department's own history rate (all its households pooled) alone: what history says without the municipality |
| (b+h) | (b)'s GLM with both |
| (c+h), (d+h), (e+h) | the published models with history as a 13th input |
| (e-linear+h) | the published e-linear, with earlier emigration and history both in the linear mean |

Each, and each published model without history, is compared with (b) **and** with (h). The published predictions of (a), (c), (d),
(e) and (e-linear) are read from the file; the code used here for the models with history must first give back the published
predictions of fold 1 when history is left out (within 1e-6). The "one" version refits (b), (h), (hd) and (b+h) on its own outcome,
and so does "w09"; the four slow models run on "any" only. The gain that the rule can find 4 times in 5 (`src/mde.py`) is given for each pair.

**Reading.**
- (h) is a **harder baseline** if it beats (b) by the rule: gain at least 0.5 points and interval above 0. If the
  gain is positive but fails either part: "no detectable difference". If its interval is below 0: (b) is harder.
- "A richer model beats municipal history" only if it beats (h) by the same rule.
- The answer is "the same in all versions" only if the verdict is the same in "any", "one" and "w09".

## 4. Associations

The study's binomial multilevel model (`src/glmm.R`, engine gam; inputs in SDs over the 266 municipalities; department
random intercept, municipality random effect, department means).
- **Four published associations** (urban share, education, border distance, earlier emigration): each theme's own model plus history and
  history's department mean.
- **History alone:** history and its department mean.
- **History adjusted:** the same plus geography, identity, urban share, their department means, and earlier emigration.

Intervals: leaving out one department at a time, t with 17 degrees of freedom, as in `docs/checks/cluster-intervals/`. Holm over these six
coefficients, per version. The full fits use the engine gam; the refits without a department, and the simulations of section 5, use bam, as the
study's own subset refits do (on two invented data sets the two engines differed by at most 0.0001). The full fit without history must first give the four published estimates back (1e-6).

**Reading.** History "goes with" later emigration within departments if its interval excludes 0 after Holm (p < 0.05) in "any" **and** "one".
A published association "holds with history added" if its sign stays, its interval excludes 0, and its estimate keeps at least half of its
size; "weakens" if the sign stays but one of the others fails; "is gone" if the sign changes. Whether its interval excluded 0
*before* history was added is shown beside it: urban share and earlier emigration did, the other two did not.
Neither reading is about cause.

## 5. Proof that it can fail

**Shuffle.** History is shuffled among the municipalities of each department, 200 times. Pass: the shuffled (h) beats (b) by
the rule in at most 5% of shuffles, and the mean history-alone slope is within 0.05 of 0 (log-odds per log-odds). A shuffled (h) keeps the
department level, so it should score about like (hd). If the first part fails because (hd) itself beats (b), that is said.
Boosting is also run once with shuffled history (d+shuffled): it must not beat the published (d) by the rule.

**Shared error.** Simulated municipalities with **no** municipal link between the periods: each period keeps its
observed department means and its observed spread within departments (sampling noise removed), drawn independently. Then:
- each municipality reports a share r of its emigrant households, the same in both periods: logit(r) is normal around 0 (half reported,
  the middle of `docs/checks/undercount/`) with SD s. The true spread is reduced so that the total stays as observed;
- a share m of the 2002-2007 emigrant households is dated in the outcome window instead.

| Setting | s | 90% of municipalities report between | m | Runs |
|---|---|---|---|---|
| none | 0 | 50% and 50% | 0 | 200 |
| **plausible** | 0.5 | 31% and 69% | 10% | 200 |
| **harsh** | 1.0 | 16% and 84% | 25% | 200 |
| planted true link of 0.5 | 0 | 50% and 50% | 0 | 50 |

s and m are judgements: no source measures them by municipality. The 37% to 57% range and the 53% against 44% (villages against
cities, Mexico) of the undercount check are narrower than "plausible". The planted link must be found (mean slope 0.4 to 0.6) and "none"
must give a mean slope within 0.05 of 0.

**The yardstick** is the 97.5th percentile of the false history-alone slopes (log-odds per log-odds), and of the false gains of (h)
over (b). The real slope is **beyond** a setting when the lower end of its leave-one-department-out interval is above it, **above** it when only the
estimate is, and **not distinguishable** from it otherwise. The same words, with the gain's interval, for prediction. Shown beside it: how unequal reporting would have to be
to make the whole slope false (the ratio of best to worst reporting, across the middle 90% of municipalities, whose log variance equals the slope times history's variance within departments).

## 6. What is kept where

The municipal table, predictions and temporary files stay in `~/gtm-work/municipal-history/`. Here: this rule, the scripts, tables of
scores and coefficients (rounded), development totals, and the README. No municipal or department count, share, residual or prediction.

## Amendment 1 (2026-12-26, 09:20)

What was already seen: the quick prediction models in the three versions and the associations of version "any". No shuffle, simulation or richer model.
- **Fewer repeats:** 100 shuffles and 100 simulated data sets per setting, not 200 (the planted link stays at 50). The Mac restarted in the middle of the
  run and the time left is shorter. The 97.5th percentiles are therefore rougher. No threshold or setting changes.
- **Reading the household file:** the first read stopped on place names that hold quotes, so the reader now accepts them. The household and emigrant-household
  counts must still equal the study's in each of the 266 municipalities.

## Addendum 1 (2026-12-26, 10:45): harder tests, written after the results

**Known when this was written:** every result above and the hostile review (`hostile_review.py`): reporting from 9% to 91% with a quarter of the dates wrong gives a median false gain of 1.26. Exploratory. Nothing above changes.
Scripts: `quality.py` (part 2), `stress.py` (the others). Streams: `SeedSequence([20261208, 2002, 100 + part, ...])`. Repeats: 200 unless said.

**Measures.** Gain of (h) over (b), as before. Slope: for thousands of runs, least squares of the outcome logit on the history logit within departments, each municipality once
(the published kind of model takes 5 seconds a fit). The data's slope is measured in the same way, and only like is compared with like.

**Part 1, map.** The section 5 simulation, over s = 0, 0.5, 0.75, 1, 1.25, 1.5, 2; m = 0, 10%, 25%, 40%; true link 0, 0.25, 0.5, 0.75, 1.
- A cell is **impossible** if the reporting variance (of log r) is larger than history's or the outcome's observed variance within departments: reporting would then spread the places more than they are spread.
- A possible cell **could produce the data** if the data's gain and slope both lie inside the central 95% of its runs. The map is made for the main and the one-period versions.

**Part 2, what the census says about unevenness.** By municipality, used only as totals and spreads:
- *listing*: of households that declare an emigrant, the share with at least one emigrant listed with a year. The study can count only these, so this is the part of reporting that the census shows;
- *declaring*: of households that receive remittances, the share that declare an emigrant. A stand-in for the part it does not show. It also varies for real reasons (relatives who were never in the household, or left before 2002), which overstates unevenness; households without remittances are not seen, which could go either way.
For each: the SD between municipalities within departments, on the logit scale, sampling noise removed (a binomial model with department and municipality effects), turned into a variance of log r. Three levels: **listing**; **listing + declaring** (variances added), called **census-supported**; and **double** (the SD of the second, twice).
- Dates: the most of the 2002-2007 emigrants that the 2008 jump can hold = the excess of 2008 over the mean of 2007 and 2009, over 2002-2007 plus that excess.
- Direct correction: gain and slope again after both counts are divided by the municipality's listing share.

**Part of the gain that could be error.** For each level (m = 0 and m at the bound), the true link is set so that the simulated slope equals the data's. The same places are then simulated with the same true link and even, correctly dated reporting. The part due to error is the difference between the two mean gains, over the first. Beside it: the false gain with no true link (median and 97.5th percentile). The gain "stands" at a level if the data's gain is above that percentile and at least half of it remains.

**Part 3, split halves.** Each municipality's households are split at random; history from one half, outcome from the other, 200 splits, main and one-period. A random split of the four household kinds (earlier only, later only, both, neither) needs only their counts. (b) is scored on the same half. Pass: the rule holds in at least 95% of splits. This removes links inside a household and shared sampling noise. It does **not** remove a municipality's shared reporting.
The slope with one half's history as an instrument for the other half's is given too: it is free of sampling noise.

**Part 4, do 2002 conditions add to history, or stand in for its noise?** Null: later emigration depends on true history only; conditions keep their observed relation to history. History is then measured with sampling noise, and with shared error at s = 0, the census-supported level and s = 1, with the link set so that the slope is the data's.
Extra gain = error of (h) minus error of the model with history and conditions. The 12 conditions in the simple model run 200 times, for the main and the one-period versions; the Gaussian process (e+h) runs 12 times at the census-supported level and, if time allows, 12 at s = 1. The multilevel model and boosting take too long and are not simulated. The extra gain **survives** if the data's is above the 97.5th percentile of the null (for the Gaussian process, above all runs).

**Part 5, noise in history.** (i) SIMEX on the study's own model, for history alone and for urban share with history: extra noise at 0.5, 1, 1.5 and 2 times each municipality's sampling variance, 6 draws each, a quadratic taken back to -1; every step again without each department, t with 17 degrees of freedom. (ii) The linear model within departments, history's variance cut to reliability 0.9, 0.8, 0.7, 0.6 and 0.5, with the same intervals. (i) corrects sampling noise only; (ii) shows what forgetting and dating noise would do. Urban share "holds" if the interval excludes 0.

**Part 6, concentration.** Gain by department as a range, quartiles and the number above 0; the gain without the 1, 3 and 5 departments that carry most of it. No department is named.

### Amendment 2 to the addendum (2026-12-26, 10:47)

Seen before this was written: the map, part 2, the error levels and the concentration.
- **The map was too coarse where it matters.** In the main version no possible cell without a true link gave the data, but the steps jump from s = 1.25 to 1.5, past the ceiling
  (the s whose reporting variance is all of history's). s = 1.3, 1.35 and 1.4 are added for no true link, for both versions.
- Two coding errors were fixed: the wrong-date bound first read an empty range (it gave 100%, now 12%), and the split-half table could not be summarised. No rule changed.
- "Double" turns out to be past the ceiling (impossible). It stays in the table, marked so.
