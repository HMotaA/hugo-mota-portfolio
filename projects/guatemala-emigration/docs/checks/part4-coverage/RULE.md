# Rule: how far can Part 4's intervals be trusted with 18 departments?

Written on 2026-12-26, before any simulated interval was compared with its truth. All of Part 4's real results were
already known, so this is **descriptive, computed after**.

## Already known when this was written

- The corrected fit (`docs/checks/part4-variance/`): department SD 0.59 (0.39 to 0.95), municipality SD 0.82. Four conditions
  pass Holm with the model's normal interval, two with t on 17 degrees of freedom, none with departments left out.
- Slopes fitted one at a time differ by department with an SD of 0.56 (women), 0.56 (education), 0.24 (farm work) and
  0.25 (urban share). The exact likelihood gains 2,655, 12.2, 2.0 and 1.3 units: certain for women and education, likely
  or possible for the other two.
- The same exercise for Part 2 (`docs/checks/interval-coverage/`): the published normal interval was too narrow when
  slopes differ; the interval with a slope that may differ (t17) held for the urban share.
- Seen of this simulation: the fast fitter against the exact fits of the real data (at most 0.009 standard errors apart),
  and the time, SDs and departures of 8 trial datasets (numbers 90001 to 90004). No coverage was looked at.
- Expected, so that it can be wrong: the two distances vary mostly between departments, and with 12 conditions only
  18 − 1 − 12 = 5 degrees of freedom are left there. The normal interval should do worst for them.

## What is simulated

**Real and fixed:** 2,278,657 cells, 86,968,189 person-years, 18 departments, 266 municipalities, all traits and conditions.
**Drawn anew each time:** department effects, municipality effects, departments' own slopes, and the departures of every cell
(binomial). **True values:** the coefficients of `docs/checks/part4-replication/coefficients.csv`.

| Arm | Department SD | Municipality SD | Slopes that differ | Tails | True associations |
|---|---|---|---|---|---|
| `a` | 0.59 | 0.82 | none | normal | all, as published (corrected) |
| `b_low` | 0.39 | 0.82 | none | normal | same |
| `b_high` | 0.95 | 0.82 | none | normal | same |
| `c` | 0.59 | 0.82 | women 0.56, education 0.56, farm work 0.24, urban share 0.25, all at once | normal | same |
| `c_two` | 0.41 | 0.75 | women 0.56, education 0.56 (the SDs of education's own slope fit) | normal | same |
| `d` | 0.59 | 0.82 | none | department effects from a t with 3 degrees of freedom, same SD | same |
| `e` | 0.59 | 0.82 | none | normal | none of the 12 |
| `e_slopes` | 0.59 | 0.82 | as `c`, around an average of 0 | normal | none of the 12 |
| `f_four` | 0.59 | 0.82 | none | normal | only earlier emigration, education, farm work, urban share |
| `h_hard` | 0.59 | 0.82 | as `c` | department, municipality and slopes all t with 3 degrees of freedom | as published |

The four slope SDs were estimated one at a time, so `c`, with all at once, is harsher than the data; `c_two` is milder.
**The truth** is the coefficient itself; where slopes differ, the average over the population the 18 departments come from.

## Intervals (95%), for women against men and each of the 12 conditions

1. The model's own, normal (published).
2. The model's own, t with 17 degrees of freedom.
3. Departments left out one at a time (jackknife centred on the full estimate), t17.
4. A slope that may differ by department, for that term only, t17.
5. Reserve, for the conditions where 1 to 4 fail: the model's own with t on 5 degrees of freedom.
6. The faulty fit: the same model with the department SD held at 0.02, normal. **It should cover badly.**

All variances are estimated again in every fit. A dataset whose fit fails is kept, counted, and scored as a miss.

## Size, seeds, time

- **1,000 datasets per arm** first, in the order a, c, b_high, e, c_two, b_low, d, e_slopes, f_four, h_hard. Then up to **2,000**
  in the same order while time lasts: no new chunk after 23:30 local time. The number never depends on a result.
- Monte Carlo 95% error at a coverage of 95%: ±1.4 points with 1,000, ±1.0 with 2,000.
- Measured cost: about 1.7 s per dataset on one core, 0.5 GB; 4 processes.
- Seed of dataset `i` of an arm: `SeedSequence([20261226, 4, arm code, i])`; the codes are in `run.py`. `run.py rebuild` makes
  any dataset again.
- **Fitter:** `fitter.py`, the PQL-REML that mgcv's `bam` uses, from totals. `prove.py` compares it with the exact Laplace fits
  on the real data and on 6 simulated datasets. If a gap is over 0.05 standard errors, or an error differs by over 5%, for any
  of the 13 terms, nothing is read until the reason is found.
- **Two shortcuts:** the fits without a department and the conditions' slopes reuse the full fit's linearisation. `prove.py` covers both.

## How it will be read

**First, can the simulation be believed?** In arm `a`, women against men with the model's normal interval must cover 93.5% to
96.5% (there the model is exactly true), the average SDs must be near the true ones, and the faulty fit must cover under
90% for at least one condition. If not, nothing else is read until the reason is found.

**An interval stands for a term** if it covers at least 93% in every arm that matches what the data suggest: `a`, `b_low`,
`b_high`, `c`, `c_two`, `d`. `h_hard` is reported and does not decide. An interval over 97% is called wide, not wrong.

**Which to quote, term by term:** the narrowest (median width in `c`) of intervals 1 to 4 that stand. If none stands, the reserve
(5) if it does. If that fails too, the one whose worst coverage is highest, and the README says that no interval keeps its
promise there. A coverage whose Monte Carlo interval crosses 93% is called a near thing.

**For one simple sentence to readers:** if a single interval stands for all 12 conditions, it is recommended for the whole table, even
if another is narrower for some.

**Holm over the 12:**
- It keeps its promise with an interval if at most 5% of the datasets of `e` and `e_slopes` have any false finding, allowing for Monte
  Carlo error; above 7% it is called broken. The same share is computed in every arm from the estimates minus their truth.
- How often it misses: in `a` and `c`, the share of datasets in which each of the four published conditions passes, any of them, and all.
- If the intervals that keep the promise find none of the four in half the datasets or more, the README says that "none passes when
  departments are left out" is weak evidence that nothing is there.
- Power is compared only between intervals that keep their promise.

**What changes in the text:** exact replacement sentences go in the README. No results document is edited here.

# Addendum, 2026-12-26, 22:13: an arm that looks like the data

Written after the first 1,000 datasets of arms `a`, `c`, `b_high`, `e` and `c_two` were read (the slope interval was the only one
that held almost everywhere, with one near thing: Mayan identity in `c_two`, 92.2%), and before any dataset of the new arm.

**Why.** Fitted one at a time on the real data, the slopes of most conditions differ, not only the four in the rule: Mayan
identity 0.64, Indigenous language 0.68. The arms with equal slopes (`a`, `b_low`, `b_high`, `d`) almost never give estimates that
large, and `c` gives municipalities that differ too much (0.93 against 0.81) and Mayan-identity slopes that are too small. So no arm
of the rule looks like the data.

**How the setting was chosen.** `calibrate.py` tried four settings, 80 datasets each, and compared the 15 estimated SDs with the
real ones. It looks at no interval (`calibration.csv`). In setting 3, for each of the 15 SDs, the share of datasets with an estimate at
least as large as the real one is between 0.11 and 0.79, apart from the two distances, where the real estimate is 0.

**The arm `c_match`:** department SD 0.45, municipality SD 0.65, slopes that differ for women (0.56), education (0.45) and Mayan
identity (0.60); normal; all associations as published.

**Reading.** It joins the arms that match the data, so an interval must also cover 93% there. It can only make the rule stricter. For
how often Holm misses, `c_match` is the main answer, and `a` and `c` are shown beside it. It runs first, 2,000 datasets; then the
second thousand of the other arms, in the order of the rule.

Also added after `a` and `c` were read: the column `coverage_of_own_mean` (does the interval contain the average of its own estimates?), to tell an
interval that is too narrow from one that aims at another quantity. It decides nothing.

# Second addendum, 2026-12-27, 00:05: slopes tied to the level of the department

Written after all results above were known and an independent review had been read, and before any dataset of this arm. The
reviewer simulated slopes that correlate −0.7 with the department's level and got 92.2% for earlier emigration and 93.2%
for Mayan identity with the recommended interval, so this arm tests a weakness that is already suspected.

**The arm `g_tied`:** everything as in `c_match`, but each of the three slopes (women, education, Mayan identity) correlates −0.7 with the
department's own effect: where more people leave, the slope is lower. 2,000 datasets, arm code 12, same seeds rule.

**Reading.** All 13 terms and all intervals are reported, whatever they show. The arm joins the deciding arms for the statement "this interval
holds": a term under 93% here is named in the README as one where the recommended interval is too narrow if slopes are tied to the level. The recommended
interval changes for that term only if another of the first four covers at least 93% in all the deciding arms, this one included; then the README names both. The real
data cannot say how strong this correlation is with 18 departments, so −0.7 is a stress value, not an estimate.
