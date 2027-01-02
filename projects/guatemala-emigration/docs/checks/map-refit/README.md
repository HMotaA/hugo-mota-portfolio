# Do intervals that refit the recalibration map in every resample hold the truth? (2026-12-29)

**Descriptive, computed after.** The rule (`RULE.md`) was committed before any interval of this kind was made here, but after the earlier check (`../rates-coverage/`) and an outside simulation had been read.
The public copy of the rule was made on 2026-12-29; the public history was condensed, so it cannot show that order ([why](../../../CHANGELOG.md#2026-12-27-about-this-days-history)).

## Verdict

**Refitting the map helps a lot, but it does not fix the intervals.** Neither version is good enough under the rule. **The cautious interval stays the one to quote**; no published interval or rate changes.

- **R1, percentiles:** holds the true rate of these 18 departments 87.1% to 93.5% of the time. For departments like them, 86.1% to 93.1% in five settings and **73.6% in `heavy`**, where a few places are extreme.
- **R2, the refits' spread with t:** 94.0% to 97.6% for these 18. For departments like them, 91.8% to 97.9% in five settings and **74.8% in `heavy`**. On average it is too narrow for them in `closest` and `heavy`. In four settings (`high`, `alike`, `closest`, `heavy`) more than 1 group in 10 is held less than 90% of the time, for one truth or the other.
- **The cautious interval:** 97.7% to 99.0%, and 97.4% to 99.2% in five settings. In `heavy`, **84.7%**. So it is not good enough in all six either. The rule picks it because it passes in the other five and is the best in `heavy`.
- **The fixed map is the main reason why the published intervals are too narrow.** This check measures it: with the same refits, giving each its own map raises coverage by 11 to 30 points, more than half of what was missing in every setting.
- **The outside simulation is not confirmed.** It gave 97.7% to 98.7% for R1 and departments like them; here R1 gives 86.1% to 93.1% without `heavy`. The reason for the difference was not looked for.

**Later (2026-12-30):** three more intervals were tried (`../rates-intervals/`). None passes its rule, and the cautious interval stays. With a few extreme places the average rate lies above its upper end about 15% of the time.

## Coverage

Percent of 1,000 new simulated datasets per setting in which the interval holds the truth, averaged over the 250 groups of crossings 1 to 7. Monte Carlo 95% error: at most ±2.5 points (`coverage.csv`).

**The rate in these 18 departments**

| Interval | `equal` | `low` | `high` | `heavy` | `alike` | `closest` |
|---|---|---|---|---|---|---|
| **R1**, map refitted, percentile | 93.3 | 93.1 | 91.5 | 93.5 | 89.2 | 87.1 |
| **R2**, map refitted, spread | 97.6 | 97.4 | 96.9 | 97.4 | 96.0 | 94.0 |
| Published procedure (map fixed) | 81.6 | 81.7 | 77.3 | 71.8 | 73.6 | 70.4 |
| **Cautious interval** | 99.0 | 98.5 | 98.9 | 98.7 | 98.5 | 97.7 |
| *Planted: R1 half as wide* | 67.2 | 68.4 | 63.3 | 66.8 | 58.0 | 56.4 |

**The average rate in departments like them**

| Interval | `equal` | `low` | `high` | `heavy` | `alike` | `closest` |
|---|---|---|---|---|---|---|
| **R1**, map refitted, percentile | 92.0 | 93.1 | 90.0 | 73.6 | 87.5 | 86.1 |
| **R2**, map refitted, spread | 96.7 | 97.9 | 94.9 | 74.8 | 92.8 | 91.8 |
| Published procedure (map fixed) | 77.0 | 78.2 | 74.3 | 43.8 | 70.7 | 67.8 |
| **Cautious interval** | 99.0 | 99.2 | 98.9 | 84.7 | 97.8 | 97.4 |
| *Planted: R1 half as wide* | 61.3 | 63.1 | 59.3 | 44.5 | 55.4 | 54.1 |

**Percent of groups held less than 90% of the time** (the rule allows 10; departments like them)

| Interval | `equal` | `low` | `high` | `heavy` | `alike` | `closest` |
|---|---|---|---|---|---|---|
| **R1**, map refitted, percentile | 26.4 | 18.0 | 41.6 | 100.0 | 52.0 | 48.0 |
| **R2**, map refitted, spread | 0.0 | 0.0 | 0.0 | 89.6 | 10.0 | 17.6 |
| **Cautious interval** | 0.0 | 0.0 | 0.0 | 56.8 | 0.0 | 2.4 |

- **Settings:** as in `../rates-coverage/`. `equal`, associations the same everywhere; `low` and `high`, department SD (standard deviation) 0.39 and 0.95; `heavy`, a few extreme places; `alike`, slopes that differ by department; `closest`, also rates that depart from the model as the real ones do.
- **What the cautious interval costs:** in `closest` its upper end is 10.7 times its lower end in the median group; R2's is 5.5 times, R1's 4.5 and the published procedure's 2.6.
- **An average hides groups.** In `heavy` the worst group is held 45.9% of the time by the cautious interval, 41.8% by R2 and 49.9% by R1. In `closest`, for departments like them, the worst group is held 64.5% of the time by the cautious interval, 40.5% by R2 and 12.6% by R1.
- **`heavy` is a warning, not a measured number:** a few extreme places drive its truth.
- **Crossing 8, sex by department, one average over its rows** (added 2026-12-31): the cautious interval holds the truth 79.9% to 89.9% of the time for these 18 departments, too narrow in all six settings. For departments like them, 97.9% to 98.7% in five and 88.5% in `heavy`. The other versions hold these 18 less often still. The published rates set the department's own effect to 0.
- **Above 97.5%** the rule calls an interval wider than it needs to be: safe, not exact (added 2026-12-31). That is the cautious interval in most settings.

## The real cells

Run once, after the simulation. 250 groups, without the crossing by department (`real_widths.csv`, `real_intervals.csv`).

| Interval | Upper over lower end, median | Width over the published one, median (log scale) | Observed rate inside |
|---|---|---|---|
| Published (R) | 2.52 | 1.00 | 72.0% |
| Published procedure, this check | 2.43 | 0.96 | 68.0% |
| R1, map refitted, percentile | 2.33 | 0.93 | 66.4% |
| R2, map refitted, spread | 2.67 | 1.06 | 86.0% |
| Cautious interval | 3.27 | 1.31 | 91.6% |

**On the real data, R1 is no wider than the published interval.** The gain seen in the simulations does not show here. Groups overlap, so the last column is one draw, not 250.

% a year, by sex and age:

| Group | Corrected model rate | Published | R1 | R2 | Cautious |
|---|---|---|---|---|---|
| Men 15–19 | 0.37 | 0.31–0.60 | 0.21–0.55 | 0.20–0.68 | 0.21–0.63 |
| Men 20–24 | 0.38 | 0.33–0.65 | 0.21–0.56 | 0.21–0.68 | 0.23–0.63 |
| Men 30–34 | 0.28 | 0.25–0.53 | 0.18–0.42 | 0.17–0.46 | 0.17–0.47 |
| Men 45–49 | 0.13 | 0.11–0.26 | 0.11–0.21 | 0.09–0.20 | 0.08–0.23 |
| Women 15–19 | 0.10 | 0.08–0.21 | 0.09–0.16 | 0.07–0.15 | 0.06–0.18 |
| Women 20–24 | 0.11 | 0.09–0.24 | 0.09–0.17 | 0.08–0.16 | 0.06–0.19 |
| Women 30–34 | 0.09 | 0.07–0.20 | 0.08–0.14 | 0.06–0.13 | 0.05–0.16 |

## Can it be believed?

- **The three conditions set beforehand hold** (`equal`): women against men with the model's own interval 95.4% (asked: from 93.5 to 96.5); the planted interval is called too narrow; the published procedure gives 81.6% and 77.0%, against 81.2% and 75.9% in the earlier check, on other datasets.
- **The shortcut equals the full refit** (`proof.csv`). Every resample and every held-out fit inside it was linearised again until it settled. Median log width, shortcut over full: 1.000 on six made-up datasets together (0.994 to 1.000 one by one) and 1.004 on the real cells. Single groups: 0.96 to 1.04, and 0.97 to 1.14 on the real cells.
- **Counted again by other code** (`recount.py`): R1 and R2 agree to the rounding; a truth made three times too high drops R1 to 23.4%.
- **Known answers** (`tests/test_map_refit.py`): the map of a resample equals statsmodels' fit on cells repeated once per draw; counting copies once gives another map; all departments once gives the published steps back.
- **No fit failed and no warning was raised** in the 6,000 datasets or on the real cells. The department spread stopped at the low end of its grid (0.05) in 0.9% to 19.5% of the fits: it is estimated as almost nothing there. High end: at most 0.2%.

The planted errors and the comparisons between two codes on this page were printed by the scripts, not saved in a table.

## Limits, and what was not done

- **Penalised quasi-likelihood in Python, not R.** No fit of this kind was made in R.
- **A resample holds about 11.6 distinct departments.** Its maps are flatter than the full one (median slope 0.74 to 0.89 against 0.82 to 0.94), so the refits do not centre exactly on the point (45% to 47% lie under it).
- **Not tried:** leaving out one copy of a repeated department (its twin would leak), more than 200 resamples, bias-corrected percentiles, a wider t for R2. Choosing one now, after these results, would need a new rule and new datasets.
- **"Departments like them"** assumes that the 18 are a fair draw of such departments. They are not a random sample.
- Not simulated: neighbouring departments alike, a missing condition, departures that households did not list.
- The first start of the run was stopped after 80 datasets because it used too much memory. The code was changed to use less; the first 3 datasets gave the same numbers, and the 80 were kept. No coverage had been read.

## Proposed for the pages (the second was applied on 2026-12-30, the first was not)

`docs/results-part4.md`, section 3, after the note on narrow intervals:

> Refitting the recalibration map in every resample was tried too (`docs/checks/map-refit/`, computed after). It helps, but it is not enough: for departments like these it held the true rate 86% to 98% of the time in five of six settings and 74% to 75% in the sixth, depending on how the interval is made. The cautious interval stays the one to use.

`docs/checks/rates-coverage/README.md`: "The main reason is probably the map" can become "The main reason is the map (`../map-refit/`)", and the outside figure of 98% to 99% should carry a note that this check did not confirm it.

## Files and method

**Method:** parametric simulation on the real cells; binomial logit with department and municipality random intercepts, fitted by penalised quasi-likelihood (PQL) with REML for the variances; cluster bootstrap of departments, 200 resamples; inside each, a
leave-one-department-out logistic recalibration map with all copies of a department left out together; percentile intervals, and log-scale intervals from the bootstrap SD with t on 17 degrees of freedom; delete-one-department jackknife with t on 8.6 for comparison.
6,000 datasets with 200 refits and 2,325 held-out fits each, about 3 hours and 20 minutes with 4 to 5 processes. Datasets 100,000 to 100,999 of `SeedSequence([20261228, 4, setting code, dataset])`.

`nested.py` (the refits and their maps), `prove.py`, `count.py`, `recount.py`; `proof.csv`, `coverage.csv`, `checks.csv`, `choice.csv`, `real_widths.csv`, `real_intervals.csv`.
To repeat, from the project root, with the `cells.npz` and the scratch folder of `../rates-coverage/`: `prove.py <cells> <scratch> 4 made`, `count.py arm <cells> <scratch> <earlier> <setting> 1000 4` for each setting,
`count.py summary`, `recount.py`, `prove.py ... real`, `count.py real <cells>`.
