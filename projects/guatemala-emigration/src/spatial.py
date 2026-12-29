"""Spatial step (prereg amendment 2 item 3): Moran's I on municipality effects; per-theme spatial sensitivity."""

import json
import os
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from src.cli import arguments
from src.fits import finite
from src.part2 import model_frame, model_specs
from src.predict_base import INPUTS
from src.rlog import run_rscript
from src.themes import load_config

SEED = 20261208
N_PERM = 999
ALPHA = 0.05
CAP_KM = 100.0
WORKERS = 6


def weights(edges: pd.DataFrame, ids: list[int], cap_km: float) -> np.ndarray:
    """Row-standardised symmetric neighbour matrix over ids, dropping edges longer than cap_km."""
    pos = {m: i for i, m in enumerate(ids)}
    e = edges[(edges["km"] <= cap_km) & edges["muni_a"].isin(pos) & edges["muni_b"].isin(pos)]
    w = np.zeros((len(ids), len(ids)))
    for a, b in zip(e["muni_a"], e["muni_b"], strict=True):
        w[pos[a], pos[b]] = w[pos[b], pos[a]] = 1.0
    if (w.sum(axis=1) == 0).any():
        alone = [m for m, total in zip(ids, w.sum(axis=1), strict=True) if total == 0]
        raise ValueError(f"municipality without neighbours: {alone}")
    weights: np.ndarray = w / w.sum(axis=1, keepdims=True)
    return weights


def moran(z: np.ndarray, w: np.ndarray) -> float:
    """Moran's I of z under weights w."""
    c = z - z.mean()
    return float(len(z) / w.sum() * (c @ w @ c) / (c @ c))


def moran_test(z: np.ndarray, w: np.ndarray, n_perm: int, seed: int) -> tuple[float, float]:
    """Moran's I and its one-sided permutation p-value (seed stream 4): (1 + #{I_perm >= I}) / (n_perm + 1)."""
    rng = np.random.default_rng(np.random.SeedSequence(seed).spawn(5)[4])
    i = moran(z, w)
    perm = np.array([moran(rng.permutation(z), w) for _ in range(n_perm)])
    return i, float((1 + (perm >= i).sum()) / (n_perm + 1))


def run_r(r_script: Path, mode: str, frame: pd.DataFrame, neighbours: Path, terms: list[str],  # noqa: PLR0913 - one run's inputs, passed explicitly
          name: str = "") -> pd.DataFrame:
    """Run the R script in one mode on a temporary copy of the frame; return its table."""
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        frame.to_csv(t / "d.csv", index=False)
        cmd = ["Rscript", str(r_script), mode, str(t / "d.csv"), str(neighbours), str(t / "o.csv"), ",".join(terms)]
        run_rscript(cmd + ([name] if name else []))
        out = pd.read_csv(t / "o.csv")
    if mode == "re":
        finite(out["re"].to_numpy(), len(frame), "municipality effects")
    else:
        finite(out[["estimado", "ee"]].to_numpy(), len(terms), "model estimates")
    return out


def main(argv: list[str]) -> int:
    """CLI: dataset geo themes neighbours r_script out_dir; writes moran.json and sensibilidad_espacial.csv."""
    given = arguments(argv, "data_csv geo_csv themes_json nb_csv r_script out_dir")
    data_csv, geo_csv, themes_json, nb_csv, r_script, out_dir = (Path(a) for a in given)
    frame = model_frame(pd.read_csv(data_csv), pd.read_csv(geo_csv), load_config(themes_json))
    edges = pd.read_csv(nb_csv)
    re = run_r(r_script, "re", frame, nb_csv, INPUTS)
    w = weights(edges, re["muni_2002"].tolist(), CAP_KM)
    i, p = moran_test(re["re"].to_numpy(), w, N_PERM, SEED)
    os.environ.update(dict.fromkeys(["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"], "1"))
    specs = model_specs()[:10]
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        sens = list(pool.map(lambda s: run_r(r_script, "sens", frame, nb_csv, s[1], s[0]), specs))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    summary = {"moran_i": round(i, 6), "p_permutacion": p, "enlaces": int((w > 0).sum() // 2), "municipios": len(w),
               "dispara": bool(p < ALPHA)}
    report_text = json.dumps(summary, indent=1, sort_keys=True, allow_nan=False)
    (out / "moran.json").write_text(report_text + "\n", encoding="utf-8")
    pd.concat(sens, ignore_index=True).to_csv(out / "sensibilidad_espacial.csv", index=False)
    print(json.dumps(summary, sort_keys=True))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
