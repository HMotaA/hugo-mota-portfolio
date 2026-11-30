# Brief B-009c: forest quality report, curves and the command-line run

## Goal
**Add** three functions to `spike/src/forest.py`, and create `spike/src/forest_cli.py`. All tests in
`spike/tests/` must pass (the new file is `spike/tests/test_forest_c.py`). Do not edit tests.

## Files to read (only these)
- `spike/tests/test_forest_c.py`
- `spike/src/forest.py` (function names only)
- **Do not open other files.** `development_block(csv_path)` is in `spike/src/generator/cli.py`.

## Add to `spike/src/forest.py`
```python
def held_out_quality(probs: np.ndarray, y: np.ndarray) -> dict
    # deciles = pd.qcut(probs, 10, labels=False, duplicates="drop")
    # table = DataFrame(decile, p=probs, y=y) grouped by decile: predicted = mean p, observed = mean y, n = size
    # return {"log_loss": log_loss(y, probs), "auc": roc_auc_score(y, probs), "brier": brier_score_loss(y, probs),
    #         "calibration": [{"decile": int, "predicted": float, "observed": float, "n": int}, ...] in decile order}

def _label(value) -> str
    # "None" if value is None or NaN; str(int(value)) if value is a float with no fraction (4.0 -> "4");
    # else str(value)

def curves(results: pd.DataFrame) -> dict
    # for col in ("max_depth", "min_samples_leaf"): labels = results[col].map(_label);
    #     best (lowest) mean_log_loss per label, groupby(..., sort=False), values as float
    # return {"by_max_depth": {...}, "by_min_samples_leaf": {...}}
```

## Create `spike/src/forest_cli.py`
```python
def run(csv_path, out_dir, report_path, n_iter=F.N_ITER, n_repeats=3, search_trees=F.SEARCH_TREES,
        tree_counts=F.TREE_COUNTS, n_forests=F.N_BOOTSTRAP_FORESTS, limit=None) -> dict
    # (import spike.src.forest as F)
    # dev = development_block(csv_path); if limit: dev = dev.sample(limit, random_state=0).sort_index()
    # X, y = F.feature_frame(dev), F.target(dev); splits = F.cv_splits(dev, n_repeats=n_repeats)
    # results = F.search(X, y, splits, F.candidates(n_iter), n_trees=search_trees)
    # chosen = F.select(results); n_trees, curve = F.tree_curve(X, y, chosen, counts=tree_counts)
    # oof = F.out_of_fold(X, y, chosen, n_trees, splits)
    # boot = F.bootstrap_predictions(X, y, chosen, n_trees, n_forests)
    # stability = F.seed_stability(X, y, chosen, n_trees)
    # write into out_dir (create it), ids = dev.index.to_numpy():
    #   oof_predictions.csv.gz: columns customer_id, p_yes
    #   bootstrap_predictions.csv.gz: customer_id, forest_00, forest_01, ... (empty where NaN)
    #   search_results.csv: the results table
    # report = {"n_customers", "n_candidates" (rows in results), "n_folds" (len(splits)), "chosen", "n_trees",
    #           "tree_curve": curve, "curves": F.curves(results), "held_out": F.held_out_quality(oof, y),
    #           "stability": stability, "base_rate": mean(y), "mean_p_yes": mean(oof)}  (plain Python types)
    # write report_path (create its folder), indent=2; return report

def main() -> None
    # argparse: positional csv, out_dir; --report (default "reports/forest.json"); run with defaults;
    # print one line: "forest: depth <d>, leaf <l>, <n> trees; held-out AUC <x.xxx>, log-loss <x.xxxx>"

if __name__ == "__main__":
    main()
```

## Known pitfalls
- `chosen["max_depth"]` may be `None`: keep it as JSON `null`.
- Run tests from the repo root.

## Rules
- Only add to `spike/src/forest.py` and create `spike/src/forest_cli.py`. Do not edit anything else.
- pandas, numpy, scikit-learn and the standard library only. Type hints, one-line docstrings, no
  prints except in `main`.
- Run `.venv/bin/python -m pytest spike/tests -q` and `.venv/bin/ruff check spike` and fix until both
  pass. **Do not run the command line on the full data** (about an hour); the judge will.
