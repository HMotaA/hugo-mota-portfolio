# Brief B-008: the leak alarm and the command-line run

## Goal
Create `spike/src/generator/leak.py` and `spike/src/generator/cli.py`. All tests in `spike/tests/`
must pass (the new file is `spike/tests/test_generator_cli.py`). Do not edit tests.

## Files to read (only these; everything else you need is in this brief)
- `spike/tests/test_generator_cli.py`
- Function names only in `spike/src/generator/effects.py`, `sampling.py`, `traits.py`, `inputs.py`,
  `offers.py`, `spike/src/clustering.py` and `spike/src/profile.py`.
- **Do not read `docs/`, `sealed/` or `config/`.**

## What this does (plain words)
- **Leak alarm:** the synthetic soft data is made from hard data plus noise, so it must **not** help
  predict the **real** yes/no. We train a random forest on hard features, and another on hard + soft
  features, and compare their AUC over 5 folds. If soft data helps beyond chance, something leaked.
- **Command-line run:** generates everything for the 2008–09 development block, runs all checks, and
  writes the files.

## `spike/src/generator/leak.py`
```python
HARD_CATEGORICAL = ["job", "marital", "education", "default", "housing", "loan", "poutcome"]
HARD_NUMERIC = ["age", "previous", "never_contacted"]
SOFT_NUMERIC = ["income_eur", "buffer_months", "digital", "literacy", "liquidity_need", "trust",
                "app_logins_month", "payday_dom"]
SOFT_CATEGORICAL = ["pay_calendar", "active_hours"]
N_FOLDS = 5

def hard_features(inputs: pd.DataFrame) -> pd.DataFrame
    # concat([inputs[HARD_NUMERIC].astype(float), pd.get_dummies(inputs[HARD_CATEGORICAL], dtype=float)], axis=1)
    # .reset_index(drop=True)

def soft_features(traits: pd.DataFrame) -> pd.DataFrame
    # concat([traits[SOFT_NUMERIC].astype(float).fillna(-1.0), pd.get_dummies(traits[SOFT_CATEGORICAL], dtype=float)],
    #        axis=1).reset_index(drop=True)          (missing payday_dom -> -1.0)

def _forest(seed: int) -> RandomForestClassifier
    # RandomForestClassifier(n_estimators=300, min_samples_leaf=20, max_features="sqrt",
    #                        random_state=seed, n_jobs=-1)

def leak_alarm(inputs: pd.DataFrame, traits: pd.DataFrame, y: np.ndarray, seed: int = 0) -> dict
    # hard = hard_features(inputs); both = concat([hard, soft_features(traits)], axis=1); y as int array
    # folds = StratifiedKFold(N_FOLDS, shuffle=True, random_state=seed)
    # for train, test in folds.split(hard, y): fit _forest(seed) on hard, then a NEW _forest(seed) on both;
    #     AUC (sklearn roc_auc_score) of predict_proba[:, 1] on the test fold -> auc_hard, auc_hard_soft lists
    # diff = auc_hard_soft - auc_hard (per fold)
    # half = scipy.stats.t.ppf(0.975, N_FOLDS - 1) * diff.std(ddof=1) / sqrt(N_FOLDS)
    # return {"auc_hard": [floats], "auc_hard_soft": [floats], "mean_difference": float,
    #         "lo_95": mean - half, "hi_95": mean + half, "passed": bool(lo_95 <= 0.0)}
```

## `spike/src/generator/cli.py`
```python
def development_block(csv_path) -> pd.DataFrame
    # df = label_campaign_type(add_period(load_raw(csv_path))); dev, _ = split_blocks(df, seed=0)
    # return dev.sort_index()

def run(csv_path, out_dir, reports_dir, known_effects_path, limit: int | None = None) -> tuple[bool, dict]
    # params = load_params(); catalogue = load_offers(); dev = development_block(csv_path)
    # if limit is not None: dev = dev.iloc[:limit]
    # inputs = select_inputs(dev); traits = generate_traits(inputs, params)
    # history = generate_history(...); responses = generate_responses(...)
    # write to out_dir (create it): traits.csv.gz, history.csv.gz, responses.csv.gz  (to_csv(..., index=False))
    # meta = write_meta(out_dir, SEALED_PARAMS, params["noise_scale"], len(inputs), params["global_seed"])
    # states = states_of(inputs, traits)
    # results = recoverability(add_flags(history, history_exact(states, catalogue, params), inputs, traits, params))
    # effects = switch_off_effects(states, catalogue, params)
    # leak = leak_alarm(inputs, traits, (dev["y"] == "yes").to_numpy())
    # write known_effects_path (create its folder), indent=2:
    #     {"params_sha256": meta["params_sha256"], "switch_off": effects, "contrasts": results}
    # public = {"params_sha256": meta["params_sha256"], "n_customers": len(inputs),
    #           "recoverability": public_report(results),
    #           "leak_alarm": {"passed", "lo_95", "hi_95"} taken from leak}
    # write reports_dir/generator_checks.json (create the folder), indent=2, the `public` dict
    # passed = all(r["passed"] for r in results.values()) and leak["passed"]
    # return passed, public

def main() -> None
    # argparse: positional csv, out_dir; options --reports (default "reports"),
    #           --known-effects (default "sealed/known_effects.json"), --limit (int, default None)
    # passed, public = run(...)
    # print ONE line: "generated <n> customers; checks PASSED" or "... checks FAILED (failed: P2, D1)"
    #   (list names whose recoverability did not pass; add " (LEAK ALARM)" if the leak alarm failed)
    # raise SystemExit(0 if passed else 1)

if __name__ == "__main__":
    main()
```
Note: `dev["y"]` is used **only** by the leak alarm, which checks that the generator did NOT learn
from it. The generator itself only ever sees `select_inputs(dev)`.

## Known pitfalls
- `hard_features` and `soft_features` must `reset_index(drop=True)` so they line up row by row.
- Use a **new** forest object for each fit.
- The tests run the CLI with `--limit 800`, so small runs must not crash. Checks may fail on small
  samples; that is fine, as long as the exit code and the message match.
- Run tests from the repo root so `spike` imports work.

## Rules
- Only create `spike/src/generator/leak.py` and `spike/src/generator/cli.py`. Do not edit anything
  else.
- Use only pandas, numpy, scikit-learn, scipy and the standard library. Type hints on every function.
  One-line docstrings. No prints except the one line in `main`.
- Run `.venv/bin/python -m pytest spike/tests -q` and `.venv/bin/ruff check spike` and fix until both pass.
