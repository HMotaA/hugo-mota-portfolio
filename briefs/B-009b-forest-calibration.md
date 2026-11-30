# Brief B-009b: tree count, calibration, stability, bootstrap and out-of-fold predictions

## Goal
**Add** the functions below to `spike/src/forest.py` (keep everything already there). The tests in
`spike/tests/test_forest_b.py` must pass (part c comes later). Do not edit tests.

## Files to read (only these)
- `spike/tests/test_forest_b.py`
- `spike/src/forest.py` (the file you extend)
- **Do not open other files.**

## Add (exact)
```python
N_BOOTSTRAP_FORESTS = 20

def tree_curve(X, y, settings: dict, counts=TREE_COUNTS, seed: int = 0) -> tuple[int, list[dict]]
    # model = make_pipeline(settings, counts[0], seed, oob=True, warm_start=True)
    # Xt = model.named_steps["pre"].fit(X).transform(X); forest = model.named_steps["forest"]
    # for n in counts: forest.set_params(n_estimators=n); forest.fit(Xt, y)     (warm start adds trees)
    #     oob = forest.oob_decision_function_[:, 1]; ok = ~np.isnan(oob)
    #     curve row {"trees": n, "oob_log_loss": log_loss(y[ok], clip(oob[ok], 1e-6, 1 - 1e-6), labels=[0, 1])}
    # chosen = the FIRST count whose oob_log_loss <= (last row's oob_log_loss) * 1.001
    # return chosen, curve

def calibrated_model(X, y, settings: dict, n_trees: int, seed: int = 0) -> CalibratedClassifierCV
    # folds = StratifiedKFold(5, shuffle=True, random_state=seed)
    # return CalibratedClassifierCV(make_pipeline(settings, n_trees, seed), method="isotonic", cv=folds).fit(X, y)

def seed_stability(X, y, settings: dict, n_trees: int, seeds=(0, 1, 2, 3, 4)) -> dict
    # preds = [calibrated_model(X, y, settings, n_trees, s).predict_proba(X)[:, 1] for s in seeds]
    # diffs = [mean(abs(p - preds[0])) for p in preds[1:]]
    # return {"mean_abs_diff": diffs (floats), "passed": max(diffs) < 0.01}

def bootstrap_predictions(X, y, settings: dict, n_trees: int, n_forests: int = N_BOOTSTRAP_FORESTS) -> np.ndarray
    # out = array (len(X), n_forests) full of NaN
    # for s in range(n_forests):
    #     idx = np.random.default_rng(s).integers(0, len(X), len(X))           (resample with replacement)
    #     left_out = np.setdiff1d(np.arange(len(X)), idx)
    #     model = calibrated_model(X.iloc[idx].reset_index(drop=True), y[idx], settings, n_trees, s)
    #     out[left_out, s] = model.predict_proba(X.iloc[left_out])[:, 1]     (ONLY customers it never saw)
    # return out

def out_of_fold(X, y, settings: dict, n_trees: int, splits: list, n_splits: int = 5) -> np.ndarray
    # probs = NaN array of len(y); for (train, test) in splits[:n_splits] (the first CV repeat covers everyone):
    #     probs[test] = calibrated_model(X.iloc[train], y[train], settings, n_trees).predict_proba(X.iloc[test])[:, 1]
    # return probs
```

## Known pitfalls
- **Never use `cv=5` in `CalibratedClassifierCV`.** An integer gives unshuffled folds, and these rows
  are in date order: the calibrated probabilities would then average about twice the real yes-rate.
  Always pass the shuffled `StratifiedKFold` above. A test checks the average.
- `warm_start=True` plus a growing `n_estimators` adds trees to the same forest. Don't refit from scratch.
- Run tests from the repo root.

## Rules
- Only edit `spike/src/forest.py`, and only by adding. Do not edit anything else.
- Use only pandas, numpy, scikit-learn and the standard library. Type hints, one-line docstrings.
- Run `.venv/bin/python -m pytest spike/tests -q --ignore=spike/tests/test_forest_c.py` and
  `.venv/bin/ruff check spike`, and fix until both pass. Do not run the full search.
