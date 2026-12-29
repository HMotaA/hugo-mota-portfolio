# Rule: do the Gaussian processes of finding 1 change when their fits are searched harder?

**Amendment of 2026-12-28 to `docs/checks/finding3/RULE.md`** (test 1, whole comparison). That file is committed and stays as it is; this one adds to it.
Written and committed before any fit of this check was scored. The commit is local: nothing is pushed, so its date rests on this repository's history. **Everything here is exploratory, computed after.**
The 18 development departments only. The 4 test departments and every sealed file stay closed. No department is named, and no error or gain of a single department is given.

## 1. Why

`docs/checks/finding3/README.md` says that the refits of the two Gaussian processes, (e) and (e-linear), were not checked for their best fit when a department is left out. If a fit stopped at a poor answer, the
number of deletions in which the model passes the rule could be wrong.

## 2. What I already know

- finding3's results: (e) passes in 1 of 18 deletions (weak: its stricter interval reaches just below 0), (e-linear) in none; their ranges and intervals.
- With all 18 departments, at the best of 141 starts: (e) gains −0.47 (−1.22 to 0.06) and (e-linear) is unchanged (`docs/checks/fit-audit/`). So the full-data verdicts are not blind.
- Before this rule I climbed from about 30 starts in one fit without two departments, to measure time and compare my likelihood with that of `fit-audit/gp.py`. I saw likelihoods only, no prediction and no score. They showed several separate answers.
- Not known: how many of the refits stopped short, and what any better fit does to a gain.

## 3. The fits

- Every world without one department, both models: 153 fits without a pair of departments per model, as in finding3. Also the 18 folds of the full comparison per model. **342 fits.**
- Model, inputs, standardisation, known noise, linear mean and bounds of the settings are the study's (`src/predict_ml.py`). Only the search changes.

## 4. The search

- **Starts:** the answer of the study's own search (repeated with finding3's seed), and **200 random ones**: 100 in the range of `fit-audit/gp.py` (constant 0.05 to 20, length scales 0.2 to 300, white noise 0.001 to 2) and 100 over
  the whole range that the study allows. All uniform on the log scale. Each start is climbed with L-BFGS-B on the exact gradient.
- **Rare answers:** if fewer than 5 of the random starts come within 0.1 of the best, 400 more are run (half and half), at most twice. A fit still under 5 after that is counted and reported as "not sure".
- **The best** is the answer with the highest **log marginal likelihood on the training data**. No prediction, held-out outcome or score is read to choose it. The best is used however small its lead. A lead under 1e-6 counts as the same answer: the study's is kept.
- **A better optimum,** when counting fits that "stopped short": more than **0.1** units of log marginal likelihood above the study's answer, the limit of `fit-audit/RULE.md`.

## 5. First, the published numbers must come back

1. The study's own search, repeated, must give the published predictions in the 18 full folds and finding3's saved ones in the 153 pairs, to 1e-6 in the share.
2. My likelihood must equal scikit-learn's at the study's answer and at the best one, to 1e-6, and the predictions at the best one come from scikit-learn, not from my code.
3. The published errors, gains and intervals of both models with all 18 departments must come back at the printed decimals, and finding3's row of each model in `influence_whole.csv` too.

If one fails, the check stops and says so.

## 6. The score

The same as finding3: gain over (b) in points of mean absolute error, percentile bootstrap (2,000 resamples of departments, the published stream), delete-one-department jackknife with Student's t, smallest detectable gain.
**Passes:** gain of at least 0.5 points and the bootstrap interval above 0. **Weak:** it passes, but the jackknife interval holds 0. The count that decides is the number of the 18 deletions that pass, at the best fits.

## 7. What would change the conclusion

| Result | What the pages must then say |
|---|---|
| Either model passes with all 18 departments | finding 1 is broken: a published model beats earlier emigration |
| (e-linear) passes in any deletion | the published best model is fragile too; "(e-linear) never passes" is wrong |
| (e) passes in no deletion | its flip was a poor fit; the fragility rests on boosting (d) and on H |
| (e) passes in 2 or more, or its flip is no longer weak | finding 1 is more fragile than finding3 says |
| (e) in 1, weak, and (e-linear) in 0 | nothing changes, and the gap is closed |

"Finding 1 is fragile" itself rests on (d), which is not refitted here. So **this check cannot make finding 1 firm;** it can only correct what is said of the two Gaussian processes.

## 8. Also reported, deciding nothing

- **Is the search enough?** The 200 starts are split in two halves of 100 (50 and 50). Each half, with the study's answer, chooses its own best; the counts of section 6 are computed for each. If they differ from those of all starts, the search is not enough and the page says so.
- **What uses these fits:** finding3's challengers M and S hold (e) and (e-linear). Their gains are computed again at the best fits.
- **Can it fail?** On made-up data, a fit left at a poor start must be called short, and a well-searched one must not.

## 9. What is kept where

Settings, predictions and results by deletion stay in `~/gtm-work/gp-starts/`. Here: this rule, scripts, and tables of summaries over the deletions, rounded to one decimal as in finding3 (`docs/data-card.md`). How many fits stopped short is given over
all pairs, never by department.

## Amendment 1 (2026-12-28, after the results)

This changes what is shown, not what was run or decided. Sections 6 and 9 promised summaries over the deletions. The tables now give counts of deletions that pass and gains with all 18 departments only.
Ranges over the deletions, their intervals, detectable gains and largest differences are not given; they stay in `~/gtm-work/gp-starts/`.
