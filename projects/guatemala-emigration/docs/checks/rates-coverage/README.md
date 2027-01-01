# Do the 95% intervals of Part 4's published rates hold the truth, with 18 departments? (2026-12-28)

**Descriptive, computed after.** Part 4's results were already known. The rule was committed before any simulated interval was compared with a truth
(`RULE.md`, first version; public copy made on 2026-12-28; the public history was condensed, so it cannot show that order, [why](../../../CHANGELOG.md#2026-12-27-about-this-days-history)). `docs/checks/part4-coverage/` had left this question open.

## Verdict

**The published intervals are too narrow.** In made-up data with known answers, an interval made the published way holds a group's true rate about **68% to 82%** of the time, not 95%.

| Percent of intervals that hold the truth | Five arms, lowest to highest | `heavy`, a few extreme places |
|---|---|---|
| The rate in these 18 departments | 70.4 to 82.0 | 72.0 |
| The average rate in departments like them | 68.1 to 78.9 | **42.8** |

- **The real data agree.** The observed rate is outside the published interval in 70 of the 250 groups that are not single departments (28%). The groups overlap, so this is one draw, not 250.
- **They are short, not only aimed elsewhere.** They hold even the centre of their own estimates only 57.6% to 81.2% of the time in the six arms.
- **How much wider they would have to be depends on the arm.** In the median group, on the log scale: 1.25 (`low`), 1.30, 1.49, 1.83, 1.83 and 2.52 times (`heavy`) for these departments; 1.52, 1.64, 1.96, 2.22, 2.22 and 3.68 for departments like them.
  In the worst group, 4.4 to 7.9 times for these departments and 4.4 to 10.6 times for departments like them, over the same six arms (added 2026-12-31).
- **The main reason is the map, which stays fixed in every refit** (`../map-refit/`). This check did not measure that. An independent review did, with a simpler model of its own: 70% to 75% with the map fixed, 98% to 99% with the map fitted
  again in each resample (departments like them). It is exploratory, had no rule, and its code is not in this repository. `../map-refit/` did not confirm the 98% to 99%: it got 74% to 93%.
- **A published rate is not the rate of a typical place.** On the real data (corrected fit) the map multiplies the rates by 1.13 in total and by 0.93 to 2.5 in single groups, 1.01 to 1.04 for men aged 15 to 29 (`map_lift.csv`).
  In the simulation the published interval holds a typical place's rate in 14.7% to 24.1% of cases, over the six arms (added 2026-12-31).

**What readers should be told**

1. **What the census recorded in these 18 departments: read the observed rate.** It counts only people whom a household listed and who were still abroad in 2018, so it is not the full rate of leaving.
   With its chance error only, it held the truth 95.1% to 95.4% of the time here, but that is true by construction: departures were drawn one by one. Real ones cluster in homes, which makes the variance up to 1.30 times as large by sex and age (the review's count).
2. **What to expect in departments like them: the cautious interval.** Same model, each department left out in turn, the map refitted each time, and t with 8.6 degrees of freedom. It held the average rate 97.2% to 98.9% of the time in five arms
   and **83.9% in `heavy`**, so **no interval keeps its promise everywhere**. In its worst single group it held it 44.2% of the time in `heavy` and 64.8% in `closest`.
   - **Cautious, not exact.** 8.6 is the effective number of departments minus 1. The rule fixed it before any coverage was read, but it was chosen among eight intervals by these simulations, and only because of `heavy`. In the other five arms t with 17 degrees of freedom already holds 96.2% to 98.5%.
   - **Not simply wider.** On the real data it is 1.3 times as wide in the median group (log scale), but its upper end is lower than the published one in 157 of the 250 groups.
   - **The real ones were computed after the results had been seen.** No point rate changes.
3. **The pattern by sex and age is not what this check tests.** It says how sure the level of each rate is.

**Later (2026-12-30):** three more intervals were tried (`../rates-intervals/`). None passes its rule, and the cautious interval stays. With a few extreme places the average rate lies above its upper end about 15% of the time.

## Coverage

Percent of 1,000 simulated datasets per arm in which the interval holds the truth, averaged over the 250 groups of crossings 1 to 7. Monte Carlo 95% error of these averages: at most ±2.2 points (`coverage.csv`).

**The rate in these 18 departments**

| Interval | `equal` | `low` | `high` | `heavy` | `alike` | `closest` |
|---|---|---|---|---|---|---|
| **Published procedure** (200 refits, percentiles) | 81.2 | 82.0 | 76.9 | 72.0 | 73.8 | **70.4** |
| Same, department spread lost in every refit | 76.7 | 80.0 | 66.8 | 69.0 | 67.7 | 64.9 |
| Refits' spread, t17 | 88.3 | 89.5 | 84.5 | 79.3 | 82.3 | 80.0 |
| Model, departments left out, t17 | 98.3 | 98.0 | 98.5 | 98.2 | 97.9 | 96.8 |
| Model, departments left out, t8.6 | 98.8 | 98.5 | 99.0 | 98.7 | 98.5 | 97.6 |
| Observed rate, departments left out, t17 | 100.0 | 99.9 | 100.0 | 100.0 | 100.0 | 100.0 |
| **Observed rate, chance only** | 95.1 | 95.1 | 95.2 | 95.4 | 95.3 | **95.2** |
| *Planted: published procedure, half as wide* | 55.9 | 56.9 | 51.3 | 48.5 | 47.3 | 44.1 |

**The average rate in departments like them**

| Interval | `equal` | `low` | `high` | `heavy` | `alike` | `closest` |
|---|---|---|---|---|---|---|
| **Published procedure** (200 refits, percentiles) | 75.9 | 78.9 | 71.4 | 42.8 | 70.1 | **68.1** |
| Same, department spread lost in every refit | 71.5 | 77.0 | 64.0 | 44.4 | 65.6 | 64.0 |
| Refits' spread, t17 | 82.6 | 85.6 | 76.6 | 44.5 | 75.0 | 73.3 |
| Model, departments left out, t17 | 98.5 | 98.3 | 98.1 | 81.1 | 96.7 | 96.2 |
| **Model, departments left out, t8.6** | 98.9 | 98.9 | 98.7 | 83.9 | 97.7 | **97.2** |
| Observed rate, departments left out, t17 | 95.7 | 97.7 | 90.7 | 77.6 | 91.8 | 91.5 |
| Observed rate, departments left out, t8.6 | 96.4 | 98.1 | 92.2 | 80.4 | 93.2 | 93.0 |
| Observed rate, chance only | 16.5 | 22.4 | 10.0 | 3.5 | 9.7 | 10.2 |

- **Arms:** `equal`, associations the same everywhere; `low` and `high`, department SD (standard deviation) 0.39 and 0.95; `heavy`, a few extreme places; `alike`, slopes that differ by department; `closest`, also rates by sex, age and home area that depart from the model as the real ones do.
- **These are averages over groups.** For departments like them, the cautious interval falls to 44.2% in its worst group in `heavy`, and to 64.8% in `closest`, where the model itself is wrong for some groups. `coverage.csv` has each crossing, lowest and highest group, and the side of the misses.
- **Mostly the interval sits too high:** in `closest` the truth is below it in 27.7% of cases and above it in 1.8% (these departments). The exception is `heavy` for departments like them, where it sits too low: the truth is above it in 45.2% and below it in 12.0%.
- **By table (`closest`, these departments):** 74.5% by sex and age, 65.2% by area and identity, 88.0% by year.
- **Sex by department (crossing 8), one average over its rows:** 44.9%. The published rates set the department's own effect to 0, so they should not be read as the rate of a department.

**Unequal sizes and effects tied to size (stress, do not decide)**

| Published procedure | These departments | Departments like them |
|---|---|---|
| Every department the same size (`same_size`) | 81.2 | 79.0 |
| Real sizes (`equal`) | 81.2 | 75.9 |
| Fewer leave where more people live, correlation −0.5 (`size_down`) | 90.5 | 86.3 |
| More leave where more people live, +0.5 (`size_up`) | 59.2 | 55.9 |

Unequal sizes explain little; a link between size and level matters a lot. In the real fit that link is near zero (−0.06 for departments, 0.01 for municipalities), but 18 departments cannot rule out ±0.5. The observed rate and the cautious interval hold in the three arms, each for its own truth.

## Can it be believed?

- **The gate set beforehand passed** (`equal`): women against men with the model's own interval covers 95.3%, inside the limits of 93.5% and 96.5%; the observed rate with chance only 95.1% (asked: from 94 to 96); the planted half-wide interval was called too narrow (47.3% for its own centre).
- **A known answer outside the model** (`tests/test_rates_coverage.py`): with 18 equal normal departments, theory gives 95% for leaving out with t17 and about 91.5% for percentiles of 200 resamples. The counting code gives both. So percentiles alone cost about 3.5 points; the rest was not split by cause.
- **The full refit was too slow, so a shortcut was used.** The published fit takes about 40 seconds in R, times 200 refits, times 9,000 datasets. Here the 200 refits reuse the full fit's linearisation, and a resample only counts departments.
  Against refits linearised again in every resample (`proof.csv`), the median width is 1.006 times on the real data and 0.934 to 1.004 on 6 made-up datasets (median 0.998). Single groups differ by more: 0.83 to 1.35 times.
- **Against R on the real data:** the corrected intervals by sex and age come back within 7% at every end.
- **It is a stand-in for the published run, not the run itself.** The published search probably lost the department spread in some resamples and not in others. The published intervals are 1.04 times as wide as the stand-in's in the median group. The mildest arm asks for 1.25 times.
- **Counted twice** (`recount.py`): coverage recomputed by other code agrees to the rounding in 8 arms (not `same_size`); a truth moved on purpose drops it from 98.5% to 18.1%.
- **No fit failed** in the 9,000 datasets. Before any coverage was read, two faults of the new code were found and fixed: a starting point that made some fits break, and a map search that ran away.

The planted errors and the comparisons between two codes on this page were printed by the scripts, not saved in a table.

## Limits, and what was not done

- **The arms are harsher than the data in one way** (`like_real.py`, exploratory, computed after). The model's interval with departments left out has the width of the real one, or less, in 0.2% of the datasets of `closest`, 8.6% of `equal` and 36.2% of `low`.
  So the low end of 68% to 82% may be too severe; `low` gives 82.0% and 78.9%, still too narrow. In the fifth of the datasets of `closest` closest to the real width, the published procedure holds 70.2% and 69.3%, and the recommended one 93.8% for departments like them.
- **`heavy` has a truth that is hard to pin down.** A few extreme places drive the average: its simulation error is 3.2% in the median group and up to 25%. Read its second table as a warning, not as a measured number.
- **"Departments like them"** assumes that the 18 are a fair draw of such departments. They are not a random sample.
- **Not simulated:** neighbouring departments alike, a missing condition, departures that households did not list, a map chosen among several, and the choice between the two published maps (+58% with the pre-registered one). Most of these would probably lower coverage further.
- **The simulator of `../part4-coverage/` was reused where it is sound:** cells, true coefficients, fitter, and the arm that looks like the data. It was not enough for rates: there only women's slope differs by department, no trait
  interacts with another, and nothing goes with size. Those were added. Its fitter also needed a better starting point.
- **No exact refit in R on made-up data.** The published search is unstable, so its behaviour there is unknown.
- **An interval that refits the map in each resample** was not tried here. It was tried later, also on the real cells (`../map-refit/`).
- No published rate or interval was changed; the cautious intervals stand beside them.

## What changed on the pages (2026-12-28)

`docs/results-part4.md`: the note on narrow intervals and the cautious column in section 3, what the map does to a "typical place" (sections 3 and 8), and one bullet in section 4. Also the model card, the audit card, and the checks `part4-coverage` and `part4-variance`.
A first draft of the sentences gave ratios of 1.5 to 2.3 between a published rate and a typical place's. That was the simulated ratio to a known truth, not the real one, and it was dropped after the review.

## Real intervals, some groups

% a year. Published columns as in `reports/probabilidades/cruce_1.csv`. All 250 groups: `real_intervals.csv`, without the crossing by department. The observed rate with departments left out is not given for the real data.

| Group | Observed (chance only) | Published model rate (interval) | Corrected model rate (cautious interval) |
|---|---|---|---|
| Men 15–19 | 0.45 (0.44–0.45) | 0.37 (0.31–0.60) | 0.37 (0.21–0.63) |
| Men 20–24 | 0.45 (0.44–0.46) | 0.38 (0.33–0.65) | 0.38 (0.23–0.63) |
| Men 30–34 | 0.31 (0.30–0.32) | 0.28 (0.25–0.53) | 0.28 (0.17–0.47) |
| Men 45–49 | 0.13 (0.13–0.14) | 0.13 (0.11–0.26) | 0.13 (0.08–0.23) |
| Women 15–19 | 0.09 (0.08–0.09) | 0.10 (0.08–0.21) | 0.10 (0.06–0.18) |
| Women 20–24 | 0.12 (0.12–0.12) | 0.11 (0.09–0.24) | 0.11 (0.06–0.19) |
| Women 30–34 | 0.08 (0.07–0.08) | 0.09 (0.07–0.20) | 0.09 (0.05–0.16) |

## Files and method

**Method:** parametric simulation on the real cells; a binomial logit with department and municipality random intercepts, fitted by penalised quasi-likelihood (PQL) with REML for the variances; a leave-one-department-out logistic recalibration map;
percentile cluster bootstrap with 200 resamples; delete-one-department jackknife on the log rate, t with 17 and with 8.6 degrees of freedom (effective number of clusters minus 1); Wilson interval.
9,000 datasets, 200 refits by two procedures each, 98 minutes with 7 processes.
Seeds: `SeedSequence([20261228, 4, arm code, dataset])`.

`engine.py` (the published steps), `simulate.py`, `calibrate.py`, `prove.py`, `cover.py`, `read.py`, `recount.py`, `like_real.py`, `map_lift.py`; `coverage.csv`, `checks.csv`, `calibration.csv`, `slopes.json`, `proof.csv`, `like_real.csv`, `map_lift.csv`, `real_intervals.csv`.
To repeat, from the project root: `docs/checks/fit-audit/part4.py load <folder>` makes `cells.npz` from the 2018 microdata (not in this repository); then `calibrate.py`, `prove.py`,
`cover.py arm <cells> <scratch> <arm> 1000 7` for each arm, `cover.py summary`, `cover.py real`, `recount.py`, `like_real.py` and `map_lift.py`.
