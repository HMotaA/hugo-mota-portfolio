# Brief B-009a: random forest features, CV splits, search and selection

## Goal
Create `spike/src/forest.py` with the constants and functions below. The tests in
`spike/tests/test_forest_a.py` must pass (parts b and c come later). Do not edit tests.

## Files to read (only these)
- `spike/tests/test_forest_a.py`
- **Do not open other files.** You need only: the rows come from
  `spike.src.generator.cli.development_block(csv_path)` (a DataFrame of real customers with columns
  `job, marital, education, default, housing, loan, poutcome, contact, campaign_type, age, previous,
  pdays, y`, in date order).

## Constants (copy exactly)
```python
CATEGORICAL = ["job", "marital", "education", "default", "housing", "loan", "poutcome", "contact", "campaign_type"]
NUMERIC = ["age", "previous", "never_contacted"]
GRID = {
    "max_depth": [4, 6, 8, 12, 16, None],
    "min_samples_leaf": [5, 20, 50, 100, 200],
    "max_features": ["sqrt", 0.3, 0.5],
    "class_weight": [None, "balanced"],
}
N_ITER = 100
SEARCH_TREES = 300
TREE_COUNTS = [50, 100, 200, 300, 500, 750, 1000]
```

## Functions (exact signatures)
```python
def feature_frame(dev: pd.DataFrame) -> pd.DataFrame
    # out = dev[CATEGORICAL].astype(str).copy(); out["age"] = dev["age"] as float;
    # out["previous"] = dev["previous"] as float; out["never_contacted"] = (dev["pdays"] == 999) as float
    # return out.reset_index(drop=True)          columns in order CATEGORICAL + NUMERIC

def target(dev: pd.DataFrame) -> np.ndarray
    # (dev["y"] == "yes") as an int numpy array

def make_pipeline(settings: dict, n_trees: int, seed: int, oob: bool = False,
                  warm_start: bool = False) -> Pipeline
    # pre = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL),
    #                          ("num", "passthrough", NUMERIC)])
    # forest = RandomForestClassifier(n_estimators=n_trees, random_state=seed, n_jobs=-1, oob_score=oob,
    #                                 warm_start=warm_start, **settings)
    # return Pipeline([("pre", pre), ("forest", forest)])

def cv_splits(dev: pd.DataFrame, n_splits: int = 5, n_repeats: int = 3, seed: int = 0) -> list
    # key = (dev["campaign_type"].astype(str) + "|" + dev["y"].astype(str)).to_numpy()
    # cv = RepeatedStratifiedKFold(n_splits=n_splits, n_repeats=n_repeats, random_state=seed)
    # return list(cv.split(np.zeros(len(key)), key))     (a list of (train_idx, test_idx))

def candidates(n_iter: int = N_ITER, seed: int = 0) -> list[dict]
    # list(ParameterSampler(GRID, n_iter=n_iter, random_state=seed))

def search(X, y, splits, settings_list, n_trees=SEARCH_TREES, seed=0) -> pd.DataFrame
    # for i, settings in enumerate(settings_list):
    #     losses = log_loss(y[test], make_pipeline(settings, n_trees, seed).fit(X.iloc[train], y[train])
    #                       .predict_proba(X.iloc[test])[:, 1], labels=[0, 1])  for each (train, test) in splits
    #     row: {"candidate": i, **settings, "mean_log_loss": mean(losses),
    #           "se_log_loss": std(losses, ddof=1) / sqrt(len(losses))}
    # return pd.DataFrame(rows)

def _depth_key(depth) -> float
    # np.inf if depth is None or NaN, else depth   (unlimited depth counts as deepest)

def select(results: pd.DataFrame) -> dict
    # best = the row with the lowest mean_log_loss
    # near = rows with mean_log_loss <= best mean_log_loss + best se_log_loss      (one-standard-error rule)
    # among near, sort by _depth_key(max_depth) ascending, then min_samples_leaf DESCENDING,
    #   then mean_log_loss ascending; take the first row
    # return {k: value for k in GRID} where any None/NaN -> None, max_depth and min_samples_leaf -> int
```

## Known pitfalls
- **pandas stores None as NaN** in a column that also holds numbers, and an all-None column can become
  NaN too. `select` must return `None`, never NaN (scikit-learn rejects `class_weight=nan`).
- Use `.iloc[...]` with the index arrays from `cv_splits`; `feature_frame` resets the index.
- Run tests from the repo root so `spike` imports work.

## Rules
- Only create `spike/src/forest.py`. Do not edit anything else.
- Use only pandas, numpy, scikit-learn and the standard library. Type hints on every function.
  One-line docstrings.
- Run `.venv/bin/python -m pytest spike/tests -q --ignore=spike/tests/test_forest_b.py --ignore=spike/tests/test_forest_c.py`
  and `.venv/bin/ruff check spike`, and fix until both pass. Do not run the full search: it takes an hour.
