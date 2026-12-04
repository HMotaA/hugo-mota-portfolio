# Brief B-010b: audit statistics (informative "unknown", rare levels, drift)

## Goal
Create `spike/src/audit.py` with the constants and four functions below. The tests in
`spike/tests/test_audit_b.py` must pass (`test_audit_c.py` comes later). Do not edit tests.

## Files to read (only these)
- `spike/tests/test_audit_b.py`. **Do not open other files.**

## Constants (copy exactly)
```python
TEXT_FEATURES = ["job", "marital", "education", "default", "housing", "loan", "contact", "poutcome"]
NUMERIC_FEATURES = ["age", "previous"]
NEAR_DUPLICATE_EXCLUDE = ["duration", "campaign", "month", "day_of_week", "emp.var.rate", "cons.price.idx",
                          "cons.conf.idx", "euribor3m", "nr.employed", "y", "year", "period", "campaign_type"]
MIN_POSITIVES = 30
RARE_LEVEL_ROWS = 30
```

## Functions (exact signatures)
```python
def wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]
    # Wilson 95% interval for k successes out of n. n == 0 -> (nan, nan).
    # p = k/n; centre = (p + z*z/(2n)) / (1 + z*z/n); half = z*sqrt(p(1-p)/n + z*z/(4n*n)) / (1 + z*z/n)
    # return (centre - half, centre + half) as floats

def unknown_tests(dev: pd.DataFrame) -> dict
    # For each column in TEXT_FEATURES that has any "unknown" value (skip the others):
    #   unknown = dev[col] == "unknown"; yes = dev["y"] == "yes"
    #   k1, n1 = yes&unknown count, unknown count;  k0, n0 = yes&~unknown count, ~unknown count
    #   enough = k1 >= MIN_POSITIVES and k0 >= MIN_POSITIVES
    #   p = scipy.stats.chi2_contingency([[k1, n1-k1], [k0, n0-k0]])[1] if enough else nan
    #   row: {"column", "n_unknown": n1, "yes_rate_unknown": k1/n1, "ci_unknown": wilson(k1, n1),
    #         "yes_rate_known": k0/n0, "ci_known": wilson(k0, n0), "enough_positives": enough, "p": p}
    # Holm correction over the rows with enough positives only (m = how many):
    #   sort them by p ascending; adjusted_i = min(1, (m - rank) * p_i), rank 0-based;
    #   then make it non-decreasing: p_holm = running max of adjusted values in that order
    # rows without enough positives get p_holm = nan.
    # every row: "informative" = enough_positives and p_holm < 0.05
    # return {"comparisons": m, "results": rows}   (rows in TEXT_FEATURES order)

def rare_levels(dev: pd.DataFrame, min_rows: int = RARE_LEVEL_ROWS) -> dict
    # for each TEXT_FEATURES column: levels with count < min_rows -> {col: {level: count}}; skip columns with none

def psi(dev_values, test_values, bins: int = 10) -> float
    # population stability index. Numeric: edges = unique quantiles of dev at linspace(0,1,bins+1),
    #   first edge -inf, last +inf; shares per bin with pd.cut(...).value_counts(normalize=True, sort=False).
    # Text: shares per level over the union of levels (missing level -> 0).
    # add 1e-6 to every share; return sum((t - d) * log(t / d)) as float
```

## Rules
- Only create `spike/src/audit.py`. pandas, numpy, scipy and the standard library only. Type hints,
  one-line docstrings.
- Run `.venv/bin/python -m pytest spike/tests -q --ignore=spike/tests/test_audit_c.py` and
  `.venv/bin/ruff check spike`, and fix until both pass.
