"""Run the five models over the 18 folds, then score, calibrate and compare (plan §5 steps 6-7, amendment 3)."""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.special import logit

from src import predict_base as pb
from src.cli import arguments
from src.predict_glmm import model_c
from src.predict_ml import model_d, model_e
from src.themes import load_config

THRESHOLD = 0.5
N_BOOT = 2000
MODELS = ["a", "b", "c", "d", "e", "e_lineal"]
SLOPE_MIN, SLOPE_MAX = 0.8, 1.2
COVER_MIN, COVER_MAX = 0.80, 0.97
WORKERS = 9
THREAD_VARS = ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"]


def run_fold(args: tuple[Any, ...]) -> tuple[pd.DataFrame, dict[str, Any]]:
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


def need_complete(pred: pd.DataFrame, columns: list[str]) -> None:
    """Raise ValueError if a prediction, count or bound is missing.

    The published predictions leave out the hidden counts (D-35). A blank count is outside every interval and drops out
    of every mean, so the scores would be other numbers, without a word.
    """
    if pred[columns].isna().any(axis=None):
        raise ValueError("a prediction, count or bound is missing; run it on the complete predictions of src.compare")


def scores(pred: pd.DataFrame) -> pd.DataFrame:
    """Per model: MAE in points (municipality- and household-weighted), calibration slope, 90% coverage.

    Raises ValueError on a missing value (need_complete).
    """
    need_complete(pred, ["pred", "lo", "hi", "y", "n"])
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
                     "calibrado": bool(SLOPE_MIN <= slope <= SLOPE_MAX and COVER_MIN <= cover <= COVER_MAX)})
    return pd.DataFrame(rows)


def compare(pred: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Improvement over (b) in pooled municipality MAE, with a 95% interval from resampling whole departments.

    Raises ValueError on a missing value (need_complete).
    """
    need_complete(pred, ["pred", "y", "n"])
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
    data_csv, geo_csv, themes_json, r_script, neighbours, out_dir = arguments(
        argv, "data_csv geo_csv themes_json r_script neighbours out_dir"
    )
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
    report_text = json.dumps(notes, indent=1, sort_keys=True, allow_nan=False)
    (out / "ajustes.json").write_text(report_text + "\n", encoding="utf-8")
    print(json.dumps({"supera_b": cp.loc[cp["supera_b"], "modelo"].tolist()}))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
