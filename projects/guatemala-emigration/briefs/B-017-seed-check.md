# Brief B-017: seed sensitivity for the GP and the Part 3 stability (exact-code brief: the rule is committed)

## Goal
Create `src/seed_check.py` exactly as written below. The tests in `tests/test_seed_check.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_seed_check.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/` or any file in `src/`.**

## Context
Two results depend on random seeds and ran on one seed only: the Gaussian process (models e and e_lineal) and the
Part 3 bootstrap stability score. This file reruns them with 3 more seeds each, using new seed streams, and scores
them with the same formulas as before. It imports existing functions from src/ (listed in the imports); do not change
them.

## File: `src/seed_check.py` (copy exactly; end the file with a newline)
```python
"""Seed sensitivity (docs/rule-seeds.md): GP (e) with 3 more seeds per fold; Part 3 ARI with 3 more streams."""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import logit
from sklearn.metrics import adjusted_rand_score

from src import gmm_types as gt
from src import predict_base as pb
from src.compare import THREAD_VARS
from src.dataset import DEPT_CODES
from src.predict_ml import model_e
from src.step9 import test_frames
from src.themes import load_config
from src.types_muni import INPUTS

GP_STREAM = 6
REPLICATES = 3
ARI_STREAMS = (6, 7, 8)
ARI_KS = (2, 3)
WORKERS = 9


def gp_seed(rep: int, index: int, count: int) -> int:
    """Seed for fold `index` of `count` in replicate `rep`: stream 6 of SeedSequence(pb.SEED)."""
    ss = np.random.SeedSequence(pb.SEED).spawn(GP_STREAM + 1)[GP_STREAM].spawn(REPLICATES)[rep]
    return int(ss.spawn(count)[index].generate_state(1)[0])


def ari_seed(stream: int, b: int) -> int:
    """Seed for bootstrap refit `b`: child b of N_BOOT spawned from stream `stream` of SeedSequence(gt.SEED)."""
    ss = np.random.SeedSequence(gt.SEED).spawn(max(ARI_STREAMS) + 1)[stream]
    return int(ss.spawn(gt.N_BOOT)[b].generate_state(1)[0])


def gp_fold(args: tuple) -> pd.DataFrame:
    """Both GP versions for one held-out department and replicate; long predictions."""
    data_csv, geo_csv, themes_json, dept, rep, seed = args
    tr, te = pb.fold_frames(pd.read_csv(data_csv), pd.read_csv(geo_csv), load_config(Path(themes_json)), dept)
    rows = []
    for linear in (False, True):
        out, _ = model_e(tr, te, seed, linear)
        rows.append(out.assign(modelo="e_lineal" if linear else "e", replica=rep, departamento=dept,
                               muni_2002=te["muni_2002"].to_numpy(), y=te["y"].to_numpy(), n=te["n"].to_numpy()))
    return pd.concat(rows, ignore_index=True)


def score(p: pd.DataFrame) -> dict:
    """MAE in points (municipality- and household-weighted), calibration slope, 90% coverage, as src/compare.py."""
    obs = p["y"] / p["n"]
    err = (100 * (p["pred"] - obs)).abs()
    slope = float(np.polyfit(logit(p["pred"]), pb.emp_logit(p["y"], p["n"]), 1)[0])
    cover = float(((obs >= p["lo"]) & (obs <= p["hi"])).mean())
    return {"mae_municipio": float(err.mean()), "mae_hogar": float(np.average(err, weights=p["n"])),
            "pendiente": slope, "cobertura_90": cover, "calibrado": bool(0.8 <= slope <= 1.2 and 0.80 <= cover <= 0.97)}


def stability_stream(x: np.ndarray, k: int, labels: np.ndarray, stream: int) -> float:
    """Median ARI of N_BOOT refits, as gt.stability, with seeds from ari_seed(stream, b)."""
    aris = []
    for b in range(gt.N_BOOT):
        seed = ari_seed(stream, b)
        idx = np.random.default_rng(seed).integers(0, len(x), len(x))
        refit = gt.fit_gmm(x[idx], k, seed, gt.N_INIT_BOOT)
        aris.append(adjusted_rand_score(labels, refit.predict(x)))
    return float(np.median(aris))


def main(argv: list[str]) -> int:
    """CLI: `gp dataset_dev geo themes out_dir` or `ari dataset_all geo themes test_json out_dir`."""
    mode, *rest = argv
    out = Path(rest[-1])
    out.mkdir(parents=True, exist_ok=True)
    if mode == "gp":
        data_csv, geo_csv, themes_json, _ = rest
        depts = sorted(pd.read_csv(data_csv)["departamento"].unique().tolist())
        jobs = [(data_csv, geo_csv, themes_json, d, r, gp_seed(r, i, len(depts)))
                for r in range(REPLICATES) for i, d in enumerate(depts)]
        os.environ.update(dict.fromkeys(THREAD_VARS, "1"))
        if WORKERS > 1:
            with ProcessPoolExecutor(max_workers=WORKERS) as pool:
                parts = list(pool.map(gp_fold, jobs))
        else:
            parts = [gp_fold(j) for j in jobs]
        pred = pd.concat(parts, ignore_index=True)
        pred.to_csv(out / "gp_predicciones.csv", index=False)
        rows = [{"replica": r, "modelo": m} | score(g) for (r, m), g in pred.groupby(["replica", "modelo"])]
        pd.DataFrame(rows).to_csv(out / "gp_puntajes.csv", index=False)
        print(json.dumps({"filas": len(rows)}))
        return 0
    data_csv, geo_csv, themes_json, test_json, _ = rest
    names = json.loads(Path(test_json).read_text(encoding="utf-8"))["test_departments"]
    codes = {DEPT_CODES[name] for name in names}
    tr, te = test_frames(pd.read_csv(data_csv), pd.read_csv(geo_csv), load_config(Path(themes_json)), codes)
    xtr, _ = pb.standardise(tr, te, INPUTS)
    rows = []
    for k in ARI_KS:
        labels = gt.fit_gmm(xtr, k, gt.child_seed(0, k - 1, len(gt.KS)), gt.N_INIT).predict(xtr)
        for s in ARI_STREAMS:
            rows.append({"k": k, "stream": s, "ari_mediana": stability_stream(xtr, k, labels, s)})
    pd.DataFrame(rows).to_csv(out / "ari.csv", index=False)
    print(json.dumps({"filas": len(rows)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.
- Do not run `python -m` on any module in `src/`; the judge runs the full data.

## Rules
- Only create `src/seed_check.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_seed_check.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
