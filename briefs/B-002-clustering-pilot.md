# Brief B-002: clustering pilot (are persona types stable?)

## Goal
Create `spike/src/clustering.py` with six functions, plus a command-line entry point. All tests in
`spike/tests/` must pass (the new file is `spike/tests/test_clustering.py`). Do not edit the tests.

## Context
- Reuse `load_raw` and `add_period` from `spike/src/profile.py` (already written, do not change it).
  `add_period` adds `year` (int) and `period` ("YYYY-MM").
- Real data: `data/raw/bank-additional-full.csv`, 41,188 rows. Years 2008 and 2009 hold 39,130 rows.
- **2010 is locked.** It must never appear in any output of this file.
- Columns used for clustering describe **who the customer is**, not the campaign:
  - categorical: `job`, `marital`, `education`, `default`, `housing`, `loan`, `poutcome`
  - numeric: `age`, `previous`
  - derived: `never_contacted` = 1.0 if `pdays == 999`, else 0.0
- Never used as features: `y`, `duration`, `campaign`, `month`, `day_of_week`, `contact`, `pdays`
  (only through `never_contacted`), `emp.var.rate`, `cons.price.idx`, `cons.conf.idx`, `euribor3m`,
  `nr.employed`, `year`, `period`, `campaign_type`.

## Functions (exact signatures)
```python
MASS_THRESHOLD = 1000
MIN_ARI = 0.75

def label_campaign_type(df: pd.DataFrame) -> pd.DataFrame
    # returns a NEW DataFrame with column "campaign_type":
    #   "mass" if the row's period has >= MASS_THRESHOLD rows in df, else "targeted"
    # hint: df.groupby("period")["period"].transform("size")

def split_blocks(df: pd.DataFrame, seed: int = 0) -> tuple[pd.DataFrame, pd.DataFrame]
    # input has "year", "y", "campaign_type". Keep ONLY rows with year 2008 or 2009.
    # return (dev, test): 80% / 20% using sklearn.model_selection.train_test_split with
    #   test_size=0.2, random_state=seed,
    #   stratify = campaign_type + "|" + y   (a string per row, e.g. "mass|no")
    # keep the original index (do not reset it)

def build_features(df: pd.DataFrame) -> pd.DataFrame
    # one float column per feature, same row count and index as df:
    #   "age" and "previous": standardized with df's own mean and POPULATION std (ddof=0)
    #   "never_contacted": 0.0 / 1.0
    #   one-hot columns for the 7 categoricals: pd.get_dummies(df[CATEGORICAL], dtype=float)
    #     (gives names like "job_admin.", "poutcome_success")

def stability(X: np.ndarray, k: int, n_boot: int = 10, seed: int = 0) -> float
    # reference labels: KMeans(n_clusters=k, n_init=10, random_state=seed).fit(X).labels_
    # rng = np.random.default_rng(seed); for b in range(n_boot):
    #   idx = rng.choice(len(X), int(0.8 * len(X)), replace=False)
    #   model = KMeans(n_clusters=k, n_init=10, random_state=seed + b + 1).fit(X[idx])
    #   score = adjusted_rand_score(reference_labels, model.predict(X))   # predict on ALL rows
    # return the mean score as a Python float

def choose_k(results: list[dict], min_ari: float = MIN_ARI) -> int | None
    # each dict has "k", "silhouette", "stability".
    # keep entries with stability >= min_ari; among them return the k with the highest silhouette;
    # on a silhouette tie return the smaller k; return None if no entry qualifies.

def run_pilot(df: pd.DataFrame, ks: Iterable[int] = range(4, 13), seed: int = 0,
              n_boot: int = 10) -> dict
    # df is add_period output (add campaign_type with label_campaign_type if the column is missing)
    # 1. dev, test = split_blocks(df, seed); X = build_features(dev).to_numpy()
    # 2. for each k: labels from KMeans(k, n_init=10, random_state=seed);
    #    silhouette = silhouette_score(X, labels, sample_size=5000, random_state=seed)
    #    stability  = stability(X, k, n_boot, seed)
    # 3. chosen_k = choose_k(results)
    # 4. if chosen_k is not None: refit KMeans(chosen_k, n_init=10, random_state=seed) and describe
    #    each cluster using the dev rows: {"cluster": int, "size": int, "yes_rate": float,
    #    "mean_age": float, "top_job": str (most common job), "previous_success_share": float
    #    (share with poutcome == "success")}. Otherwise clusters = [].
    # returns (all values plain Python types, JSON-serializable):
    #   {"dev_rows": int, "test_rows": int, "min_ari": MIN_ARI,
    #    "results": [{"k", "silhouette", "stability"}, ...] in the order of ks,
    #    "chosen_k": int | None, "clusters": [...],
    #    "campaign_types": {"mass": count, "targeted": count} in dev}
```
Command line: `python -m spike.src.clustering <csv_path> <output_json_path>` runs `run_pilot` with
defaults, writes indented JSON, and prints one line: `wrote <path>: chosen k <k>`.

## Known pitfalls
- **pandas 3**: text columns are a string dtype, **not** `object`. Never test `dtype == object`.
- **Stratify on `campaign_type|y` only.** Stratifying by single month fails: some months have only a
  handful of customers, and scikit-learn needs at least 2 rows per group.
- Convert numpy numbers to Python `int` / `float` before returning the report (`json.dumps` must work).
- The real-data tests run KMeans many times; the full suite takes about 10 seconds. Don't add sleeps.
- Run tests from the repo root so `spike` imports work.

## Rules
- Only create or edit `spike/src/clustering.py`. Do not edit anything else.
- Use only pandas, numpy, scikit-learn and the standard library. Type hints on every function.
  Short docstrings. Small, clearly named helpers. No print statements except in the CLI.
- Run `.venv/bin/python -m pytest spike/tests -q` and `.venv/bin/ruff check spike` and fix until both pass.
- Do **not** run the CLI on the full data (it takes minutes); the judge will.
