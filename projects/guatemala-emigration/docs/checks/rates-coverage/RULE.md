# Rule: do the intervals of Part 4's published rates hold the truth, with 18 departments?

Written on 2026-12-28, before any simulated interval was compared with a truth. Part 4's results were already known, so
this is **descriptive, computed after**. `docs/checks/part4-coverage/` left this question open.

## The procedure under test, step by step

From `src/part4_final.py`, `src/part4_tables.py` and `docs/prereg-part4.md` (§5, Amendment 1):

1. A logistic mixed model on the 2,278,657 cells of the 18 departments: 7 traits, 12 conditions, department and municipality effects.
2. The same model without each department in turn; one map, logit rate = a + b × logit prediction, fitted on all the held-out predictions.
3. A group's rate: the mapped prediction of every one of its cells in 2008–2017, with department and municipality effects at 0, averaged by person-years.
4. 200 resamples of 18 departments with replacement (the published draws). The model is fitted again on each; a department drawn twice counts as two. The map stays the same.
5. The interval: the 2.5 and 97.5 percentiles of the 200 rates.

The groups are the 286 shown in `reports/probabilidades/cruce_1.csv` to `cruce_8.csv`. Crossing 8 (sex by department) is reported apart, only as one average over its rows.

**Two versions of step 4.** The published fit lost its department spread and still said that it had converged. The corrected refits
(`../part4-variance/`) search that spread in every resample and hold the municipality spread. This check simulates both: "spread searched" and "spread lost in every refit" (held at 0.02).

## What counts as the truth

| Name | Meaning | Who needs it |
|---|---|---|
| **These 18 departments** | the group's true yearly rate in these departments, with the effects they were given | "how often did people like this leave, here, in 2008–2017" |
| **Departments like them** | the average of that rate over new draws of place effects, same people and same sizes (4,000 draws) | "how often in places like these" |
| **A typical place** | the rate where every place effect is 0, without the map | what `docs/results-part4.md` says that a rate describes |

Beside them, the **centre of its own estimates** (mean log rate over the datasets). An interval that holds its own centre but misses the
truth is not too short: it aims elsewhere.

## Scenarios

Cells, person-years, conditions, sizes and publication groups are real and fixed. Place effects, slopes and departures are drawn anew.
True coefficients: `../part4-replication/coefficients.csv`. SD: standard deviation on the log-odds scale.

| Arm | Department SD | Municipality SD | What else | Decides |
|---|---|---|---|---|
| `equal` | 0.59 | 0.82 | every association the same everywhere | yes |
| `low`, `high` | 0.39, 0.95 | 0.82 | the ends of the department SD's own interval | yes |
| `heavy` | 0.59 | 0.82 | place effects from a t with 3 degrees of freedom | yes |
| `alike` | 0.45 | 0.65 | slopes differ by department: education 0.45, Mayan identity 0.60 (`../part4-coverage`, `c_match`) and all 29 trait columns (`slopes.json`) | yes |
| `closest` | 0.45 | 0.65 | as `alike`, and rates by sex, age and home area depart from the model as the real ones do | yes, **the main one** |
| `same_size` | 0.59 | 0.82 | every department gets the same person-years, to see what unequal sizes do | no |
| `size_up`, `size_down` | 0.59 | 0.82 | place levels correlate +0.5 or −0.5 with size (log person-years), for departments and for municipalities inside them | no, stress |

- **Sizes are unequal in every arm but one:** the largest department has 25% of the person-years and 13 times those of the smallest. The 18 weigh like 9.6 equal ones.
- **Why ±0.5 is a stress:** in the real fit, level and size correlate −0.06 (departments) and 0.01 (municipalities). With 18 departments ±0.5 is near the edge of what that allows.
- **How `alike` was set** (`calibrate.py`, `calibration.csv`): the slope SD of each trait column is the one that gives back the real jackknife error; women keep the 0.56 that the exact fit found.
  It read no interval. The department SD comes out higher than the real one (median 0.75 to 0.80 against 0.59), so these arms are on the hard side there.

## Intervals (95%)

1. **Published procedure:** steps 1 to 5, spread searched.
2. The same with the department spread lost in every refit.
3. The refits' spread instead of their percentiles: rate × exp(± t17 × SD of the log refits × √(18/17)).
4. Departments left out one at a time (jackknife on the log rate, t17). The map is refitted without that department too.
5. As 4, with t on 8.6 degrees of freedom: 9.6 effective departments minus 1.
6. The **observed** rate, departments left out (jackknife on the log, t17). No model.
7. As 6, with t on 8.6 degrees of freedom.
8. The observed rate with its binomial error only (Wilson).
9. **Planted:** interval 1 made half as wide. It must be called too narrow.

Suited to few clusters: 3 to 7.

## Size, seeds, error

- **1,000 datasets per arm**, all arms, whatever they show. A dataset whose fit fails counts as a miss.
- Monte Carlo 95% error of one group's coverage near 95%: ±1.4 points. For an average over groups, a dataset is one draw, because the groups of a dataset move together: the error is computed that way and printed.
- Seeds: `SeedSequence([20261228, 4, arm code, dataset])`; the truth over departments like them uses datasets from 1,000,000 on.
- **Shortcut:** the 200 refits of a dataset reuse the full fit's linearisation. `prove.py` compares it with refits linearised again in every resample, on the real data and on 6 datasets of `closest`.
  If the median width of interval 1 is off by over 5%, on the real data or on the six together, nothing is read until the reason is found.

## How it will be read

**Can the simulation be believed?** All must hold in `equal`, or nothing else is read until the reason is found:
- Women against men with the model's own interval: 93.5% to 96.5% (there that model is exactly true).
- Interval 8 for these 18 departments, average over crossings 1 to 7: 94% to 96% (there only chance is left, so its answer is known).
- Interval 9 is called too narrow for its own centre.

**Coverage** is the average over the 250 groups of crossings 1 to 7. The lowest and highest group, and each crossing, are printed beside it.
- **Stands:** its Monte Carlo interval is all at 93% or more. **Near:** it crosses 93%. **Too narrow:** it is all under 93%.
- **By how much:** the number of times wider, on the log scale and around the same middle, that the interval must be to hold the truth in 95% of datasets. Median group and worst group.
- The published intervals are called **too narrow for a truth** if interval 1 is too narrow for it in `closest`. If it holds its own centre there (93% or more), the text says "aims elsewhere".
- Interval 1 is not the published run itself. Real widths, published over stand-in, go beside the verdict.

**What to tell readers, for each of the first two truths:** the narrowest interval (median upper over lower end in `closest`) among 3 to 8 that stands or is near in all six deciding arms. If none
is, the one with the best worst arm, and the README says that none keeps its promise. A stress arm in which the choice fails is named. "A typical place" gets a verdict on the published sentence, not a recommendation.

**No published number or results page is changed here.** Exact sentences for `docs/results-part4.md` go in the README.

## Known when this was written

- On the real data, the shortcut with the spread searched gives the corrected intervals by sex and age back within 7% at every end (median within 1.1%), and the published intervals with a median end
  within 4%. With the spread lost, upper ends come out 11% lower than published: the published search did not lose the spread in every resample, or not fully.
- On the real data, the observed rate lies outside the published interval in 82 of the 286 groups.
- 48 calibration datasets per setting: SDs, map, jackknife errors and size correlations. No coverage.
- **Expected, so that it can be wrong:** the percentile interval of 18 equal departments holds about 92% at best; 9.6 effective ones make it less. It should miss "a typical place" from above,
  because the map lifts the rates. The observed rate with departments left out should come nearest for "departments like them".

# Amendment 1, 2026-12-28, after all results and an independent review were read

Nothing above changes: no arm, interval, threshold, seed or verdict. All of this is exploratory, computed after.

- **Two scripts were added after the coverage was read:** `like_real.py` (are the real intervals as wide as the simulated ones?) and `map_lift.py` (how far does the map move the real rates?). They decide nothing.
- **How the result is worded.** The rule reads the verdict in `closest` (70.4% and 68.1%). Milder arms look like the data too, and the real widths are closer to theirs. So the pages say "about 70% to 80%", with the lower figure of `heavy` beside it.
- **The widths needed are given for all six arms,** not for two.
- **t with 8.6 degrees of freedom** was fixed above, but it was chosen among the eight intervals by the coverage in these arms, and `heavy` alone made the choice. It is called cautious, and its failure in `heavy` (83.9%) is stated wherever it is recommended.
- **"No published number or results page is changed here" ends:** the coordinator of the study asked for the pages to be changed after the review. No point rate changes. The new intervals stand beside the published ones.
- **`real_intervals.csv` leaves out the observed rate with departments left out,** for privacy.

# Amendment 2, 2026-12-30, after all results

- **How the result is worded.** The pages now give the exact ends, 68% to 82%, in place of "about 70% to 80%" (Amendment 1), because the rounding hid the lower one. No verdict changes.
