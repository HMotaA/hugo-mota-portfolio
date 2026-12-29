# Brief B-029: Part 4 model frame (exact-code brief)

## Goal
Create `src/part4_data.py` exactly as written below. The tests in `tests/test_part4_data.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_part4_data.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`.** Do not open other files in `src/`;
  this module only uses, already written: `src/predict_base.py` (`EARLIER`, `INPUTS`) and `src/themes.py`
  (`build_indices(data, config, fit_rows)`).

## Context
Part 4 fits models on person-year cells. This module adds to each cell its municipality's 12 inputs from 2002 (the
same as Part 2), fitted and standardised on the development municipalities only, and collapses the cells to the core
model's keys (or the extended model's, which adds schooling).

## File: `src/part4_data.py` (copy exactly; end the file with a newline)
```python
"""Part 4 model frame (design-part4 §2): person-year cells joined to the 12 municipal 2002 inputs."""

import pandas as pd

from src.predict_base import EARLIER, INPUTS
from src.themes import build_indices

CORE = ["sex", "age_b", "t", "area", "ident", "size_b", "kids_b"]
EXTENDED = [*CORE, "school"]
GEO = ["dist_capital_km", "dist_frontera_mx_km"]


def municipal_inputs(data: pd.DataFrame, geo: pd.DataFrame, config: dict, dev: pd.Series) -> pd.DataFrame:
    """Return muni_2002 and the 12 INPUTS for every row of `data`, z-scored with the development rows' mean and SD.

    The PC1 themes are fitted once on the development rows (`dev`, a boolean Series on `data`'s index); the shares,
    distances and the 1992-2002 rate are taken as they are; then every input is standardised (ddof 0) with the
    development rows only.
    """
    idx, _ = build_indices(data, config, dev)
    x = idx.merge(geo[["muni_2002", *GEO]], on="muni_2002", how="left", validate="one_to_one")
    x[EARLIER] = data[EARLIER].to_numpy()
    mask = dev.to_numpy()
    mu, sd = x.loc[mask, INPUTS].mean(), x.loc[mask, INPUTS].std(ddof=0)
    x[INPUTS] = (x[INPUTS] - mu) / sd
    return x[["muni_2002", *INPUTS]]


def collapse(cells: pd.DataFrame, keys: list[str], drop_unlisted: bool) -> pd.DataFrame:
    """Sum py and ev by dep, muni_2002 and `keys` (rows sorted by them); optionally drop unlisted households first."""
    c = cells[cells["unlisted"] == 0] if drop_unlisted else cells
    by = ["dep", "muni_2002", *keys]
    return c.groupby(by, as_index=False, observed=True)[["py", "ev"]].sum().sort_values(by, ignore_index=True)


def frame(cells: pd.DataFrame, inputs: pd.DataFrame, keys: list[str], drop_unlisted: bool) -> pd.DataFrame:
    """Collapsed cells with the municipal inputs; every municipality of the cells must have inputs."""
    c = collapse(cells, keys, drop_unlisted)
    out = c.merge(inputs, on="muni_2002", how="left", validate="many_to_one")
    if out[INPUTS].isna().any().any():
        raise ValueError("municipality without 2002 inputs")
    return out
```

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.

## Rules
- Only create `src/part4_data.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_part4_data.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
