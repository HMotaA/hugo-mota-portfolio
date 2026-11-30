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
