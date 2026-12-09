# Brief B-010: scores, calibration and the comparison rule over the 18 folds (exact-code brief: every modelling choice is a pre-registered decision)

## Goal
Create `src/compare.py` exactly as written below. The tests in `tests/test_compare.py` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_compare.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/` or any file in `src/`.** These already exist: `src.predict_base` (`SEED`, `fold_frames`, `model_a`, `model_b`, `emp_logit`), `src.predict_glmm.model_c`, `src.predict_ml.model_d`, `src.predict_ml.model_e`, `src.themes.load_config`.

## Context
This file runs the five models on each of the 18 held-out departments, then scores them (mean absolute error, calibration slope, 90% coverage) and applies the pre-registered rule for beating baseline (b).

## File: `src/compare.py` (copy exactly)
```python
"""Run the five models over the 18 folds, then score, calibrate and compare (plan §5 steps 6-7, amendment 3)."""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import logit

from src import predict_base as pb
from src.predict_glmm import model_c
from src.predict_ml import model_d, model_e
from src.themes import load_config

THRESHOLD = 0.5
N_BOOT = 2000
MODELS = ["a", "b", "c", "d", "e", "e_lineal"]
WORKERS = 9
THREAD_VARS = ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"]


def run_fold(args: tuple) -> tuple[pd.DataFrame, dict]:
    """All models for one held-out department; returns long predictions and tuning notes."""
    data_csv, geo_csv, themes_json, r_script, neighbours, dept, seed = args
    data = pd.read_csv(data_csv)
    tr, te = pb.fold_frames(data, pd.read_csv(geo_csv), load_config(Path(themes_json)), dept)
    out, notes = {}, {}
    out["a"] = pb.model_a(tr, te)
    out["b"] = pb.model_b(tr, te)
    out["c"] = model_c(tr, te, Path(r_script), Path(neighbours))
    out["d"], notes["d"] = model_d(tr, te)
    out["e"], notes["e"] = model_e(tr, te, seed, False)
    out["e_lineal"], notes["e_lineal"] = model_e(tr, te, seed, True)
    rows = [o.assign(modelo=m, departamento=dept, muni_2002=te["muni_2002"].to_numpy(), y=te["y"].to_numpy(),
                     n=te["n"].to_numpy()) for m, o in out.items()]
    return pd.concat(rows, ignore_index=True), {str(dept): notes}


def scores(pred: pd.DataFrame) -> pd.DataFrame:
    """Per model: MAE in points (municipality- and household-weighted), calibration slope, 90% coverage."""
    rows = []
    for m in MODELS:
        p = pred[pred["modelo"] == m]
        obs = p["y"] / p["n"]
        err = (100 * (p["pred"] - obs)).abs()
        ol, pl = pb.emp_logit(p["y"], p["n"]), logit(p["pred"])
        slope = float(np.polyfit(pl, ol, 1)[0])
        cover = float(((obs >= p["lo"]) & (obs <= p["hi"])).mean())
        rows.append({"modelo": m, "mae_municipio": float(err.mean()),
                     "mae_hogar": float(np.average(err, weights=p["n"])),
                     "pendiente": slope, "cobertura_90": cover,
                     "calibrado": bool(0.8 <= slope <= 1.2 and 0.80 <= cover <= 0.97)})
    return pd.DataFrame(rows)


def compare(pred: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Improvement over (b) in pooled municipality MAE, with a 95% interval from resampling whole departments."""
    err = pred.assign(e=(100 * (pred["pred"] - pred["y"] / pred["n"])).abs())
    wide = err.pivot_table(index=["departamento", "muni_2002"], columns="modelo", values="e").reset_index()
    depts = np.array(sorted(wide["departamento"].unique()))
    groups = {d: wide.index[wide["departamento"] == d].to_numpy() for d in depts}
    rng = np.random.default_rng(np.random.SeedSequence(seed).spawn(2)[1])
    draws = [np.concatenate([groups[d] for d in rng.choice(depts, len(depts), replace=True)]) for _ in range(N_BOOT)]
    rows = []
    for m in [x for x in MODELS if x != "b"]:
        diff = (wide["b"] - wide[m]).to_numpy()
        boot = np.array([diff[i].mean() for i in draws])
        lo, hi = np.quantile(boot, [0.025, 0.975])
        est = float(diff.mean())
        rows.append({"modelo": m, "mejora_vs_b": est, "ic_inf": float(lo), "ic_sup": float(hi),
                     "supera_b": bool(est >= THRESHOLD and lo > 0)})
    return pd.DataFrame(rows)


def main(argv: list[str]) -> int:
    """CLI: data geo themes r_script neighbours out_dir; writes predictions, scores, comparison and notes."""
    data_csv, geo_csv, themes_json, r_script, neighbours, out_dir = argv
    depts = sorted(pd.read_csv(data_csv)["departamento"].unique().tolist())
    seeds = [int(s.generate_state(1)[0]) for s in np.random.SeedSequence(pb.SEED).spawn(4)[3].spawn(len(depts))]
    jobs = [(data_csv, geo_csv, themes_json, r_script, neighbours, d, s) for d, s in zip(depts, seeds, strict=True)]
    os.environ.update(dict.fromkeys(THREAD_VARS, "1"))  # one math thread per worker; workers inherit it
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        res = list(pool.map(run_fold, jobs))
    pred = pd.concat([r[0] for r in res], ignore_index=True)
    notes = {k: v for r in res for k, v in r[1].items()}
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    pred.to_csv(out / "predicciones.csv", index=False)
    sc, cp = scores(pred), compare(pred, pb.SEED)
    sc.to_csv(out / "puntajes.csv", index=False)
    cp.to_csv(out / "comparacion.csv", index=False)
    (out / "ajustes.json").write_text(json.dumps(notes, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"supera_b": cp.loc[cp["supera_b"], "modelo"].tolist()}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## How to work
- Write each file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.
- **Do not run `python -m src.compare` or any `main`**: the full run takes many minutes; the judge runs it.

## Rules
- Only create `src/compare.py`. No other file.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_compare.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
