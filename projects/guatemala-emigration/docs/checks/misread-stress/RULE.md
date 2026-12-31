# Rule: would the findings survive 135 misread 2002 values?

Written 2026-12-30, before any result with a planted error. Local commit, not pushed. It changes no published value. Seen before writing: the
published results, the check that bounds the misreads (`docs/checks/reread/`), and how long each fit takes on the published data.
**Exploratory, computed after:** every finding tested here was already known.

**Question.** `docs/checks/reread/` says that at most 135 of the 15,428 municipal values in the study's inputs are misread (95%). If 135 were, would a
finding change? And how many would it take?

**Inputs.** The 58 census columns named in `config/themes.json`, in the 266 development municipalities: 15,428 cells. The published value stands for the
true one, and the planted value for the misread. The 4 set-aside departments are not read.

## How a misread looks

| Kind | Share of the planted errors | How it is made |
|---|---|---|
| One digit read as another | 70% | One position, all equally likely. The new digit is drawn from the confusions on record: the 18 corrected cells with one wrong digit (`data/ine2002/correcciones_*.csv`, D-41 and D-44) and the readers' errors in `reports/extraction/error_types.csv`. A digit with none on record becomes any other |
| A digit dropped | 20% | One position, all equally likely, in numbers of two digits or more |
| A neighbour's row | 10% | The value of the row above or below, same table and department |

- **Where the shares come from.** Of the 21 corrected cells, 18 had one wrong digit and 3 had taken up the rest of a column total. None had lost a digit or
  come from another row. Single readings do lose digits (`error_types.csv`), and five rows were once lost or merged (`data/ine2002/README.md`), so
  both kinds are planted, more often than they were found. 20% and 10% are choices, not measurements.
- **Harsher than what was found:** every cell and every digit is equally likely, so first digits of large numbers are hit too.
- **Not planted:** a value that makes a part larger than its whole, or a whole of 0. No published share is above 1, so no misread left in the data
  does that. Such a draw is repeated.

## Where they go

- **At random:** any of the 15,428 cells. Nothing has to add up, so most of these errors would have been caught by the column totals.
- **Hidden:** in pairs, in the same column of the same department. The first cell is misread, the second takes the opposite difference, so the column still
  adds up. That is how the corrected cells had hidden. A neighbour's row becomes two rows swapped. 135 is odd, so 136 are planted.
- **Hidden, in one theme:** the same, all in the columns of one of the 8 themes, each theme in turn.
- **For the curve:** 135, 540, 1,350, 2,700, 5,400 and all cells, at random and hidden, and at random with one kind only. When no more cells can take an
  error, the number really planted is reported.

## The pipeline

Planted cells go into the long census table; `src/dataset.py`, `src/themes.py`, `src/part2.py` and `src/compare.py` make the inputs, folds, scores and
verdicts, unchanged. Exceptions, for time:
- **Multilevel models:** `docs/checks/interval-coverage/fitter.py` (Part 2) and `docs/checks/committee/fitter.py` (model c, with its spatial term) in place
  of mgcv, which needs about 24 seconds a fit. Both maximise the same criterion.
- **Boosting:** the search of `src/predict_ml.py` stops at the first count of trees that does not improve. It is given fewer trees to search, and all 2,000 again when
  it has not stopped by then, so the answer is the same.
- **Types:** the resampling test runs only for 2 types and for each number that passes the two other tests. The verdict is the same.
- **The Gaussian process with all inputs (e)** is refitted in few sets or none, and the page says in how many. It is 0.51 points worse than the baseline.

**First, with no planted error,** all of this must give the published numbers back: estimates within 0.001, gains within 0.01 points (0.02 for the
Gaussian process, as in `scripts/reproduce.py`), and the same verdicts. If not, that finding is not tested.

## The findings, and what "changed" means

| Finding | Changed when |
|---|---|
| 1. No model beats the baseline of earlier emigration | A refitted model gains 0.5 points or more over it with a 95% interval above 0 (`src/compare.py`) |
| 2. Emigration was lower where the urban share was higher | The pre-registered rule fails: the published kind of interval includes 0, the sign turns, or the sign holds in under 80% of the 200 refits without 3 departments |
| 2b. It passes Holm with the published intervals | Its Holm p over the 12 conditions is 0.05 or more |
| 2c. The interval to quote excludes 0 (random slope, t with 17 degrees of freedom) | It includes 0. It ends at −0.01, so little is needed |
| 3. None of the 12 survives the correction | At least one Holm p, with departments left out in turn, is under 0.05 |
| 4. No number of municipality types is stable | One number of types passes all three tests |

The baseline itself uses no municipal value, so no planted error moves it (`docs/checks/reread/` tests its table 16).

## Repeats and verdict

- **Planned sets.** Findings 2 and 3: 200 sets of 135 for each of the three placements (25 per theme), 50 per point of the curve. Finding 4: 40 sets per placement (5 per
  theme), 10 per point. Finding 1, the slowest: 40 sets of 135 in all (12, 12 and 16), then 3 per point of the curve at random. Fewer if the time runs out: each arm
  is run in the order of its seeds and none is dropped after a look.
- **Monte Carlo error:** the 95% Wilson interval of the share of sets in which the finding changed.
- **Verdict at 135:** it **survives** if the upper end is under 10% for each placement (finding 1: for the 40 together); it **does not** if a lower end is
  above 10%; otherwise **not settled**.
- **The curve:** the smallest number tried at which the finding changes in 10% of sets, and in half of them. "Not reached" is an answer.
- **The test must be able to fail:** with every cell it can reach misread, each finding should change in most sets. A finding that does not change even then is
  reported as one this test cannot break, not as proven.

Seeds: `numpy` SeedSequence of 20261230, the arm, the number of errors and the repeat. No department, municipality or cell of a planted set is published.

## Amendment 1 (2026-12-30, after the sets of 135 for findings 2 and 3 and ten sets of finding 1 had run and been looked at)

For time only; no definition, threshold, seed or planted value changes.
- **The Gaussian process** of the remaining sets computes its likelihood with fewer steps, with the same formula (`findings.py`, `QuickGaussianProcess`). On the published data it gives the
  published predictions within 0.00002 in the 3 folds tried. With 5,400 planted errors, 1 of the 5 fits compared ended at another of the likelihood's peaks and moved a prediction by up to 1.7 points.
  The run with no planted error is repeated with it.
- **The order of the arms** changes: finding 1 at 135 errors first, then the curves of findings 2 and 3, then finding 4, then the rest. What the time does not allow is reported as not run.

## Amendment 2 (2026-12-30, after the 40 sets of finding 1 at 135 errors)

- **A check that finding 1 can change** is added. In those 40 sets no model came near the bar, and errors tend to make models worse, so the curve may never change it. The urban share
  is replaced by one that follows the outcome's own rank. If no model then passes the rule, the test of finding 1 proves nothing.

## Amendment 3 (2026-12-30, after the repeat with no planted error)

- **The Gaussian process with all inputs (e) keeps the study's own likelihood.** With the quicker one its gain with no planted error was −0.39 points, not −0.51. It is in no planted set. The other one, with the linear
  mean, which is in every set of finding 1, gave its published gain with both.
