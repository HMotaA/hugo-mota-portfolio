# Would the findings survive 135 misread 2002 values?

Wrong values were planted in the study's 2002 inputs, and its findings computed again, 2,334 times. Rule: [RULE.md](RULE.md), commit 754a8f5c on the author's computer, made before any planted
result; three dated amendments, for time and for one extra check. The public history was condensed, so it cannot show that order ([why](../../../CHANGELOG.md#2026-12-27-about-this-days-history)). **Exploratory, computed after:** the findings were already known. No published value changes.

## Answer

**Yes, by the rule, with one exception that was already at its limit.** The first round of `docs/checks/reread/` said that at most 135 of the 15,428 municipal values are misread (95%). With that many wrong, four findings and
the urban share's Holm test survive. The one interval that ended at −0.01 does not settle.

| Finding | At random | Hidden (columns still add up) | Hidden, all in one theme | Verdict at 135 |
|---|---|---|---|---|
| 1. No model beats the baseline of earlier emigration | 0 of 12 | 0 of 12 | 0 of 16 | **survives** (0 of 40 together, 0% to 9%) |
| 2. Emigration was lower where the urban share was higher (the pre-registered rule) | 0 of 200 | 0 of 200 | 0 of 200 | **survives** (0% to 2% each) |
| 2b. It passes Holm with the published intervals | 0 of 200 | 0 of 200 | 0 of 200 | **survives** (0% to 2% each) |
| 2c. Its interval to quote excludes 0 | 21 of 200 | 12 of 200 | 17 of 200 | **not settled** (7% to 16%; 3% to 10%; 5% to 13%) |
| 3. None of the 12 conditions survives the correction | 3 of 200 | 3 of 200 | 4 of 200 | **survives** (at most 5% each) |
| 4. No number of municipality types is stable | 0 of 40 | 0 of 40 | 0 of 40 | **survives** (0% to 9% each) |

Sets in which the finding changed, and the 95% Wilson interval of that share: the Monte Carlo error. "Survives" means an upper end under 10%.

- **The urban share barely moves:** −0.29 as published; −0.32 to −0.25 over the 400 sets with errors anywhere. With 136 errors in its own two columns, a quarter of them, −0.30 to −0.20.
- **Its interval to quote,** −0.42 to −0.01, has almost no room. With all the errors in its two columns it includes 0 in 15 of 25 sets. So "excludes 0" should not be read as firm.
- **Finding 3 changes only through the age and household index,** in all 10 sets. In each, an error gives some municipality an impossible average household: under 4 or over 15 people, about 50 in five of them (published: 4.0 to 7.1; the planted sizes are not kept in a table). The planting did not refuse those; in the real inputs there is none.
  Four of the 10 are among the 25 sets with all errors in the Services theme, which holds the count of households: 16% (6% to 35%), not settled if that theme is read alone (`themes.csv`).
- **The two fallback types are less steady than the verdict.** The verdict never changes, but the split itself does in some sets (agreement with the published one, adjusted Rand index: middle value
  0.97 to 1.00, lowest 0.11). The study already calls them unstable.

**Added later on 2026-12-30:** [the re-read](../reread/README.md) then went through the rest of the inputs. Of the 15,428 values, all of the 18 development departments, 15,425 are read again: none was found wrong, 2 are unsettled and 3 were not read. So 135
is now far above what the reading leaves open, unless the readers, all of one model family, share a misread with us. The results here stay as computed.

## How many errors would it take?

The smallest number tried at which the finding changed in at least 10% of the sets; and in at least 50%. Tried: 135, 540, 1,350, 2,700, 5,400 and all 15,428 cells (`needed.csv`; every point with its interval: `curve.csv`).

| Finding | At random, all kinds | Hidden | One digit wrong only | A digit dropped only | A neighbour's row only |
|---|---|---|---|---|---|
| 2. Urban share, the rule | 5,400; all | all; not reached | all; not reached | 2,700; 5,400 | 2,700; all |
| 2b. Its Holm test | 2,700; all | 5,400; not reached | all; all | 1,350; 2,700 | 1,350; 5,400 |
| 2c. Its interval to quote | 135; 2,700 | 540; all | 540; 2,700 | 135; 1,350 | 135; 540 |
| 3. None of the 12 survives | 5,400; not reached | not reached | not reached | 2,700; not reached | 2,700; not reached |
| 4. No stable number of types | all; not reached | not reached | not reached | not reached | not reached |
| 1. No model beats the baseline | not reached | not reached at 135, the only point run | not run | not run | not run |

- **The kind matters as well as the number.** A wrong digit does least, a lost digit or a neighbour's row most. Of the 21 misread cells that were found, 18 had one wrong digit and none had lost one.
- **Hidden errors do less than errors at random,** because the second cell of a pair must have room for the difference, so they are smaller (middle size 5% of the value, against 16%).
- **The test can fail.** With every cell misread at random, finding 2 changes in 31 of 50 sets and its Holm test in 44 of 50; with every cell that could take its neighbour's row, both in 50 of 50.
- **Findings 1, 3 and 4 say that something was not found, and wrong values seldom make it appear.** Even with every cell misread they changed in 0 of 3, 7 of 50 and 1 of 10 sets. So for them this test shows that
  errors do not create a contrary result. It does not prove the findings.
- **Finding 1 can change:** with the urban share replaced by one that follows the outcome, boosting and the multilevel model beat the baseline by 2.8 and 2.7 points, and the rule says so (`signal.json`).
- **Which way errors push:** the more are planted, the closer the urban share's middle estimate comes to 0 (−0.29 at 135, −0.20 at 5,400, −0.09 with all; at random). So errors already in the data more likely weaken the urban share's association than
  strengthen it. For the same reason, on error-free values the models might do a little better: 135 planted errors take 0.07 points on average
  from the gain of the model that was best (the Gaussian process with a linear mean), 0.32 to 0.25, and 0.03 from the best gain of each set, 0.32 to 0.29. The largest gain in the 40 sets is 0.42, where 0.5 is needed
  (corrected 2026-12-30: this said 0.07 from the best gain).

## What this does not show

- **We start from values that may hold errors already,** and add more. That tells how steady the findings are, not what the true values would give.
- **Few sets for finding 1,** the slowest: 40 at 135, 3 at each other point. The Gaussian process with all inputs (e) was refitted with no planted error only; it is 0.51 points worse than the baseline.
- **Not all planned sets ran.** For the types with one kind of error, 3 or 4 of 10 sets per point ran before the time was up. Everything else in the rule did.
- **The shares of the kinds (70%, 20%, 10%) are a choice.** The columns by kind show what another mix would do.
- **135 is a bound, not an estimate,** from the first round, which found no error in 1,038 cells. All three rounds together found none in 15,425.
- **Not planted:** errors in table 16 (`docs/checks/reread/` has its own test), in the printed totals, and in the 4 set-aside departments.

## Checks

- **With no error planted, the published numbers come back** (`zero.json`): the 12 estimates within 0.000001, the four gains at two decimals, the same two types, and no finding changed. For the Gaussian process that is refitted in the planted sets, this holds with the quicker likelihood of Amendment 1 too.
- **What did not come back:** with that quicker likelihood, the other Gaussian process, with all inputs (e), gave −0.39 points and not the published −0.51. Its search has several peaks, and rounding decides which one it ends at (`docs/checks/gp-starts/`).
  So it uses the study's own code here, which gives −0.51, and no planted set uses it.
- **Against mgcv and the full search** (`second_fit.csv`): three planted sets (135 at random, 136 in the urban columns, 5,400 at random) fitted again with the R scripts and with all 2,000 trees. The largest gap in 12 comparisons is 0.0001. Model c and boosting were compared in one fold each time.
- `tests/test_misread_stress.py`: planted cells reach the inputs, hidden ones keep every column total, each kind looks as the rule says, and this page agrees with the tables.

## Methods

Monte Carlo planting of errors; Wilson 95% intervals. Finding 1: the study's comparison (`src/compare.py`: one department held out at a time, mean absolute error, bootstrap of whole departments) with a binomial GLM as the baseline,
a binomial multilevel model with an intrinsic Markov random field, gradient boosting and a Gaussian process regression with a linear mean. Findings 2 and 3: binomial multilevel models by Laplace REML, 200 refits without 3 departments, the delete-one-department
jackknife with t on 17 degrees of freedom, a random slope, Holm's adjustment. Finding 4: Gaussian mixtures with diagonal covariance, BIC, and the median adjusted Rand index of 200 resamples.

## Files

`plant.py` plants the errors, `findings.py` computes the findings, `run.py` runs and counts (its first lines give the commands). `at_135.csv`: the first table. `themes.csv`: the hidden errors by theme. `curve.csv`, `needed.csv`: the curve.
`measures.csv`: how far each figure moved. `planted.csv`: how large the errors were. `second_fit.csv`: the comparison with mgcv. `signal.json`: the check of finding 1.
