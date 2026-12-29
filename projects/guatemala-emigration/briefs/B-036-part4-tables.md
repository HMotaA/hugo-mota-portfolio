# Brief B-036: Part 4 published crossings (exact-code brief)

## Goal
Create `src/part4_tables.py` exactly as written below. The tests in `tests/test_part4_tables.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_part4_tables.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`.** Do not open other files in `src/`.

## Context
Part 4 publishes the model's probabilities as fixed crossings of traits (sex x age x area, and so on), for
2008-2017. A cell is shown only with at least 1,000 person-years and 10 events; then complementary suppression hides
enough other cells that no hidden one can be worked out from the rest. Intervals come from 200 refits.

## File: `src/part4_tables.py` (copy exactly; end the file with a newline)
```python
"""Part 4 published crossings (prereg-part4 §5): weighted mean probabilities, publication rule, refit intervals."""

import numpy as np
import pandas as pd

MIN_PY = 1000
MIN_EV = 10
YEARS = (2008, 2017)
AGE_GROUP = {10: "10-14", 15: "15-19", 20: "20-29", 25: "20-29", 30: "30-44", 35: "30-44", 40: "30-44",
             45: "45-59", 50: "45-59", 55: "45-59"}
CROSSINGS = {1: (["sex", "age_b"], []), 2: (["sex", "age_g"], ["area"]), 3: (["sex", "age_g"], ["ident"]),
             4: (["sex", "age_g"], ["area", "ident"]), 5: (["sex", "age_g"], ["size_b"]),
             6: (["sex", "age_g"], ["kids_b"]), 7: (["sex"], ["t"]), 8: (["sex"], ["dep"]),
             9: (["sex", "age_g"], ["school"])}


def window(cells: pd.DataFrame) -> np.ndarray:
    """Boolean mask of cells in YEARS (inclusive); 2018 is a partial year."""
    return cells["t"].between(*YEARS).to_numpy()


def group_means(cells: pd.DataFrame, preds: np.ndarray, keys: list[str]) -> tuple[pd.DataFrame, np.ndarray]:
    """Group by keys (sorted; age_g from AGE_GROUP): py, ev sums, and the py-weighted mean of each preds column.

    preds has one row per cell and k columns; returns the group frame and a (groups, k) array.
    """
    df = cells.assign(age_g=cells["age_b"].map(AGE_GROUP)) if "age_g" in keys else cells
    w = preds * cells["py"].to_numpy(float)[:, None]
    parts = pd.DataFrame(w, index=df.index).assign(**{k: df[k] for k in keys}, py=df["py"], ev=df["ev"])
    g = parts.groupby(keys, sort=True).sum()
    means = g[list(range(preds.shape[1]))].to_numpy() / g["py"].to_numpy(float)[:, None]
    return g[["py", "ev"]].reset_index(), means


def shown(agg: pd.DataFrame, rows: list[str], cols: list[str]) -> np.ndarray:
    """Publication mask: py >= MIN_PY and ev >= MIN_EV, then complementary suppression on the rows x cols layout.

    A combination absent from agg counts as hidden. In any row or column with exactly one hidden cell and another
    cell shown, hide that line's shown cell with the fewest person-years (first in order on a tie); repeat until no
    line has a single hidden cell. Returns a boolean array aligned with agg.
    """
    a = agg.assign(_c="_") if not cols else agg
    cc = cols or ["_c"]
    wide = a.pivot_table(index=rows, columns=cc, values="py", aggfunc="sum")
    ok = a.assign(ok=(a["py"] >= MIN_PY) & (a["ev"] >= MIN_EV)).pivot_table(index=rows, columns=cc, values="ok",
                                                                            aggfunc="max")
    out = wide.where(ok.fillna(False).astype(bool))
    changed = True
    while changed:
        changed = False
        for axis in (1, 0):
            lines = out if axis == 1 else out.T
            for label, line in lines.iterrows():
                if line.isna().sum() == 1 and line.notna().any():
                    col = line.dropna().idxmin()
                    if axis == 1:
                        out.loc[label, col] = np.nan
                    else:
                        out.loc[col, label] = np.nan
                    changed = True
    flat = out.stack(cc, future_stack=True).notna()
    return flat.reindex(pd.MultiIndex.from_frame(a[rows + cc])).to_numpy()


def table(cells: pd.DataFrame, p: np.ndarray, refits: np.ndarray | None, rows: list[str], cols: list[str],
          show: np.ndarray | None = None) -> pd.DataFrame:
    """One crossing over cells (already in the window): counts, observed rate, model mean, refit interval.

    Columns: rows + cols, persona_anios, eventos, tasa_observada, p_modelo, then ic_inf and ic_sup (2.5 and 97.5
    percentiles of the refit means) when refits (cells x B) is given, then mostrado. `show` overrides the mask
    (run (b) uses run (a)'s). Hidden cells have every number set to NaN.
    """
    preds = p[:, None] if refits is None else np.column_stack([p, refits])
    agg, means = group_means(cells, preds, rows + cols)
    mask = shown(agg, rows, cols) if show is None else show
    out = agg[rows + cols].copy()
    out["persona_anios"] = agg["py"].astype(float)
    out["eventos"] = agg["ev"].astype(float)
    out["tasa_observada"] = agg["ev"] / agg["py"]
    out["p_modelo"] = means[:, 0]
    if refits is not None:
        out["ic_inf"] = np.percentile(means[:, 1:], 2.5, axis=1)
        out["ic_sup"] = np.percentile(means[:, 1:], 97.5, axis=1)
    num = [c for c in out.columns if c not in rows + cols]
    out.loc[~mask, num] = np.nan
    out["mostrado"] = mask
    return out
```

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.

## Rules
- Only create `src/part4_tables.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_part4_tables.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
