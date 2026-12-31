"""Seed sensitivity (docs/rule-seeds.md): GP (e) with 3 more seeds per fold; Part 3 ARI with 3 more streams."""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.special import logit
from sklearn.metrics import adjusted_rand_score

from src import gmm_types as gt
from src import predict_base as pb
from src.cli import arguments, need
from src.compare import COVER_MAX, COVER_MIN, SLOPE_MAX, SLOPE_MIN, THREAD_VARS, need_complete
from src.dataset import locked_codes
from src.predict_ml import model_e
from src.step9 import test_frames
from src.themes import load_config
from src.types_muni import INPUTS

GP_STREAM = 6
REPLICATES = 3
ARI_STREAMS = (6, 7, 8)
ARI_KS = (2, 3)
WORKERS = 9
ARGS = {
    "gp": "data_csv geo_csv themes_json out_dir",
    "ari": "data_csv geo_csv themes_json test_json out_dir",
}


def gp_seed(rep: int, index: int, count: int) -> int:
    """Seed for fold `index` of `count` in replicate `rep`: stream 6 of SeedSequence(pb.SEED)."""
    ss = np.random.SeedSequence(pb.SEED).spawn(GP_STREAM + 1)[GP_STREAM].spawn(REPLICATES)[rep]
    return int(ss.spawn(count)[index].generate_state(1)[0])


def ari_seed(stream: int, b: int) -> int:
    """Seed for bootstrap refit `b`: child b of N_BOOT spawned from stream `stream` of SeedSequence(gt.SEED)."""
    ss = np.random.SeedSequence(gt.SEED).spawn(max(ARI_STREAMS) + 1)[stream]
    return int(ss.spawn(gt.N_BOOT)[b].generate_state(1)[0])


def gp_fold(args: tuple[Any, ...]) -> pd.DataFrame:
    """Both GP versions for one held-out department and replicate; long predictions."""
    data_csv, geo_csv, themes_json, dept, rep, seed = args
    tr, te = pb.fold_frames(pd.read_csv(data_csv), pd.read_csv(geo_csv), load_config(Path(themes_json)), dept)
    rows = []
    for linear in (False, True):
        out, _ = model_e(tr, te, seed, linear)
        rows.append(out.assign(modelo="e_lineal" if linear else "e", replica=rep, departamento=dept,
                               muni_2002=te["muni_2002"].to_numpy(), y=te["y"].to_numpy(), n=te["n"].to_numpy()))
    return pd.concat(rows, ignore_index=True)


def score(p: pd.DataFrame) -> dict[str, Any]:
    """MAE in points (municipality- and household-weighted), calibration slope, 90% coverage, as src/compare.py.

    Raises ValueError on a missing value (need_complete).
    """
    need_complete(p, ["pred", "lo", "hi", "y", "n"])
    obs = p["y"] / p["n"]
    err = (100 * (p["pred"] - obs)).abs()
    slope = float(np.polyfit(logit(p["pred"]), pb.emp_logit(p["y"], p["n"]), 1)[0])
    cover = float(((obs >= p["lo"]) & (obs <= p["hi"])).mean())
    return {"mae_municipio": float(err.mean()), "mae_hogar": float(np.average(err, weights=p["n"])),
            "pendiente": slope, "cobertura_90": cover,
            "calibrado": bool(SLOPE_MIN <= slope <= SLOPE_MAX and COVER_MIN <= cover <= COVER_MAX)}


def stability_stream(x: np.ndarray, k: int, labels: np.ndarray, stream: int) -> float:
    """Median ARI of N_BOOT refits, as gt.stability, with seeds from ari_seed(stream, b)."""
    aris = []
    for b in range(gt.N_BOOT):
        seed = ari_seed(stream, b)
        idx = np.random.default_rng(seed).integers(0, len(x), len(x))
        refit = gt.fit_gmm(x[idx], k, seed, gt.N_INIT_BOOT)
        aris.append(adjusted_rand_score(labels, refit.predict(x)))
    return float(np.median(aris))


def run_gp(rest: list[str], out: Path) -> int:
    """Refit GP (e) with new seeds in every fold; write gp_predicciones.csv and gp_puntajes.csv; return the rows."""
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
    return len(rows)


def run_ari(rest: list[str], out: Path) -> int:
    """Recompute the municipality types' stability with new seed streams; write ari.csv; return the rows."""
    data_csv, geo_csv, themes_json, test_json, _ = rest
    need(data_csv)
    codes = locked_codes(test_json)
    tr, te = test_frames(pd.read_csv(data_csv), pd.read_csv(geo_csv), load_config(Path(themes_json)), codes)
    xtr, _ = pb.standardise(tr, te, INPUTS)
    rows = []
    for k in ARI_KS:
        labels = gt.fit_gmm(xtr, k, gt.child_seed(0, k - 1, len(gt.KS)), gt.N_INIT).predict(xtr)
        for s in ARI_STREAMS:
            rows.append({"k": k, "stream": s, "ari_mediana": stability_stream(xtr, k, labels, s)})
    pd.DataFrame(rows).to_csv(out / "ari.csv", index=False)
    return len(rows)


def main(argv: list[str]) -> int:
    """CLI: `gp dataset_dev geo themes out_dir` or `ari dataset_all geo themes test_json out_dir`."""
    mode = argv[0] if argv else ""
    if mode not in ARGS:
        raise ValueError(f"unknown mode {mode or '(none)'}: {' or '.join(ARGS)}")
    rest = arguments(argv[1:], ARGS[mode])
    out = Path(rest[-1])
    out.mkdir(parents=True, exist_ok=True)
    rows = run_gp(rest, out) if mode == "gp" else run_ari(rest, out)
    print(json.dumps({"filas": rows}))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
