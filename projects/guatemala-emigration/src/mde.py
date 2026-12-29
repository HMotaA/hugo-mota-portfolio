"""Minimum detectable effect of the comparison rule (brief B-055)."""

import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.cli import arguments
from src.compare import N_BOOT, THRESHOLD
from src.predict_base import SEED

N_SIM = 1000
POWER = 0.8
STREAM = 7
OTHERS = ["a", "c", "d", "e", "e_lineal"]


def dept_sums(pred: pd.DataFrame, model: str) -> tuple[np.ndarray, np.ndarray, float]:
    """Sum centred error differences (b minus model, points) by department in sorted order; counts; observed gain.

    Raises ValueError on a missing value: the published predictions leave out the hidden counts (D-35), and a sum that
    skips those rows gives other numbers without a word.
    """
    if pred[["pred", "y", "n"]].isna().any(axis=None):
        raise ValueError("a prediction or count is missing; run it on the complete predictions of src.compare")
    err = pred.assign(e=(100 * (pred["pred"] - pred["y"] / pred["n"])).abs())
    wide = err.pivot_table(index=["departamento", "muni_2002"], columns="modelo", values="e").reset_index()
    diff = wide["b"] - wide[model]
    gain = float(diff.mean())
    g = (diff - gain).groupby(wide["departamento"]).agg(["sum", "count"]).sort_index()
    return g["sum"].to_numpy(), g["count"].to_numpy(), gain


def thresholds(groups: dict[str, tuple[np.ndarray, np.ndarray]], seed: int, n_sim: int) -> dict[str, np.ndarray]:
    """Return per model the smallest true gain at which the rule fires in each simulated sample, and its estimate."""
    rng = np.random.default_rng(np.random.SeedSequence(seed).spawn(STREAM + 1)[STREAM])
    k = len(next(iter(groups.values()))[0])
    out = {m: np.zeros(n_sim) for m in groups}
    est = {m: np.zeros(n_sim) for m in groups}
    for s in range(n_sim):
        pick = rng.integers(0, k, k)
        boot = rng.integers(0, k, (N_BOOT, k))
        for m, (sums, counts) in groups.items():
            cs, cn = sums[pick], counts[pick]
            e0 = cs.sum() / cn.sum()
            lo = float(np.quantile(cs[boot].sum(axis=1) / cn[boot].sum(axis=1), 0.025))
            out[m][s] = max(THRESHOLD - e0, -lo)
            est[m][s] = e0
    return {m: np.stack([out[m], est[m]]) for m in groups}


def mde(t: np.ndarray) -> float:
    """Return the smallest gain at which power reaches POWER: the ceil(POWER * n)-th smallest threshold."""
    return float(np.sort(t)[math.ceil(POWER * len(t)) - 1])


def summary(pred: pd.DataFrame, seed: int, n_sim: int) -> dict[str, Any]:
    """Return the MDE, power at the observed gain and the SD of simulated estimates per model, with the settings."""
    parts = {m: dept_sums(pred, m) for m in OTHERS}
    res = thresholds({m: p[:2] for m, p in parts.items()}, seed, n_sim)
    models = {m: {"ganancia_observada": round(parts[m][2], 6),
                  "mde": round(mde(res[m][0]), 6),
                  "potencia_en_observada": round(float(np.mean(res[m][0] < parts[m][2])), 6),
                  "de_estimacion": round(float(np.std(res[m][1], ddof=1)), 6)} for m in OTHERS}
    return {"etiqueta": "computed after", "n_sim": n_sim, "n_boot": N_BOOT, "potencia": POWER, "umbral": THRESHOLD,
            "semilla": f"SeedSequence({seed}) stream {STREAM}", "modelos": models}


def main(argv: list[str]) -> int:
    """CLI: predicciones.csv out_json; writes the MDE summary."""
    pred_csv, out_json = arguments(argv, "pred_csv out_json")
    res = summary(pd.read_csv(pred_csv), SEED, N_SIM)
    Path(out_json).write_text(json.dumps(res, indent=1, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({m: v["mde"] for m, v in res["modelos"].items()}))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
