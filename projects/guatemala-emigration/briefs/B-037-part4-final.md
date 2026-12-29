# Brief B-037: Part 4 final fit and department-cluster refits (exact-code brief)

## Goal
Create `src/part4_final.py` exactly as written below. The tests in `tests/test_part4_final.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_part4_final.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`.** Do not open other files in `src/`;
  this module only uses, already written: `src/part4_folds.py` (`seed6`, `fit_predict`, `inner_map`, `apply_map`)
  and `src/part4_ml.py` (`levels`, `rows`, `onehot`, `fit_mlp`).
- **Do not run anything on real data**; the judge does.

## Context
After the bake-off, the winning model is refitted on all development departments. Its intervals come from 200
refits on resampled departments; a department drawn twice must enter as two distinct departments. Each refit is
saved so a long run can resume.

## File: `src/part4_final.py` (copy exactly; end the file with a newline)
```python
"""Part 4 final fit and department-cluster refits (prereg-part4 §4-§5, §8)."""

from pathlib import Path

import numpy as np
import pandas as pd

from src import part4_folds as pf
from src import part4_ml as ml

N_REFITS = 200


def draw(b: int, n_dep: int) -> np.ndarray:
    """Resample b: default_rng(seed6(4, b, N_REFITS)).integers(0, n_dep, n_dep) (indexes the sorted departments)."""
    return np.random.default_rng(pf.seed6(4, b, N_REFITS)).integers(0, n_dep, n_dep)


def resample(frame: pd.DataFrame, idx: np.ndarray) -> pd.DataFrame:
    """Departments (sorted by code) in `idx` order; copy j gets dep = j and muni_2002 = muni_2002 * 100 + j."""
    deps = sorted(frame["dep"].unique())
    parts = []
    for j, i in enumerate(idx):
        sub = frame[frame["dep"] == deps[i]]
        parts.append(sub.assign(dep=j, muni_2002=sub["muni_2002"] * 100 + j))
    return pd.concat(parts, ignore_index=True)


def fit_full(name: str, tr: pd.DataFrame, te: pd.DataFrame, keys: list[str], workdir: Path,
             mlp_seed: int | None = None) -> np.ndarray:
    """Fit on tr and predict te; with mlp_seed the MLP is one network with that seed, else pf.fit_predict."""
    if name == "mlp" and mlp_seed is not None:
        lv = ml.levels(tr, keys)
        x, y, w = ml.rows(ml.onehot(tr, keys, lv), tr["py"].to_numpy(float), tr["ev"].to_numpy(float))
        return ml.fit_mlp(x, y, w, [mlp_seed])[0].predict_proba(ml.onehot(te, keys, lv))[:, 1]
    return pf.fit_predict(name, tr, te, keys, workdir)[0]


def final_map(name: str, frame: pd.DataFrame, keys: list[str], recalibrate: bool,
              workdir: Path) -> tuple[float, float]:
    """Recalibration map for the final fit: (0.0, 1.0) unless recalibrate, else inner_map with child 18."""
    return pf.inner_map(name, frame, keys, 18, workdir) if recalibrate else (0.0, 1.0)


def refits(name: str, frame: pd.DataFrame, target: pd.DataFrame, keys: list[str], ab: tuple[float, float],
           workdir: Path, count: int = N_REFITS) -> np.ndarray:
    """Columns b < count: fit on resample(frame, draw(b, departments)), predict target, apply ab (unless identity).

    Each column is saved as float32 `refit_{b:03d}.npy` in workdir and read back if present (resume). The MLP
    refit is one network with seed seed6(5, b, N_REFITS); other models get no seed.
    """
    n = frame["dep"].nunique()
    cols = []
    for b in range(count):
        path = workdir / f"refit_{b:03d}.npy"
        if not path.exists():
            seed = pf.seed6(5, b, N_REFITS) if name == "mlp" else None
            p = fit_full(name, resample(frame, draw(b, n)), target, keys, workdir / "tmp", seed)
            p = p if ab == (0.0, 1.0) else pf.apply_map(p, ab)
            workdir.mkdir(parents=True, exist_ok=True)
            np.save(path, p.astype(np.float32))
        cols.append(np.load(path))
    return np.column_stack(cols)
```

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.

## Rules
- Only create `src/part4_final.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_part4_final.py tests/test_r_calls.py::test_no_direct_subprocess`
  and `/opt/anaconda3/bin/python3 -m ruff check src tests`
