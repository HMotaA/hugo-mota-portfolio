# Brief B-010c: near-duplicates, adversarial validation and the data-quality report

## Goal
**Add** to `spike/src/audit.py` (keep what is there): the constants and functions below, plus a command
line. All tests in `spike/tests/` must pass (the new file is `spike/tests/test_audit_c.py`). Do not edit tests.

## Files to read (only these)
- `spike/tests/test_audit_c.py`, and `spike/src/audit.py` (the file you extend). **Do not open other files.**
- You need: from `spike/src/clean.py`: `TEXT_COLUMNS`, `drop_exact_duplicates`, `file_sha256`,
  `prepared_data`, `validate`; from `spike/src/clustering.py`: `split_blocks(df, seed)` -> (dev, test)
  for 2008-09; from `spike/src/profile.py`: `load_raw`, `add_period`.

## Add (exact)
```python
NEAR_DUPLICATE_DEFINITIONS = {
    "customer_attributes_only": NEAR_DUPLICATE_EXCLUDE,
    "all_but_duration_campaign": ["duration", "campaign", "y", "year", "period", "campaign_type"],
    "all_but_duration": ["duration", "y", "year", "period", "campaign_type"],
}
LOOK_ALIKE_COLUMNS = ["age", "job", "marital", "education", "default", "housing", "loan", "contact", "previous",
                      "poutcome", "pdays"]

def near_duplicates_across(dev, test, exclude=NEAR_DUPLICATE_EXCLUDE) -> dict
    # cols = [c for c in dev.columns if c not in exclude]
    # keys = set of tuples of dev[cols].astype(str) rows; count test rows whose tuple is in keys
    # return {"columns": cols, "test_rows_matching_a_dev_row": count}

def adversarial_auc(dev, test, seed: int = 0) -> float
    # both = pd.concat([dev, test], ignore_index=True)      # indices may overlap: never join on them
    # X = one-hot of both[TEXT_FEATURES] (pd.get_dummies, dtype=float) joined with both[NUMERIC_FEATURES] as float
    # label = 0 for dev rows, 1 for test rows
    # mean cross_val_score(RandomForestClassifier(200, min_samples_leaf=20, random_state=seed, n_jobs=-1),
    #       X.to_numpy(), label, cv=StratifiedKFold(5, shuffle=True, random_state=seed), scoring="roc_auc")

def data_quality_report(csv_path, seed: int = 0) -> dict
    # raw = load_raw(csv_path); _, dropped = drop_exact_duplicates(add_period(raw))
    # df = prepared_data(csv_path); dev, test = split_blocks(df, seed); locked = df[df["year"] == 2010]
    # psis = {c: psi(dev[c], test[c]) for c in TEXT_FEATURES + NUMERIC_FEATURES}; adv = adversarial_auc(dev, test, seed)
    # return the dict with EXACTLY these keys (see test_audit_c.py for the checked values):
    #  "source": {"files": [{"name": file name, "sha256": file_sha256(csv_path), "rows": len(raw)}],
    #             "license": "CC BY 4.0", "citation": "Moro, Cortez & Rita (2014), Decision Support Systems",
    #             "overlapping_files": ["bank-additional.csv is a random 10% of the full file: never used"]}
    #  "schema": {"passed": not validate(raw), "problems": validate(raw)}
    #  "missing": {"nan_cells": int, "sentinels": {"pdays": {"value": 999, "count": n},
    #              and for each TEXT_COLUMNS column with any "unknown": {"value": "unknown", "count": n}}}
    #  "duplicates": {"exact_dropped": len(dropped), "dropped_row_ids": dropped,
    #                 "look_alike_rows": raw.duplicated(LOOK_ALIKE_COLUMNS, keep=False).sum(),
    #                 "look_alike_columns": LOOK_ALIKE_COLUMNS}
    #  "order_and_entities": {"ordered_by": "date, May 2008 to November 2010", "entity_key": None,
    #                         "limitation": "No client id; returning clients (previous > 0) cannot be grouped."}
    #  "split": {"method": "2008-09 stratified 80/20 on campaign_type and y; 2010 locked",
    #            "reason": "2010 is the time holdout (challenge E8); macro indicators are excluded from models",
    #            "seed": seed, "rows": {"dev", "test", "locked"},
    #            "near_duplicates_across_split": {name: near_duplicates_across(dev, test, excl)[count] for each definition}}
    #  "drift": {"psi": psis, "max_psi", "adversarial_auc": adv, "passed": max_psi < 0.1 and adv < 0.6}
    #  "dev_only": {"unknown_tests": unknown_tests(dev), "rare_levels": rare_levels(dev),
    #               "leakage_dropped": ["duration", "campaign"], "base_rate": share of dev y == "yes"}
    # all values plain Python types (json.dumps must work)

def main() -> None
    # argparse: positional csv; --out (default "reports/data_quality.json"); write indent=2 (create folder);
    # print one line: f"wrote {out}: schema {'passed' or 'FAILED'}, {n} duplicates dropped, drift {'passed' or 'FAILED'}"

if __name__ == "__main__":
    main()
```

## Rules
- Only edit `spike/src/audit.py` (add only). pandas, numpy, scipy, scikit-learn and the standard
  library only. Type hints, one-line docstrings.
- Run `.venv/bin/python -m pytest spike/tests -q` and `.venv/bin/ruff check spike`, and fix until both pass.
