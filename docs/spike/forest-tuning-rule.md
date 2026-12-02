# Random forest tuning rule (fixed before any forest is trained)

Committed 2026-11-29, before any forest was fit. Changing it after results exist needs a new dated
section saying why; the original text stays.

## Data
- **2008–09 development block only** (`split_blocks(df, seed=0)`, 31,304 customers). The test block
  and 2010 stay closed.
- Target: `y == "yes"`.
- **Features:**
  - customer attributes: `age`, `job`, `marital`, `education`, `default`, `housing`, `loan`,
    `previous`, `poutcome`, `never_contacted`;
  - the contact type `contact` (cellular or telephone, known before the call);
  - the month label `campaign_type` (mass or targeted, known in advance).
- **Excluded:**
  - `duration`, which is only known after the call;
  - `campaign`, the number of calls in this campaign, which is only known as the campaign runs;
  - `pdays`, which is used only through `never_contacted`;
  - `month`, `day_of_week`, `year`, `period`;
  - the five economic indicators. They act as time stamps and would teach the forest which campaign
    period a row came from, not who the customer is.
- Categoricals are one-hot encoded inside a scikit-learn pipeline.

## Search
- Randomized search, **60 combinations**, seed 0, over:

  | Setting | Values |
  |---|---|
  | `max_depth` | 4, 6, 8, 12, 16, None |
  | `min_samples_leaf` | 5, 20, 50, 100, 200 |
  | `max_features` | "sqrt", 0.3, 0.5 |
  | `class_weight` | None, "balanced" |

- `n_estimators` is 300 during the search.
- **5-fold stratified cross-validation** (stratified by `campaign_type` and `y`, shuffled, seed 0).
- **Primary score: log-loss** of the probabilities, because the simulator needs honest probabilities.
  AUC and the Brier score are reported, not used to choose.

## Selection
1. Take the combination with the lowest mean cross-validated log-loss.
2. Among combinations within **one standard error** of it, take the simplest: smallest `max_depth`
   (None counts as deepest), then the largest `min_samples_leaf`.
3. **Number of trees:** refit the chosen settings with 1,000 trees and record the out-of-bag log-loss at
   50, 100, 200, 300, 500, 750 and 1,000. Take the smallest count within 0.1% of the 1,000-tree value.
4. **Calibration:** isotonic, with `CalibratedClassifierCV(cv=5)` on the development block.

## Reported
- Depth curve: the best cross-validated log-loss at each `max_depth`.
- Leaf-size curve.
- The tree-count curve.
- A calibration table: deciles of predicted vs. observed yes-rate on held-out folds.
- Feature importance, by permutation on held-out folds.

## Amendment 1 — 2026-11-29, before any forest was trained

You asked for harder tuning. The search is now **100 combinations** (seed 0) and the
cross-validation is **3 repeats of 5-fold** (`RepeatedStratifiedKFold`, seeds 0, 1, 2; still
stratified by `campaign_type` and `y`). The mean and the standard error in steps 1–2 are taken over
all 15 folds. Added: the chosen forest is refit with 5 seeds, and the mean absolute difference in
predicted probability between seeds must be under 1 percentage point.

Also added for the simulator (spec G7, approved): **20 bootstrap forests**. Each uses the chosen
settings and tree count, is trained on a bootstrap resample of the development block (seeds 0–19),
and is calibrated the same way. Simulator scenario `s` uses forest `s mod 20`.

## Amendment 2 — 2026-11-29, during the first search run, before any result was seen

How the 20 bootstrap forests are used changes. The settings and the selection rule do not.
- **No saved model files.** Each bootstrap forest predicts only the customers **left out** of its
  resample, about 37% of them; the rest are empty. A forest predicting customers it was trained on
  would overstate their probabilities. Saved: `generated/forest/bootstrap_predictions.csv.gz`.
- **The main probability per customer is out-of-fold:** from the first repeat of the 5-fold
  cross-validation, so every customer is scored by a model that never saw them. Saved:
  `generated/forest/oof_predictions.csv.gz`. The calibration table and the held-out log-loss, AUC
  and Brier scores are computed from these out-of-fold probabilities.
- The simulator uses, for scenario `s`, forest `s mod 20`, averaged over the customers that forest left out.

## Amendment 3 — 2026-11-29, a bug in this rule, found before any calibrated result was used

Step 4 said `CalibratedClassifierCV(cv=5)`. With an integer, scikit-learn splits **without
shuffling**. Our rows are in date order, so each calibrator learned on a different stretch of the
campaign: May 2008 at 3% yes vs. the targeted 2009 months. The calibrated probabilities then averaged
**19.6% against a real 9.9%**. The fix is `cv=StratifiedKFold(5, shuffle=True, random_state=seed)`;
the calibrated mean is then 10.0% (9.8% out-of-fold). The search itself is unaffected, because it
scores uncalibrated forests. A test now fails if the calibrated mean is more than 1 point from the
base rate.
