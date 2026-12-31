# Did the Gaussian processes of finding 1 stop short when a department is left out?

**Exploratory, computed after.** This closes a gap that [`finding3`](../finding3/README.md) declared. The rule ([RULE.md](RULE.md), commit 2fda0dfc) was first committed as 60ff5b98 on another branch, before any result here, and copied to this one afterwards; both are only on the author's computer. The public copy, with its amendment, was made on 2026-12-28. The public history was condensed, so it cannot show that order ([why](../../../CHANGELOG.md#2026-12-27-about-this-days-history)). 266 municipalities in
the 18 development departments. The 4 test departments and every sealed file stayed closed. No department is named.

## Answer

- **Some fits did stop short, and no verdict changes.** In the worlds without one department, 38 of the 306 fits had a better answer: 19 of 153 for (e) and 19 of 153 for (e-linear).
- **With every fit at the best answer found, the number of deletions that pass is the same:** (e) in 1 of 18, still weak, and (e-linear) in 0 of 18. By the table of the rule, "nothing changes, and the gap is closed".
- **Finding 1 is as fragile as before.** That rests on boosting (d), which was not refitted here. This check could not make the finding firm.

## The numbers

Gains over (b), earlier emigration only, in points of mean absolute error. Each department in turn leaves the training sets and the score. Counts and gains are in `verdicts.csv`.

| Model | Search | Gain, all 18 | Passes in |
|---|---|---|---|
| (e) | the study's | −0.5 | 1 of 18, weak |
| (e) | best found | −0.5 | **1 of 18, weak** |
| (e-linear) | the study's | 0.3 | 0 of 18 |
| (e-linear) | best found | 0.3 | **0 of 18** |

**Passes:** a gain of at least 0.5 points and the bootstrap interval above 0. **Weak:** the stricter interval holds 0. finding3 gives the ranges over the deletions for the first fits. At the best fits single gains move somewhat; this page gives the counts only.

| Model | Fits | Stopped short | Best answer missed by one half of the starts |
|---|---|---|---|
| (e), all 18 departments | 18 | 2 | 0 |
| (e), without one department | 153 | 19 | 0 |
| (e-linear), all 18 departments | 18 | 0 | 0 |
| (e-linear), without one department | 153 | 19 | 1 |

"Stopped short" means more than 0.1 units of log marginal likelihood below the best answer found. The two short fits with all 18 departments were already known (`docs/checks/fit-audit/`).

## Is the search enough?

- **Two halves of the starts, 100 each, give the same count of passing deletions,** and the same deletions. They miss the best answer in 1 of the 342 fits.
- In 2 fits fewer than 5 of the 200 random starts reached the best answer, so 400 more were run. After that none was under 5.
- "Best" means the best found. A better answer that no start reached cannot be ruled out.

## What uses these fits

finding3's challengers M and S contain both models. At the best fits neither passes: M gains 0.2 (0.0 to 0.4) and S 0.5 (−0.1 to 1.0), against 0.2 (0.0 to 0.4) and 0.5 (−0.2 to 1.0) before (`challengers.csv`).

## Methods, by exact name

- **Model:** Gaussian process regression on the empirical logit: a constant times a radial basis function (RBF) kernel with one length scale per input, white noise, and the known binomial noise of each municipality. (e-linear) takes out a least-squares line
  on earlier emigration first. All as in `src/predict_ml.py`.
- **Search:** maximum log marginal likelihood on the training data, by L-BFGS-B with the exact gradient, from the study's answer and 200 random starts on the log scale (100 in the range of `fit-audit/gp.py`, 100 over all that the study allows).
  No held-out score was read to choose.
- **Score:** as in finding3: leave-one-department-out cross-validation; percentile cluster bootstrap, 2,000 resamples of departments; delete-one-department jackknife with Student's t; smallest gain by simulation.

## Checks

- **The published numbers came back first:** errors, gains, intervals and detectable gains with all 18 departments, and finding3's rows for both models. The study's own search, repeated, gives the predictions on record in all 342 fits (largest difference 1e-16).
- **The likelihood** is written again for speed (`fast.py`). It equals scikit-learn's at every answer used (1e-13). Predictions come from scikit-learn.
- **The study's `src/compare.py`** gives the same gains and intervals in all 36 deletions at the best fits (1e-15), and the same count that pass.
- **It can fail:** on made-up data a fit left at "all noise" is called short, and a well-searched one is not (`tests/test_gp_starts.py`).

## Not done, and limits

- finding3's fits of both models on its two new targets (72 fits) were not searched again.
- Model (c) stays refitted for 2 of the 18 deletions only.
- The full-data results at the best fits were known before the rule, which says so.
- Before the rule, one fit was climbed about 30 times to measure time; only likelihoods were seen.
- The 2 new rows in `docs/checks/fit-audit/fits.csv`, one per model, are in the totals of that check's page.
- The tables give less than the rule promised: Amendment 1, written after the results, says what is left out.
- 18 deletions are 18 chances: one that passes can come by chance (finding3, section 1).

## What changed on other pages

`docs/checks/finding3/README.md` (the labels of two rows, the note under them and "Not finished") and one sentence in `docs/results-prediction.md`. No published number changed.

## Files

`fast.py` (likelihood), `run.py` (the search: `full`, then `pairs`), `read.py` (scores and tables). Tables: `verdicts.csv`, `search.csv`, `challengers.csv`. Settings, predictions and results by deletion stay in `~/gtm-work/gp-starts/`, outside the repository.
To repeat, finding3's own saved fits (`~/gtm-work/finding3/folds`) are needed.
