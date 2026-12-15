# Brief B-048: the gap map of plan step 10 (spec brief)

## Goal
Create `src/gap_map.py` with the constants and 4 functions plus `main` below. The tests in `tests/test_gap_map.py`
must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_gap_map.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`** or any file in `src/`.
- **Never open, print or run anything on the raw census files or the sealed and reports folders**; the judge runs
  the module.

## Context
Model (c) already predicted every municipality's share of households with an emigrant from 2002 conditions, out of
sample, with a 90% prediction interval (`pred`, `lo`, `hi`). The gap map compares the observed share `y / n` with
that prediction. A municipality is flagged `mas` (more than predicted) when its observed share is above `hi`,
`menos` when below `lo`, otherwise `ninguno`. A second flag uses a 95% interval rebuilt on the logit scale.

Each input CSV has the columns `pred, lo, hi, modelo, departamento, muni_2002, y, n` (one row per model and
municipality; models a, b, c, d, e, e_lineal). Only rows with `modelo == "c"` are used.

## Constants (copy exactly)
```python
Z90 = 1.6448536269514722
Z95 = 1.959963984540054
COLUMNS = ["muni_2002", "departamento", "conjunto", "y", "n", "observado", "predicho", "brecha", "brecha_lo",
           "brecha_hi", "marca", "marca_95"]
```

## Functions (exact signatures and rules)
```python
def load_predictions(dev_csv: str, test_csv: str) -> pd.DataFrame:
    """Model (c) rows of both files with conjunto 'desarrollo' or 'prueba', sorted by muni_2002; refuse overlaps."""
    # For (path, name) in ((dev_csv, "desarrollo"), (test_csv, "prueba")): read the CSV, keep rows with
    # modelo == "c", drop the column "modelo", add a column conjunto = name.
    # Concatenate both (ignore_index=True).
    # Raise ValueError if any muni_2002 appears more than once (within a file or across the two).
    # Raise ValueError if any n <= 0, or any of y, n, pred, lo, hi is missing (NaN).
    # Return the frame sorted by muni_2002 with a fresh 0..k-1 index.

def flag(s: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> np.ndarray:
    """'mas' where s > hi, 'menos' where s < lo, otherwise 'ninguno'."""
    # Strict comparisons: a share exactly equal to a bound is 'ninguno'. One np.where expression.

def gap_table(d: pd.DataFrame) -> pd.DataFrame:
    """Build the COLUMNS table: gap and 90% interval in points, the 90% flag, and the 95% flag from the logit scale."""
    # s = y / n; pred, lo, hi as numpy arrays.
    # eta = logit(pred); sd = (logit(hi) - logit(lo)) / (2 * Z90);
    # lo95 = expit(eta - Z95 * sd); hi95 = expit(eta + Z95 * sd)   (logit, expit from scipy.special)
    # Columns:
    #   muni_2002, departamento, conjunto, y, n  copied from d
    #   observado = 100 * s;  predicho = 100 * pred;  brecha = 100 * (s - pred)
    #   brecha_lo = 100 * (s - hi);  brecha_hi = 100 * (s - lo)
    #   marca = flag(s, lo, hi);  marca_95 = flag(s, lo95, hi95)
    # Return the frame with its columns in COLUMNS order.

def summary(t: pd.DataFrame) -> dict:
    """Count each flag at 90% and 95%, overall and by conjunto, every key present (zeros included)."""
    # keys = ["mas", "menos", "ninguno"]; for a frame x,
    # counts(x) = {col: {k: int((x[col] == k).sum()) for k in keys} for col in ("marca", "marca_95")}
    # Return {"municipios": int(len(t)), "total": counts(t),
    #         "por_conjunto": {c: counts(t[t["conjunto"] == c]) for c in ("desarrollo", "prueba")}}

def main(argv: list[str]) -> int:
    """CLI: dev_predictions_csv test_predictions_csv out_csv out_json."""
    # Raise ValueError unless len(argv) == 4.
    # t = gap_table(load_predictions(dev_csv, test_csv)); t.to_csv(out_csv, index=False)
    # Write json.dumps(summary(t), indent=1) + "\n" to out_json (utf-8). Return 0.
```
End the file with `if __name__ == "__main__": sys.exit(main(sys.argv[1:]))`.

## Known pitfalls
- Counts must be plain `int` (not numpy integers), so `json.dumps` works.
- Keep every key in `summary`, even when its count is 0.
- `brecha_lo` uses `hi` and `brecha_hi` uses `lo` (the gap is observed minus predicted).
- No prints. Imports: `json`, `sys`, `pathlib.Path`, `numpy`, `pandas`, `scipy.special` (`expit`, `logit`).

## How to work
- Create the file with the write tool, then run the checks. Fix a failing check with small targeted edits.
- Run commands from the current folder; don't `cd`. Keep your reasoning short.

## Rules
- Only create `src/gap_map.py`. No other file. Type hints and a one-line docstring on every function (the docstrings
  above, word for word). Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_gap_map.py tests/test_src_hygiene.py`
  and `/opt/anaconda3/bin/python3 -m ruff check src tests`
