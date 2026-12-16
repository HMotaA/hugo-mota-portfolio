# Rule: post-hoc model (d) tuned on municipality MAE (GT-002, T-006), committed before the run (2026-12-16)

The ds-audit of Parts 1-3 noted that boosting (d) was tuned on the inner binomial deviance, which weights
municipalities by their households, while the comparison scores the municipality-weighted MAE. This run asks one
question: **does tuning (d) on the scored metric change the verdict "no model beat (b)"?** It is labelled
**"post hoc, computed after"** everywhere it appears and never replaces the pre-registered (d).

## What is run (`src/predict_ml_posthoc.py`)

- The same 18 development folds (leave one department out), the same fold frames (`src/predict_base.py`), the same
  boosting settings (learning rate 0.05, depth 2 or 3, `min_samples_leaf` 40, up to 2,000 trees in steps of 50,
  `random_state` 0) and the same inner leave-one-department-out.
- **Only the tuning criterion changes:** for each depth and each tree count, the inner mean absolute error in
  points, pooled over every training municipality once (each municipality counted once, the score of
  `src/compare.py`).
- **Choice:** the depth and count with the lowest pooled inner MAE over the whole grid (not the pre-registered
  "first count at which 50 more trees do not help" stop, which assumes a smooth deviance curve); ties go to fewer
  trees, then depth 2. This is the setting most favourable to (d) on the scored metric, so it is the harder test of
  the verdict.
- Interval and refit exactly as the pre-registered (d): the SD of the empirical logit minus the inner held-out
  logits at the chosen setting; refit on all training departments; 90% interval.

## How it is read

- Scored with `src/compare.py`'s `scores` and `compare` (the same bootstrap seed and resamples of whole
  departments): municipality MAE, household MAE, calibration slope, 90% coverage, gain over (b) with its 95% interval.
- **"The verdict changed"** means the post-hoc (d) meets the pre-registered comparison rule (gain over (b) of at
  least 0.5 points with the interval's lower bound above 0). Otherwise the verdict held.
- Reported beside the pre-registered (d) row in `docs/results-prediction.md`, recomputed by the same code.
