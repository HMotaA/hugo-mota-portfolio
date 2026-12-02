# Data decisions (data-audit skill v0.3)

One line per decision: what was decided, why, and the number behind it. The machine-readable version
is `reports/data_quality.json` (`python -m spike.src.audit data/raw/bank-additional-full.csv`).

## Phase A: before the split (no outcomes)

| # | Decision | Why | Evidence |
|---|---|---|---|
| A1 | Use only `bank-additional-full.csv` (CC BY 4.0, Moro, Cortez & Rita 2014). The raw data stays out of git; its SHA-256 is recorded | `bank-additional.csv` is a random 10% of the full file, so using it as a test set would leak everything | Dataset documentation |
| A1 | No privacy scan needed | The source removed identifying attributes; the columns hold no names, IDs or exact dates | 21 documented columns |
| A2 | The schema contract is the documentation: 21 columns, allowed values, ranges and units | Any other value fails loudly | `validate()`: 0 problems |
| A3 | No imputation | There are no real missing values | 0 NaN cells |
| A3 | `pdays = 999` becomes `never_contacted`; `pdays` is never a model input | It is a sentinel, not a number of days | 39,673 rows |
| A3 | `"unknown"` is kept as its own category everywhere | It is the safe default, and for `default` the evidence says it must stay (C1) | 6 columns hold "unknown" |
| A4 | 12 exact duplicates are dropped, keeping the first copy, before the split | Otherwise 4 of the pairs would sit on both sides of the split (leakage) and 8 would count twice | Row ids in `data_quality.json` |
| A4 | Look-alike rows are kept | They are different people with the same coarse attributes | 28,155 rows share 11 attributes with another row |
| A5 | Consistency rules hold | `previous == 0` ⇔ `poutcome == "nonexistent"`; `pdays` set ⇒ `previous > 0`; `duration == 0` ⇒ `y == "no"` | 0 violations |
| A6 | Ages 17–98 are kept | They are rare but plausible | 10 customers over 90 |
| A7 | The year is rebuilt from row order **before** any row is dropped | The file is in date order | Checked by `test_prepared_data` |
| A7 | No client id is available. Recorded as a **known limitation** | Returning clients (`previous > 0`) cannot be grouped | — |

## Phase B: the split

| # | Decision | Why | Evidence |
|---|---|---|---|
| B1 | 2010 is the locked **time** holdout (the 2010 challenge, E8). Within 2008–09: a stratified 80/20 split on campaign type and outcome | A time split is the default for ordered data. The shuffled split inside 2008–09 is allowed because the five economic indicators, which encode time, are excluded from every model, and because 2010 keeps the real time test | Plan v4.3 section 2.1 |
| B2 | The test block and 2010 are loaded once, at the end | Locked | Guard in the plan, section 2.1 |
| B3 | No drift between the training and test blocks | A random split should show none, and it doesn't | Largest PSI 0.002 (pass < 0.1); adversarial AUC 0.499 (pass < 0.6) |
| B3 | Near-duplicates across the split are **reported, not failed** | With coarse columns these are look-alikes, not proven repeat people | 625 / 1,362 / 5,152 test rows match a training row under 3 definitions. **Sensitivity check (forest step, out-of-fold):** customers with a near-twin in the training block score **worse**, not better: AUC 0.716 vs. 0.734 (all but duration) and 0.686 vs. 0.741 (all but duration and campaign). So there is no sign that look-alikes inflate the scores |

## Phase C: training block only

| # | Decision | Why | Evidence |
|---|---|---|---|
| C1 | `default = "unknown"` is **informative** | Holm-corrected chi-square over 4 comparisons | 4.9% yes vs. 10.3%; p ≈ 10⁻⁴¹ |
| C1 | `education`, `housing` and `loan` "unknown" are not informative, but are kept as a category | Merging them is allowed, but gains nothing | Corrected p ≥ 0.15 |
| C1 | `job` and `marital` "unknown" are untested | Too few positives (fewer than 30) | — |
| C2 | `duration` (known only after the call) and `campaign` (known only as the campaign runs) are dropped from every model | Target leakage | Documentation |
| C2 | The economic indicators are excluded | They act as time stamps | Plan section 5 |
| C3 | Rare levels are logged, not merged. The forest uses `handle_unknown="ignore"`; LCA uses a fixed vocabulary | Merging would change meaning (`default = yes` is not "unknown") | `default = yes`: 2 rows; `illiterate`: 14 |
| C4 | Scaling per model: none for the forest; z-scores for k-means; categories and age bands for LCA | Trees are scale-invariant | `clustering.py`, `persona_types.py`, `forest.py` |
| C5 | Calibrated probabilities; log-loss as the selection score; ROC-AUC, PR-AUC and Brier reported (out-of-fold: log-loss 0.263, AUC 0.733, PR-AUC 0.311 vs. a 0.091 base rate, Brier 0.072; mean prediction = base rate). The calibration folds are shuffled | The simulator uses the probability itself. Unshuffled folds on date-ordered rows had doubled the probabilities | Forest rule, amendment 3 |

**Deliberately not changed:** look-alike rows, "unknown" categories, rare levels and plausible
extreme ages.
