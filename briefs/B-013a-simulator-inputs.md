# Brief B-013a: simulator inputs (memberships and standardized forest)

## Goal
Export, per customer of the 2008–09 development block, (1) the persona-type membership
probabilities and (2) the 20 bootstrap forests' predictions with every customer set to
`contact = cellular`, `campaign_type = targeted`. The acceptance tests are in
`spike/tests/test_simulator_export.py`. **Do not edit any test.**

## Files to read
- `spike/tests/test_simulator_export.py` (the acceptance tests).
- `spike/src/persona_types.py`: only `build_persona_types` and the imports.
- `spike/src/forest.py`: only `N_BOOTSTRAP_FORESTS` and `bootstrap_predictions`.
- `spike/src/clean.py`: only the signatures of `prepared_data` and `file_sha256`.
- **Do not read `docs/`, `sealed/`, `spike/src/generator/` or any other file.**

## How to work
- Targeted edits with the edit tool in existing files. **Never rewrite a whole existing file.**
- Create the new files with the write tool.
- Don't `cd` (the path has a space). Run commands from the current directory.

## 1. `spike/src/persona_types.py` (two new functions; one function shortened)
Add, just above `build_persona_types`:

- `fit_memberships(df: pd.DataFrame, n_types: int = N_TYPES, seed: int = 0, n_init: int = N_INIT) -> tuple[pd.DataFrame, np.ndarray]`
  - It is steps 1–5 of today's `build_persona_types`, moved unchanged: add `campaign_type`
    if missing (`label_campaign_type`); `dev, _ = split_blocks(df, seed)`; `add_type_columns`;
    `fit_vocabulary` + `encode`; `fit_model(codes, n_types, seed, n_init)`;
    `order_by_yes_rate(model.predict_proba(codes), y)` with `y` = (`dev["y"] == "yes"`) as int.
  - Returns `(dev, probs)`: `dev` with the type columns and its original index; `probs` ordered.
- `membership_table(dev: pd.DataFrame, probs: np.ndarray) -> pd.DataFrame`
  - Columns: `customer_id` (= `dev.index`), then `type_00`, `type_01`, … (two digits, one per
    column of `probs`). Rows sorted by `customer_id`, index reset to 0..n−1.

Then replace steps 1–5 inside `build_persona_types` with one line:
`dev, probs = fit_memberships(df, n_types, seed, n_init)`. Keep step 6 and the returned dict
exactly as they are. Docstrings on both new functions.

## 2. `spike/src/forest.py` (two constants, one new function, one function extended)
- Below `N_BOOTSTRAP_FORESTS = 20`, add `STANDARD_CONTACT = "cellular"` and
  `STANDARD_CAMPAIGN = "targeted"`.
- New `standardized(X: pd.DataFrame) -> pd.DataFrame`, just above `bootstrap_predictions`:
  returns a **copy** of X with column `contact` set to `STANDARD_CONTACT` and `campaign_type` set
  to `STANDARD_CAMPAIGN` for every row. Nothing else changes; the input is not modified.
- `bootstrap_predictions`: add a last keyword argument `X_predict: pd.DataFrame | None = None`.
  - If it is None, use `X`. If `len(X_predict) != len(X)`, raise `ValueError`.
  - Training is unchanged (same seeds, same bootstrap rows, trained on `X`). Only the prediction
    line changes: predict the left-out rows of `X_predict` instead of `X`.
  - Update the docstring to say so.

## 3. New package `spike/src/simulator/`
- `spike/src/simulator/__init__.py`: empty.
- `spike/src/simulator/export.py`, module docstring saying it reads only real data and the forest
  report, and never imports the generator or reads the sealed folder. Imports: `argparse`, `json`,
  `os`, `typing.Any`, `pandas as pd`, `from spike.src import forest as F`,
  `from spike.src.clean import file_sha256, prepared_data`,
  `from spike.src.persona_types import N_INIT, N_TYPES, fit_memberships, membership_table`.
  **It must not import anything from `spike.src.generator`** (a test checks this).

### `run_export(csv_path: str, out_dir: str, forest_report_path: str, n_types: int = N_TYPES, n_init: int = N_INIT, n_forests: int = F.N_BOOTSTRAP_FORESTS) -> dict[str, Any]`
In this order:
1. Read the forest report JSON: `settings = report["chosen"]`, `n_trees = report["n_trees"]`.
2. `dev, probs = fit_memberships(prepared_data(csv_path), n_types, 0, n_init)`;
   `memberships = membership_table(dev, probs)`.
3. `dev = dev.sort_index()`; `X, y = F.feature_frame(dev), F.target(dev)`;
   `boot = F.bootstrap_predictions(X, y, settings, n_trees, n_forests, X_predict=F.standardized(X))`.
4. Forest table: columns `customer_id` (= `dev.index`) then `forest_00`, `forest_01`, … (two
   digits), values from `boot`.
5. `os.makedirs(out_dir, exist_ok=True)`; write `memberships.csv.gz` (`index=False`) and
   `standardized_forest.csv.gz` (`index=False`, `na_rep=""`).
6. Write `meta.json` (indent 2) and return the same dict:
   `{"synthetic": False, "n_customers": len(dev), "n_types": n_types, "n_init": n_init,
   "n_forests": n_forests, "standard": {"contact": F.STANDARD_CONTACT, "campaign_type":
   F.STANDARD_CAMPAIGN}, "forest_settings": settings, "n_trees": n_trees,
   "source_sha256": file_sha256(csv_path)}`.

### `main() -> None`
argparse: positional `csv`, positional `out_dir`, option `--forest-report` (default
`reports/forest.json`). Call `run_export(args.csv, args.out_dir, args.forest_report)` with exactly
these three positional arguments, then print exactly:
`simulator inputs: {n_customers} customers, {n_types} types, {n_forests} standardized forests -> {out_dir}`.
End the file with `if __name__ == "__main__": main()`.

## Rules
- Type hints and a docstring on every new function. Lines ≤ 110 characters.
- Run `.venv/bin/python -m pytest spike/tests -q`, `.venv/bin/ruff check spike` and
  `.venv/bin/python -m mypy spike/src`; all must pass.
- Do not run the export on the full data; the judge does that.
