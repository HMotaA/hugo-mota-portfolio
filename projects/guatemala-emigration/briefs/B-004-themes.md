# Brief B-004: theme indices, shares and PC1 with a sign anchor (spec brief, with the algorithm)

## Goal
Create `src/themes.py` with the functions below. The tests in `tests/test_themes.py` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_themes.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/` or any other file in `src/`.**

## Context
Each theme is a few shares of 2002 census counts (for example, households with piped water ÷ all households).
Themes marked "pc1" are summarised by their first principal component, fitted on chosen rows only, and turned so a
named anchor share has a positive loading. Themes marked "shares" keep their shares as columns.

Imports: `json`, `pathlib.Path`, `numpy as np`, `pandas as pd`.

## Functions (exact signatures and rules)
```python
def load_config(path: Path) -> dict:
    # return json.loads(Path(path).read_text(encoding="utf-8"))["themes"]

def theme_shares(data: pd.DataFrame, spec: dict) -> pd.DataFrame:
    # For each (name, s) in spec["shares"].items(), in order:
    #   num = data[s["num"]].sum(axis=1, min_count=len(s["num"])).astype("float64")   # NaN if any input is NaN
    #   share = num / data[s["den"]].astype("float64")
    # out = pd.DataFrame of the shares, index=data.index, columns in spec order.
    # If out has any NaN: raise ValueError. Return out.

def fit_pc1(shares: pd.DataFrame, anchor: str) -> dict:
    # mean = shares.mean(); sd = shares.std(ddof=0); z = (shares - mean) / sd
    # _, s, vt = np.linalg.svd(z.to_numpy(), full_matrices=False)
    # load = pd.Series(vt[0], index=shares.columns); if load[anchor] < 0: load = -load
    # return {"mean": mean, "sd": sd, "loadings": load, "explained": float(s[0]**2 / (s**2).sum())}

def apply_pc1(shares: pd.DataFrame, fit: dict) -> pd.Series:   # may return a numpy array
    # z = (shares - fit["mean"]) / fit["sd"]      (the stored mean and sd, never the new rows')
    # return z[fit["loadings"].index].to_numpy() @ fit["loadings"].to_numpy()

def build_indices(data: pd.DataFrame, config: dict, fit_rows: pd.Series) -> tuple[pd.DataFrame, dict]:
    # out = pd.DataFrame({"muni_2002": data["muni_2002"].to_numpy()}, index=data.index); fits = {}
    # For each (theme, spec) in config.items(), in order:
    #   sh = theme_shares(data, spec)
    #   if spec["method"] == "pc1": fit = fit_pc1(sh[fit_rows], spec["anchor"]); out[theme] = apply_pc1(sh, fit);
    #                               fits[theme] = fit
    #   else: for each column name of sh: out[f"{theme}__{name}"] = sh[name]
    # return out.reset_index(drop=True), fits
```

## Known pitfalls
- `sum(axis=1)` skips NaN by default: use `min_count` as written, so a missing input stays missing and raises.
- The PC1 is fitted on `fit_rows` only, then applied to every row with the stored mean, SD and loadings.

## How to work
- Run commands from the current folder; don't `cd`.
- Fix a failing test with small targeted edits, never by rewriting the whole file.
- Keep your reasoning short: the algorithm is given; copy it.

## Rules
- Only create `src/themes.py`. Type hints on every function and a one-line docstring in the imperative mood on each
  and on the module. No prints.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_themes.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
