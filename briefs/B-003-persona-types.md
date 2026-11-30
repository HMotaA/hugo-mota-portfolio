# Brief B-003: persona types with latent class analysis

## Goal
Create `spike/src/persona_types.py` with seven functions, plus a command-line entry point. All tests
in `spike/tests/` must pass (the new file is `spike/tests/test_persona_types.py`). Do not edit the tests.

## Context
- A method comparison picked **latent class analysis** (LCA) with **12 types** and **10 random
  starts** (see `docs/spike/clustering-selection-rule.md`). LCA is a statistical model for categorical
  data. Each customer gets a **probability for every type** (blended membership), not just one label.
- Library: StepMix (`from stepmix.stepmix import StepMix`), already installed. Its model has
  `.fit(codes)` and `.predict_proba(codes)`; `codes` is a 2-D numpy array of integer category codes.
- Reuse from existing files (do not change them):
  - `load_raw`, `add_period` from `spike/src/profile.py`
  - `label_campaign_type`, `split_blocks` from `spike/src/clustering.py`. `split_blocks(df, seed)`
    returns `(dev, test)` for 2008-09 only. **Use only `dev`. Never use `test`, and never 2010.**

## Constants (exact values)
```python
N_TYPES = 12
N_INIT = 10
AGE_BINS = [16, 24, 34, 44, 54, 64, 120]
AGE_LABELS = ["17-24", "25-34", "35-44", "45-54", "55-64", "65+"]
TYPE_COLUMNS = ["job", "marital", "education", "default", "housing", "loan", "poutcome",
                "age_band", "never_contacted"]
```

## Functions (exact signatures)
```python
def add_type_columns(df: pd.DataFrame) -> pd.DataFrame
    # returns a NEW DataFrame with two added text columns:
    #   "age_band": pd.cut(df["age"], bins=AGE_BINS, labels=AGE_LABELS).astype(str)
    #               (pd.cut includes the right edge: 24 -> "17-24", 25 -> "25-34", 65 -> "65+")
    #   "never_contacted": "yes" if pdays == 999, else "no"

def fit_vocabulary(df: pd.DataFrame) -> dict[str, list[str]]
    # for each column in TYPE_COLUMNS: the sorted list of its distinct values as strings

def encode(df: pd.DataFrame, vocabulary: dict[str, list[str]]) -> np.ndarray
    # integer matrix, shape (rows, len(TYPE_COLUMNS)), column order = TYPE_COLUMNS;
    # each value -> its position in vocabulary[column].
    # raise ValueError whose message contains the COLUMN NAME if a value is not in the vocabulary.

def fit_model(codes: np.ndarray, n_types: int = N_TYPES, seed: int = 0,
              n_init: int = N_INIT) -> StepMix
    # StepMix(n_components=n_types, measurement="categorical", n_init=n_init,
    #         random_state=seed, max_iter=1000, verbose=0, progress_bar=0).fit(codes)

def order_by_yes_rate(probs: np.ndarray, y: np.ndarray) -> np.ndarray
    # probs: (rows, types) membership probabilities; y: 0/1 array.
    # Each row's main type = argmax. Compute each type's yes-rate among its main-type rows
    # (a type with no rows gets -1.0). Return probs with its COLUMNS reordered so type 0 has the
    # lowest yes-rate and the last type the highest. Use np.argsort(rates, kind="stable").

def profile_types(df: pd.DataFrame, probs: np.ndarray) -> list[dict]
    # main type = probs.argmax(axis=1). One dict per type that has at least one row, in type order:
    #   "type": int, "size": int, "share": size / len(df),
    #   "yes_rate": share of y == "yes", "median_age": float,
    #   "top_job": most common job (the NAME), "top_job_share": its share within the type,
    #   "married_share": share marital == "married",
    #   "university_share": share education == "university.degree",
    #   "previous_success_share": share poutcome == "success",
    #   "mean_membership": mean of probs[row, type] over the type's rows
    # All values plain Python int / float / str.

def build_persona_types(df: pd.DataFrame, n_types: int = N_TYPES, seed: int = 0,
                        n_init: int = N_INIT) -> dict
    # df = add_period output. Steps:
    # 1. add campaign_type with label_campaign_type if the column is missing
    # 2. dev, _ = split_blocks(df, seed); dev = add_type_columns(dev)
    # 3. vocabulary = fit_vocabulary(dev); codes = encode(dev, vocabulary)
    # 4. model = fit_model(codes, n_types, seed, n_init)
    # 5. y = 0/1 array of dev["y"] == "yes"; probs = order_by_yes_rate(model.predict_proba(codes), y)
    # 6. top = probs.max(axis=1)
    # return {
    #   "method": "latent class analysis (StepMix)", "n_types": n_types, "seed": seed,
    #   "n_init": n_init, "dev_rows": int,
    #   "membership": {"mean_top_probability": mean of top, "share_blended": share of top < 0.6},
    #   "types": profile_types(dev, probs),
    # }
```
Command line: `python -m spike.src.persona_types <csv_path> <output_json_path>` runs
`build_persona_types` with defaults, writes indented JSON, and prints one line:
`wrote <path>: <number of types> types`.

## Known pitfalls
- **pandas 3**: text columns are a string dtype, **not** `object`. Never test `dtype == object`.
- `pd.cut` returns a categorical; call `.astype(str)` so the column is plain text.
- `value_counts()` gives counts as values and names as the **index**: the top job is
  `value_counts().index[0]`, not `.iloc[0]` (that is the count; a past brief got this wrong).
- Pass `progress_bar=0` and `verbose=0` to StepMix, or it prints progress bars.
- Convert numpy numbers to Python `int` / `float` before returning (`json.dumps` must work).
- Run tests from the repo root so `spike` imports work.

## Rules
- Only create or edit `spike/src/persona_types.py`. Do not edit anything else.
- Use only pandas, numpy, stepmix, scikit-learn and the standard library. Type hints on every
  function. Short docstrings. Small, clearly named helpers. No print statements except in the CLI.
- Run `.venv/bin/python -m pytest spike/tests -q` and `.venv/bin/ruff check spike` and fix until both pass.
- Do **not** run the CLI on the full data (it takes several minutes); the judge will.
