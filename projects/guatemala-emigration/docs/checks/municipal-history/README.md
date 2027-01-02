# Does earlier emigration from the same municipality go with later emigration?

**Exploratory, computed after.** Every published result was already known. Rule: [RULE.md](RULE.md), commit 4c00b33, amended in 90cc498
(fewer repeats after the Mac restarted). Both commits were local when this was written; they have been in the public `main` since 2026-12-29. 266 development municipalities in 18 departments; the 4 test
departments were dropped inside the query.

## Answer

**Yes, strongly, and it is a much harder baseline.** Municipal history is the share of a municipality's 2018 households with someone who left in 2002-2007.
- **Prediction:** history alone misses a held-out department's 2008-2018 shares by 2.04 points on average, against 3.45 for the study's
  baseline (b), the department's 1992-2002 rate. The gain is 1.41 points (0.75 to 1.97). It passes the study's 0.5-point rule in all three versions.
- **No published richer model comes near it:** they miss by 3.13 to 3.95 points.
- **Association:** within departments, a municipality with 10% higher odds of an earlier departure had about 10% higher odds of a later one
  (slope 0.97, 0.84 to 1.09).
- **Uneven reporting could be part of it, not all, at the unevenness the census supports** ("Harder tests", below): about 17% to 21% of the gain.
  Reporting alone could produce the data only near the most uneven reporting that is possible at all.

**It was not available in 2002.** A user would have had this information only from a census taken in 2018, the same one that gives the outcome.
It is a same-source benchmark, not a forecast that could have been made. It shows that what households report persists in the same places, not why.

## Data (development totals)

2,835,795 households. 34,997 have someone who left in 2002-2007, 108,601 in 2008-2018 and 9,320 in both. In 26 municipalities fewer than 10
households have an earlier departure, so their history is noisy. The household counts and both outcome counts equal the study's in every municipality.
Dated departures jump in 2008 (11,122, against 5,977 in 2007 and 4,995 in 2009), probably because people round to "ten years ago" (`years_total.csv`).

## Prediction (18 held-out departments)

The published (b) came back first: error 3.447077, every prediction equal to 1e-16. Fold 1 of the four published richer models also came back exactly.
Gains are in points of mean absolute error with 95% intervals; **bold** passes the rule (at least 0.5, interval above 0).

| Model | Error, points | Gain over (b) | Gain over (h) | Slope | 90% coverage | Calibrated |
|---|---|---|---|---|---|---|
| (b) department's 1992-2002 rate, published | 3.45 | | −1.41 (−1.97 to −0.75) | 1.16 | 89% | yes |
| **(h) municipal history alone** | 2.04 | **+1.41 (0.75 to 1.97)** | | 0.87 | 91% | yes |
| (hd) the department's own 2002-2007 rate | 3.05 | +0.40 (−0.07 to 0.81) | −1.01 (−1.53 to −0.49) | 0.93 | 90% | yes |
| (b+h) both, simple model | 2.20 | **+1.25 (0.70 to 1.76)** | −0.16 (−0.37 to −0.02) | 0.86 | 89% | yes |
| (c) multilevel, published | 3.46 | −0.01 (−0.80 to 0.57) | −1.42 (−2.14 to −0.72) | 0.70 | 88% | no |
| (d) boosting, published | 3.25 | +0.19 (−0.59 to 0.78) | −1.21 (−1.89 to −0.56) | 0.75 | 89% | no |
| (e) Gaussian process, published | 3.95 | −0.51 (−1.26 to 0.01) | −1.92 (−2.79 to −1.03) | 0.06 | 79% | no |
| (e-linear), published | 3.13 | +0.32 (−0.13 to 0.72) | −1.09 (−1.63 to −0.51) | 0.76 | 83% | no |
| (c+h) multilevel with history | 1.40 | **+2.05 (1.34 to 2.71)** | **+0.64 (0.35 to 0.94)** | 1.04 | 87% | yes |
| (d+h) boosting with history | 1.56 | **+1.89 (1.22 to 2.45)** | +0.48 (0.20 to 0.76) | 1.10 | 93% | yes |
| (e+h) Gaussian process with history | 1.38 | **+2.07 (1.36 to 2.68)** | **+0.66 (0.40 to 0.91)** | 1.05 | 86% | yes |
| (e-linear+h) | 1.46 | **+1.99 (1.25 to 2.63)** | **+0.58 (0.30 to 0.83)** | 1.01 | 82% | yes |
| (e+h), corrected 2026-12-26 | 1.41 | **+2.04 (1.36 to 2.62)** | **+0.63 (0.39 to 0.87)** | 1.04 | 85% | yes |
| (e-linear+h), corrected 2026-12-26 | 1.47 | **+1.98 (1.24 to 2.63)** | **+0.57 (0.28 to 0.83)** | 1.01 | 81% | yes |

**Corrected on 2026-12-26** (`docs/checks/fit-audit/`): four folds of the two Gaussian processes with history had stopped before a better answer (a second reader found the fourth). The rows above them are as first written, as is `gains.csv`.
The corrected rows have every fold at the best of 141 starts. Both still pass the rule.
In (c+h) without department 3, the department SD came out at 0.003; a better answer has 0.055, by only 0.015 units.

- **The municipality matters, not only the department:** the same history taken by department (hd) does not pass against (b).
- **2002 conditions add to history:** three of the four richer models with history beat history alone by the rule, by 0.57 to 0.64 points (first written as 0.58 to 0.66); boosting
  (0.48) falls just short. Part of this may come from the models' form, not the conditions: that was not separated. The simulations did not cover these models.
- Detectable gains (4 times in 5) are in `gains.csv`: 0.90 points for (h) over (b).

| Version | (b) | (h) | Gain of (h) over (b) |
|---|---|---|---|
| Main | 3.45 | 2.04 | **+1.41 (0.75 to 1.97)** |
| Households with departures in both periods removed | 3.18 | 2.37 | **+0.81 (0.38 to 1.18)** |
| Outcome 2009-2018 | 3.29 | 2.02 | **+1.27 (0.63 to 1.81)** |
| Sensitivity: history as a percentage, main | 3.45 | 2.51 | +0.94 (0.48 to 1.40) |

## Associations (one department left out at a time, t with 17 degrees of freedom)

Log-odds per SD. Holm is over the six rows of a version.

| Coefficient | Without history | With history, main | Holm | With history, one-period | Holm | By the rule (main) |
|---|---|---|---|---|---|---|
| Urban share | −0.29 (−0.54 to −0.04) | −0.18 (−0.25 to −0.10) | <0.001 | −0.23 (−0.31 to −0.15) | <0.001 | holds |
| Border distance | −0.52 (−1.19 to 0.16) | −0.26 (−0.45 to −0.08) | 0.02 | −0.29 (−0.47 to −0.10) | 0.01 | holds, just (51% of its size) |
| Education | +0.23 (−0.07 to 0.52) | −0.09 (−0.15 to −0.02) | 0.02 | −0.09 (−0.17 to −0.01) | 0.06 | gone: the sign changes |
| Earlier emigration 1992-2002 | +0.72 (0.02 to 1.41) | −0.15 (−0.44 to 0.14) | 0.29 | −0.14 (−0.57 to 0.29) | 0.50 | gone: the sign changes |
| History alone | | +1.10 (0.96 to 1.24) | <0.001 | +1.01 (0.86 to 1.16) | <0.001 | goes with |
| History adjusted for 2002 conditions | | +1.07 (0.91 to 1.23) | <0.001 | +0.99 (0.82 to 1.17) | <0.001 | goes with |

The 2009-2018 version gives the same verdicts (`associations.csv`).

- **With history held fixed, the question changes** from "where was emigration high" to "where was it higher than its past suggests". Urban places come out
  lower on both.
- **History comes after the 2002 conditions**, so it can carry part of their association. "Gone" does not mean education never mattered.
- The earlier department rate adds nothing detectable once municipal history and its department mean are in.

## Could it be false?

| Test | Runs | Slope: mean (95% of runs) | Gain of (h) over (b): median (95% of runs) | Passes the rule |
|---|---|---|---|---|
| History shuffled within departments | 100 | 0.01 (−0.18 to 0.17) | −0.17 (−0.33 to 0.00) | 0% |
| No link, no shared error | 100 | −0.01 (−0.13 to 0.11) | −0.27 (−0.66 to 0.05) | 0% |
| No link, plausible shared error | 100 | 0.15 (0.04 to 0.28) | −0.15 (−0.48 to 0.14) | 0% |
| No link, harsh shared error | 100 | 0.49 (0.38 to 0.62) | +0.33 (−0.03 to 0.62) | 12% |
| Planted true link of 0.5 | 50 | 0.48 (0.36 to 0.63) | +0.42 (0.09 to 0.84) | 28% |
| **The data, main** | | **0.97 (0.84 to 1.09)** | **+1.41 (0.75 to 1.97)** | yes |
| **The data, one-period** | | **0.96 (0.82 to 1.11)** | **+0.81 (0.38 to 1.18)** | yes |

- The gain vanishes when history is shuffled. Boosting with shuffled history gains 0.16 (0.06 to 0.27) over the published boosting: under the 0.5 bar, though not zero.
- **Main version:** slope and gain are both **beyond** the harsh setting (the lower ends, 0.84 and 0.75, are above 0.62 and 0.62).
- **One-period version:** the slope is beyond it; the gain is only **above** it (0.81, but its lower end 0.38 is not) and beyond the plausible one.
  The simulations copy the main version only.
- **Shared error is not nothing.** The harsh setting makes about half of the slope with no link at all, and passes the prediction rule in 12% of runs.
  The size of the real link is therefore not known, only that these errors do not make all of it.
- To make the whole slope false, the best-reporting municipalities would have to list 12 times as many of their emigrants as the worst, within the same
  department and across the middle 90% (10 times, for its lower end).

## A hostile review (2026-12-26, after the results)

A fresh agent tried to break the finding; it stands, with weaker words. Its script is `hostile_review.py`; the split halves and the runs without the top departments are in `halves.csv` and `concentration.csv`, from `stress.py`.
- **Leakage:** with history from a random half of the households and the outcome from the other half, the errors are 2.11 and 3.46.
- **Concentration:** the gain is 1.22 to 1.53 without any one department, 0.79 without the three that carry most of it and 0.57 without five.
- **"Harsh" is not a ceiling:** if places listed 9% to 91% of their emigrants, with a quarter of the dates wrong, the median false gain would be 1.22 (`map.csv`).
- **Conditions beside history:** the same simple model with history and all 12 conditions misses by 1.46.
- **Urban share, in a rough linear model** (printed by `hostile_review.py`, not saved, like the 1.53 above)**:** −0.19 with history, −0.14 with 2002 household size too, and −0.07 if history were only half reliable.

## Harder tests (2026-12-26, computed after)

Rule: addendum 1 of [RULE.md](RULE.md), committed at b366a3b before these runs, with one amendment made after the map was seen. Scripts: `quality.py`, `stress.py`. 200 repeats unless said.

**1. How uneven would reporting have to be?** Gain of history over (b) with **no** true link, main version, dates 0% to 40% wrong (`map.csv` has both versions and five true links):

| 90% of municipalities list between | False gain, median | 97.5th percentile | False slope, median | Could it produce the data (1.41 and 0.97)? |
|---|---|---|---|---|
| the same share | −0.29 to −0.21 | 0.06 to 0.16 | −0.01 to 0.15 | no |
| 31% and 69% | −0.17 to −0.08 | 0.17 to 0.34 | 0.11 to 0.23 | no |
| 23% and 77% | −0.03 to 0.11 | 0.30 to 0.51 | 0.24 to 0.35 | no |
| 16% and 84% | 0.21 to 0.40 | 0.53 to 0.84 | 0.44 to 0.51 | no |
| 11% and 89% | 0.64 to 0.87 | 1.02 to 1.24 | 0.70 to 0.73 | no |
| 9% and 91% | 1.13 to 1.32 | 1.50 to 1.68 | 0.89 to 0.91 | **yes** |

- 9% to 91% is almost the ceiling: just past it, reporting would spread the places more than they are spread, leaving no real difference between places in a department.
- **The one-period version is easier to fake:** 11% to 89% with 10% of dates wrong is enough (gain 0.81), also close to its ceiling.
- With a true link of 1, every possible level of unevenness fits the data when up to 25% of the dates are wrong (corrected 2026-12-31: with 40% wrong, two levels do not fit). The map cannot say how uneven reporting is.

**2. What the census says about unevenness** (between municipalities within departments, sampling noise removed; `quality.csv`):

| Measure | Development total | 90% of municipalities between |
|---|---|---|
| Declaring households with at least one emigrant listed with a year | 134,278 of 163,821 (82%) | 62% and 90% |
| Households receiving remittances that declare an emigrant | 112,274 of 235,726 (48%) | 22% and 71% |
| Declared emigrants never listed | 49,896 of 252,106 (20%) | 10% and 45% |
| Declared emigrants without a year | 10,609 of 252,106 (4%) | 2% and 9% |

The first is seen directly and is small. The second stands in for households that never declare; it also varies for real reasons, so it probably overstates unevenness.
Together they equal reporting between 22% and 78%, the **census-supported** level. The 2008 jump can hold at most 12% of the 2002-2007 emigrants.

| Unevenness | False gain, 97.5th percentile: main (data 1.41) | Part of the gain due to error, main | One-period (data 0.81) | Part, one-period |
|---|---|---|---|---|
| Listing only | 0.10 to 0.13 | 2% to 6% | 0.06 to 0.08 | 2% to 6% |
| **Census-supported** | 0.31 to 0.37 | **17% to 21%** | 0.27 to 0.31 | **21% to 24%** |
| 16% to 84% | 0.60 to 0.67 | 29% to 32% | 0.51 to 0.55 | 39% to 41% |
| Double the census-supported | past the ceiling | | past the ceiling | |

Low end: no wrong dates; high end: 12%. By the rule the gain **stands** at each of the first three. The parts come from simulated worlds whose gains are larger than the data's (1.73 to 1.95 against 1.41), so read them as rough.
Dividing both counts by each municipality's listing share leaves a gain of 1.48 and a slope of 0.86.

**3. Split halves.** With history from one half of the households and the outcome from the other, the gain is 1.35 (1.26 to 1.42 across splits), and 0.76 (0.68 to 0.85) in the one-period version. The rule holds in all 200 splits of both.
So the link is not made inside households. A municipality's own way of reporting is in both halves, so this does not test it.
With one half's history as the instrument for the other's, which takes out noise that the halves do not share, the slope of history is 1.044 (1.026 to 1.066), and 1.073 (1.045 to 1.108) in the one-period version. These ranges are the spread across the 200 random splits, not 95% intervals, so they do not say how well the slope is known (`halves.csv`; added 2026-12-31).

**4. Do the 2002 conditions add to history, or stand in for its noise?** If later emigration depended on true history only, the 12 conditions would *cost* the simple model about 0.2 points and gain at most 0.13 in 97.5% of runs (0.20 in the one-period version, at 16% to 84%).
In the data they gain 0.58 (error 2.04 to 1.46), and 0.69 in the one-period version. The Gaussian process, 12 runs a level, gains at most 0.23 under the same null at the census-supported level (its median is a loss of 0.17) and nothing at 16% to 84%; in the data it gains 0.63 at the best fits found (first written as 0.66).
**The extra gain survives.** Not covered: reporting that is uneven *along* the conditions, for example lower in cities, which would look the same. The multilevel model and boosting were too slow to simulate.

**5. Noise in history.** 92% of history's variance within departments is signal by sampling alone.

| | Slope of history alone | Urban share, with history |
|---|---|---|
| As measured | 0.97 (0.84 to 1.09) | −0.18 (−0.25 to −0.10) |
| Sampling noise removed (SIMEX, a method that adds noise and extrapolates back) | 1.05 (0.92 to 1.19) | −0.16 (−0.22 to −0.10) |
| Linear model, 80% reliable | 1.21 (1.05 to 1.38) | −0.15 (−0.22 to −0.07) |
| Linear model, 70% reliable | 1.39 (1.20 to 1.58) | −0.13 (−0.22 to −0.04) |
| Linear model, 60% reliable | 1.62 (1.40 to 1.84) | −0.10 (−0.23 to 0.03) |

Urban share holds after sampling noise is removed and down to 70% reliability; at 60% its interval reaches 0. Intervals leave out one department at a time.
Also run (`noise.csv`; added 2026-12-31): the urban share if history is 90% reliable, −0.162 (−0.238 to −0.086); if 50% reliable, −0.061 (−0.255 to 0.132).

**6. Concentration.** By department the gain runs from −0.71 to 3.26 points (middle half 0.34 to 1.63); it is above 0 in 14 of 18, and in 74% of municipalities. One-period: −1.05 to 2.61, 13 of 18.
Without the three departments that carry most of it, 0.79; without five, 0.57. In the one-period version, 0.48 and 0.28, under the 0.5 bar.

**Verdict.** The finding stands for "the municipality's own past predicts better than its department's". Its size does not: roughly a fifth of the gain may be shared reporting error at the census-supported unevenness, and the one-period version is weaker on every test.

Tolerances on this page were printed by the scripts, not saved in a table.

## Limits


- How unevenly municipalities report is still not measured: the census shows the listing part, and remittances only stand in for the rest. Whole households that left, and places that hide emigrants from both questions, leave no trace. The simulations also leave out uneven forgetting of older departures and uneven loss of whole households.
- The shared-error test covers reporting and dates, not real causes. A lasting trait of a place (distance, land, networks) would give the same link.
- The same census gives both sides. An outside count of 2002-2007 departures by municipality would settle more; none was found.
- The rule and its amendment were committed locally, and not pushed before the results as the project asks for its tests. The amendment came after the quick models and the main associations were seen.
- The quick refits for part 5 repeat a known warning ("NaNs produced", in deviance residuals), which left every number finite before (`docs/results-part2.md`).
- 18 departments; the intervals share the limits given in `docs/results-prediction.md`. The 4 test departments were not used.
- Quick refits use the engine bam (at most 0.0001 from gam on two invented data sets). The Gaussian process printed the convergence warnings already explained in the results.

## Files

`build_history.py`, `common.py`, `predict.py`, `associate.py`, `falsify.py`; `recompute.R` gives (b) and (h) again with its own fold loop (equal to three decimals in all versions).
Harder tests: `quality.py`, `quality.R`, `stress.py`, with `map.csv`, `quality.csv`, `quality.json`, `error_part.csv`, `listing_corrected.json`, `halves.csv`, `beside.csv`, `beside_gp.csv`, `noise.csv`, `concentration.csv`.
Tables: `scores.csv`, `gains.csv`, `associations.csv`, `falsify.csv`, `falsify.json`, `totals.json`, `years_total.csv`. The municipal table stays outside the repository.
