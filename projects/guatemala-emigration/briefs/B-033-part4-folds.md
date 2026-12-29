# Brief B-033: Part 4 bake-off pieces (exact-code brief)

## Goal
Create `src/part4_folds.py` exactly as written below. The tests in `tests/test_part4_folds.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_part4_folds.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`.** Do not open other files in `src/`;
  this module only uses, already written: `src/part4_ml.py` (`levels`, `codes`, `onehot`, `rows`, `fit_hgb`,
  `fit_mlp`) and the R script `src/part4_glm.R` (called with: train.csv test.csv pred.csv info.json TRUE keys).

## Context
The Part 4 bake-off fits three models per held-out department. This module fits any of the three on training cells
and predicts held-out cells, fits the pre-registered recalibration map on an inner split of training departments,
and builds the reliability table.

## File: `src/part4_folds.py` (copy exactly; end the file with a newline)
```python
"""Part 4 bake-off pieces (prereg-part4 §2-§4, §8): seeds, fit-and-predict per model, recalibration, deciles."""

import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.special import expit, logit

from src import part4_ml as ml

SEED = 20261209
N_MLP = 5
N_INNER = 3
R_SCRIPT = Path(__file__).with_name("part4_glm.R")


def seed6(stream: int, index: int, count: int) -> int:
    """Integer seed: child `index` of `count` of stream `stream` of SeedSequence(SEED).spawn(6) (prereg §8)."""
    return int(np.random.SeedSequence(SEED).spawn(6)[stream].spawn(count)[index].generate_state(1)[0])


def fit_predict(name: str, tr: pd.DataFrame, te: pd.DataFrame, keys: list[str],
                workdir: Path) -> tuple[np.ndarray, list[np.ndarray]]:
    """Fit model `name` (logistica, boosting, mlp) on tr and predict te; second item: the MLP members' predictions.

    logistica runs R_SCRIPT with the municipality random intercept through CSV files in `workdir`; boosting uses
    integer codes; mlp the one-hot encoding and N_MLP seeds (stream 2), averaging their probabilities.
    """
    if name == "logistica":
        workdir.mkdir(parents=True, exist_ok=True)
        paths = [workdir / n for n in ("tr.csv", "te.csv", "pred.csv", "info.json")]
        tr.to_csv(paths[0], index=False)
        te.to_csv(paths[1], index=False)
        subprocess.run(["Rscript", str(R_SCRIPT), *map(str, paths), "TRUE", ",".join(keys)], check=True,
                       capture_output=True)
        if not json.loads(paths[3].read_text(encoding="utf-8"))["convergio"]:
            raise RuntimeError("logistic fit did not converge")
        return pd.read_csv(paths[2])["p"].to_numpy(), []
    lv = ml.levels(tr, keys)
    py, ev = tr["py"].to_numpy(float), tr["ev"].to_numpy(float)
    if name == "boosting":
        m = ml.fit_hgb(*ml.rows(ml.codes(tr, keys, lv), py, ev), len(keys))
        return m.predict_proba(ml.codes(te, keys, lv))[:, 1], []
    seeds = [seed6(2, i, N_MLP) for i in range(N_MLP)]
    models = ml.fit_mlp(*ml.rows(ml.onehot(tr, keys, lv), py, ev), seeds)
    members = [m.predict_proba(ml.onehot(te, keys, lv))[:, 1] for m in models]
    return np.mean(members, axis=0), members


def inner_map(name: str, tr: pd.DataFrame, keys: list[str], child: int, workdir: Path) -> tuple[float, float]:
    """Recalibration map (a, b): fit on tr minus 3 departments, predict them, fit logit E[ev/py] = a + b logit p.

    The 3 departments: rng = default_rng(seed6(1, child, 19)); rng.choice(sorted departments of tr, 3, replace=False).
    """
    rng = np.random.default_rng(seed6(1, child, 19))
    val = set(rng.choice(sorted(tr["dep"].unique()), N_INNER, replace=False).tolist())
    fit, hold = tr[~tr["dep"].isin(val)], tr[tr["dep"].isin(val)]
    p, _ = fit_predict(name, fit, hold, keys, workdir)
    lp = logit(np.clip(p, 1e-12, 1 - 1e-12))
    res = sm.GLM(np.column_stack([hold["ev"], hold["py"] - hold["ev"]]), sm.add_constant(lp),
                 family=sm.families.Binomial()).fit()
    return float(res.params[0]), float(res.params[1])


def apply_map(p: np.ndarray, ab: tuple[float, float]) -> np.ndarray:
    """Recalibrated probability expit(a + b logit p)."""
    return expit(ab[0] + ab[1] * logit(np.clip(p, 1e-12, 1 - 1e-12)))


def deciles(p: np.ndarray, py: np.ndarray, ev: np.ndarray) -> pd.DataFrame:
    """Reliability table over person-year-weighted deciles of p: decile, person-years, mean p, observed rate.

    Cells sorted by p (stable); decile = min(9, floor(10 * (cumulative py - py / 2) / total py)).
    """
    order = np.argsort(p, kind="stable")
    p, py, ev = p[order], py[order], ev[order]
    mid = np.cumsum(py) - py / 2
    d = np.minimum(9, np.floor(10 * mid / py.sum())).astype(int)
    df = pd.DataFrame({"decil": d, "py": py, "pp": p * py, "ev": ev}).groupby("decil", as_index=False).sum()
    return pd.DataFrame({"decil": df["decil"], "persona_anios": df["py"], "p_media": df["pp"] / df["py"],
                         "tasa_observada": df["ev"] / df["py"]})
```

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.

## Rules
- Only create `src/part4_folds.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_part4_folds.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
