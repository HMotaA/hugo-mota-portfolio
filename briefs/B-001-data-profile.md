# Brief B-001: data profile and year reconstruction

## Goal
Create `spike/src/profile.py` with four functions, plus a command-line entry point. All tests in
`spike/tests/test_profile.py` must pass. Do not edit the tests.

## Context
- Data: `data/raw/bank-additional-full.csv`, semicolon-separated, 41,188 rows, columns include
  `month` (lowercase 3-letter: "mar".."dec") and `y` ("yes"/"no").
- Rows are in chronological order from May 2008 to Nov 2010, but there is **no year column**.
  The year must be rebuilt: start at 2008, and add 1 each time a row's month comes **earlier in the
  calendar** than the previous row's month (e.g. "dec" then "mar").

## Functions (exact signatures)
```python
def load_raw(path: str | Path) -> pd.DataFrame
    # read the CSV with sep=";"
def add_period(df: pd.DataFrame) -> pd.DataFrame
    # returns a NEW DataFrame (do not modify the input) with two added columns:
    #   "year" (int) and "period" (str "YYYY-MM", month zero-padded)
    # raise ValueError (message must contain the word "month") for an unknown month value
def base_rates(df: pd.DataFrame) -> pd.DataFrame
    # input has "period" and "y"; returns columns exactly ["period", "customers", "yes", "yes_rate"],
    # one row per period, sorted chronologically, yes_rate = yes / customers (float)
def profile_report(df: pd.DataFrame) -> dict
    # input is the output of add_period on the full data; returns a JSON-serializable dict with keys:
    #   "rows": int
    #   "years": dict mapping year as a STRING to row count, e.g. {"2008": 27690, ...}
    #   "yes_rate": float, share of y == "yes"
    #   "leakage_columns": ["duration"]   (call length is only known after the call)
    #   "pdays_never_contacted_share": float, share of rows where pdays == 999
    #   "unknown_counts": dict column -> count of the value "unknown", for every text column that has any
    #   "base_rates": list of dicts, the base_rates() rows (use .to_dict("records"))
```
Command line: `python -m spike.src.profile <csv_path> <output_json_path>` writes the report as
indented JSON and prints one line: `wrote <path>: <rows> rows, yes rate <x.xxx>`.

## Known pitfalls
- This environment uses **pandas 3**: text columns are a string dtype, **not** `object`. Find text
  columns with `df.select_dtypes(exclude="number")`, never with `dtype == object`.
- Run tests from the repo root so `spike` imports work.

## Rules
- Only create or edit `spike/src/profile.py`. Do not edit anything else.
- Use only pandas and the standard library. Type hints on every function. Short docstrings.
- Small, clearly named helper functions; no clever one-liners; no print statements except in the CLI.
- Run `.venv/bin/python -m pytest spike/tests -q` and `.venv/bin/ruff check spike` and fix until both pass.
