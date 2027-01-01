# Can an interval hold the average rate in departments like these, in all six settings? (2026-12-30)

**Descriptive, computed after.** The rule (`RULE.md`) was committed, on the author's computer, before any of these intervals was made, but after `../rates-coverage/` and `../map-refit/` had been read. The public history was condensed, so it cannot show that order ([why](../../../CHANGELOG.md#2026-12-27-about-this-days-history)).

## Verdict

**None of the three methods tried passes. The cautious interval stays the one to quote.** No published interval or rate changes.

- **It is not shown to be impossible.** The shortest margins that could work, chosen with the answer in hand, are shorter than the cautious interval in four of six settings and longer in two. So room exists in principle; the failure is of these three methods.
- **T3, told the shape of the tail, holds everywhere, but it is wider.** In `heavy` it holds the average rate 97.1% of the time, against 85.3% for the cautious interval. On the log scale it is 5% to 14% wider in the other five settings, and 20% on the real cells. The rule stops it for that.
  It uses the very tail that `heavy` was made with. It shows what knowing the tail is worth; it is not a method for a tail that nobody knows.
- **TL, which learns the tail from the 266 municipalities, fails.** In five settings it is about 6% narrower than the cautious interval and holds 96.5% to 98.8%; in `heavy` and on the real cells it is as wide (1.01 times). In `heavy` it is too narrow by the rule's words (corrected 2026-12-31: this said that it comes near): it holds 91.5% (90.3–92.7), Monte Carlo error in brackets, and 26.4% of the groups are held less than 90% of the time. The bars are 93% and 10%.
- **B, the studentised bootstrap, does worst:** 65.7% in `heavy` and 82.5% to 89.3% in the others. It was expected to do better than map-refit's two intervals there, and did not.
- **The real data do not say whether they are like `heavy`** (exploratory, computed after; corrected 2026-12-30). The tail learned from the real municipalities is a t with 5 degrees of freedom. Exactly 5 is learned in 7.8% of the datasets of `heavy`, 8.9% of `closest` and 24.9% of `rare`, so it does not tell them apart. It speaks against effects that are normal and alike everywhere (1.3% to 1.9%). This page first counted 5 or fewer, which is mostly 3 and 4 in `heavy`, and read it as a sign of `heavy`.

**What readers should be told:** the cautious interval is for departments like these without extreme places. If a few places are extreme, the average rate can lie above its upper end: about 15% of the time in `heavy`, and almost never below its lower end (0.1%).

## Coverage

Percent of new simulated datasets in which the interval holds the truth, averaged over the 250 groups of crossings 1 to 7. 1,000 datasets per setting; 400 for B, R1 and R2 (`coverage.csv`). Monte Carlo 95% error: at most ±1.6 points for the rows of 1,000 (planted: ±2.3), ±3.5 for those of 400.

**The average rate in departments like them**

| Interval | `equal` | `low` | `high` | `heavy` | `alike` | `closest` | `rare` |
|---|---|---|---|---|---|---|---|
| **TL**, learned tail | 98.8 | 98.6 | 98.2 | 91.5 | 97.2 | 96.5 | 97.9 |
| **T3**, assumed tail | 99.3 | 99.1 | 99.1 | 97.1 | 98.2 | 97.3 | 99.4 |
| **B**, studentised bootstrap | 88.2 | 89.3 | 87.2 | 65.7 | 84.5 | 82.5 | 84.3 |
| **Cautious interval** | 99.1 | 99.0 | 98.7 | 85.3 | 97.8 | 97.3 | 98.0 |
| Departments left out, t17 | 98.6 | 98.5 | 98.0 | 82.7 | 97.0 | 96.4 | 97.2 |
| R1, map refitted, percentile | 91.6 | 92.6 | 88.8 | 75.4 | 87.0 | 85.8 | 89.1 |
| R2, map refitted, spread | 96.5 | 97.3 | 93.8 | 75.7 | 92.5 | 91.4 | 93.5 |
| *Planted: cautious, half as wide* | 86.3 | 86.3 | 84.5 | 57.3 | 79.9 | 77.9 | 82.3 |

**The rate in these 18 departments**

| Interval | `equal` | `low` | `high` | `heavy` | `alike` | `closest` | `rare` |
|---|---|---|---|---|---|---|---|
| **TL**, learned tail | 98.6 | 97.9 | 98.6 | 98.7 | 97.9 | 97.0 | 98.3 |
| **T3**, assumed tail | 98.8 | 98.2 | 98.6 | 98.8 | 98.0 | 97.1 | 98.4 |
| **B**, studentised bootstrap | 94.8 | 94.0 | 94.7 | 93.8 | 93.8 | 91.5 | 94.4 |
| **Cautious interval** | 99.0 | 98.4 | 99.0 | 98.8 | 98.5 | 97.7 | 98.7 |
| *Planted: cautious, half as wide* | 90.9 | 89.8 | 90.0 | 89.7 | 86.3 | 84.0 | 89.6 |

**Percent of groups held less than 90% of the time** (the rule allows 10; departments like them)

| Interval | `equal` | `low` | `high` | `heavy` | `alike` | `closest` | `rare` |
|---|---|---|---|---|---|---|---|
| **TL**, learned tail | 0.0 | 0.0 | 0.0 | 26.4 | 0.4 | 3.6 | 0.0 |
| **T3**, assumed tail | 0.0 | 0.0 | 0.0 | 0.0 | 0.4 | 3.6 | 0.0 |
| **B**, studentised bootstrap | 87.2 | 57.6 | 96.0 | 100.0 | 100.0 | 100.0 | 99.6 |
| **Cautious interval** | 0.0 | 0.0 | 0.0 | 54.0 | 0.0 | 2.8 | 0.0 |

**Width over the cautious interval's** (log scale, median; the rule allows 1.00 in the five settings without `heavy`)

| Interval | `equal` | `low` | `high` | `heavy` | `alike` | `closest` | `rare` |
|---|---|---|---|---|---|---|---|
| **TL**, learned tail | 0.935 | 0.936 | 0.937 | 1.009 | 0.939 | 0.938 | 0.954 |
| **T3**, assumed tail | 1.104 | 1.140 | 1.077 | 1.070 | 1.057 | 1.051 | 1.080 |
| **B**, studentised bootstrap | 0.657 | 0.661 | 0.655 | 0.720 | 0.713 | 0.715 | 0.684 |

- **Settings:** the six of `../rates-coverage/`. `rare` is new and does not decide: 1 place in 50 gets +2.5 on the log-odds. The cautious interval holds there too (98.0%).
- **Averages hide groups.** The cautious interval's worst group is in `heavy`, 43.1% (departments like them). In `closest`, the worst group is held 56.9% of the time by TL and T3 and 63.7% by the cautious interval, because there the model itself is wrong for some groups.

## Is it possible at all?

1. **Best fixed margins** (`bound_margins.csv`). For each group, the shortest margins around the point that hold the average rate 95% of the time in each of the six settings. They are fitted to the truth, so no real method has them.
   Over the cautious interval's mean log width, in the median group: 1.02 in `equal`, 1.35 in `low`, 0.72 in `high`, 0.83 in `heavy`, 0.78 in `alike`, 0.76 in `closest`.
   So one set of margins for all settings cannot be narrower where departments differ little. A method has to widen when departments differ more, as the jackknife ones do.
2. **What no data can tell apart** (`bound_unseen.csv`). `heavy` and its copy without the extreme places give the same data whenever none is drawn. For that reason alone, any 95% interval for both averages must have, in at least 80% to 88% of those datasets and in the median group, an upper end at least 1.27 to 1.43 times its lower end; in the most exposed group, 5.1 to 6.1 times.
   The cautious interval's is 5.9 times in `heavy`. The bound is far under it in the median group, so it does not prove that no method can work.

## Why these three

In `heavy` the average is raised by places so extreme that a draw of 18 departments seldom holds one. The rate then comes out low and the departments look alike, so the interval is low and short at once. A method needs either to learn that link (B) or to bring in the places not seen (T3, TL).
`RULE.md` says why these were not tried: wild cluster bootstrap, fractional weights, a wider t, skew corrections and BCa, conformal by department (infinite with 18 departments at 95%), and width calibrated by leaving one department out.

**Why B fails** was not looked into further. Its pivots are short: a resample holds about 11.6 distinct departments, and its own error may be too large for that reason. This is a guess.

## The real cells

Run once, after the simulation: 250 groups, no crossing by department (`real_widths.csv`, `real_intervals.csv`).

| Interval | Upper over lower end, median | Width over the cautious one, median (log scale) | Observed rate inside |
|---|---|---|---|
| Cautious interval | 3.27 | 1.00 | 91.6% |
| TL, learned tail | 3.33 | 1.01 | 89.2% |
| T3, assumed tail | 4.12 | 1.20 | 89.2% |
| B, studentised bootstrap | 2.05 | 0.61 | 79.2% |
| Published (R) | 2.52 | 0.76 | 72.0% |

T3's upper end is 1.32 times the cautious one in the median group. For men aged 20–24 the two are 0.66% and 0.63% a year. Groups overlap, so the last column is one draw, not 250.

## Can it be believed?

- **The planted interval is called too narrow** in `equal` for both truths (86.3% and 90.9%), as asked.
- **The truth is now an integral**, not 4,000 draws. The two agree: no more than 2.4% of the groups are over two errors apart, `heavy` aside (6.4%; `truth.csv`). Against the old truth, `heavy` gives the same reading: TL 91.6%, T3 97.1%, cautious 85.6%.
- **The earlier check comes back.** The cautious interval held 84.7% in `heavy` there and 85.3% here, on other datasets. On the real cells its ends are the same numbers.
- **B's shortcut** (`proof.csv`): against every rate computed in full, the median group's interval has the same width within 1% in each of 6 datasets. One group in `heavy` is 1.50 times as wide. B misses its bars by far more than that.
- **Counted again by other code** (`recount.py`): 42 averages agree to the rounding. A truth made five times too low drops TL to 13.0%.
- **No fit failed, no resample was lost and no warning was raised** in the 7,000 fresh datasets or on the real cells.

The planted errors and the comparisons between two codes on this page were printed by the scripts, not saved in a table.

## Limits, and what was not done

- **T3 is wider partly because the cautious interval is wider than it needs to be.** A shorter base with T3's tail might pass. Choosing it now, after these results, would need a new rule and new datasets.
- **The width bar is a choice.** Someone who fears extreme places more than width could prefer T3's upper end. The rule does not recommend it.
- `heavy` is one shape of extreme place, a t with 3 degrees of freedom; `rare` is another. A heavier tail was not simulated.
- "Departments like them" assumes that the 18 are a fair draw of such departments. They are not a random sample.
- Not simulated: neighbouring departments alike, a missing condition, departures that households did not list. Penalised quasi-likelihood in Python, not R.

## Files and method

**Method:** parametric simulation on the real cells; binomial logit with department and municipality random intercepts, fitted by penalised quasi-likelihood (PQL) with REML for the variances; leave-one-department-out logistic recalibration map.
**B:** cluster bootstrap-t on the log rate, 200 resamples, map refitted in each, studentised by a delete-one-department jackknife inside each resample. **T3, TL:** delete-one-department jackknife with t on 17 degrees of freedom, the upper end raised by the ratio of the average rate under t and under normal random effects (numerical integration by FFT convolution);
for TL the degrees of freedom come from a likelihood of the predicted municipality effects over a grid, heaviest within 1.92 log-likelihood units of the best. Bounds: exhaustive search of fixed margins; a truncated copy of `heavy`.

7,000 datasets, 2,800 of them with the bootstrap; about 2 hours with 5 processes. Fresh datasets from 300,000 of `SeedSequence([20261228, 4, setting code, dataset])`; development ones, 100 per setting from 200,000, are not quoted.

`tails.py` (integrals, tails, bound 1), `student.py` (B), `trial.py` (runs), `read_trial.py` (tables), `recount.py`; `coverage.csv`, `checks.csv`, `choice.csv`, `truth.csv`, `proof.csv`, `bound_margins.csv`, `bound_unseen.csv`, `real_widths.csv`, `real_intervals.csv`.
`checks.csv` has one column added after the reading: how often a tail of 5 or fewer is learned.
To repeat, from the project root, with the `cells.npz` and the scratch folder of `../rates-coverage/`: `trial.py truth`, `trial.py prove`, `trial.py arm` for each setting (1,000 datasets without the bootstrap, 400 with it), `read_trial.py summary`, `recount.py`, `trial.py real`, `read_trial.py real`.
