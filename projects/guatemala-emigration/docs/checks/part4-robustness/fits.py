"""Fit Part 4's side runs with the program of docs/checks/part4-replication (RULE.md).

Run from the project root: .venv/bin/python docs/checks/part4-robustness/fits.py TRAIN_CSV SCRATCH RUN...
RUN: main, sin, sens, ext, b_00 to b_19. main comes first and must pass its proof; b_01 to b_19 start at b_00's answer.
Writes SCRATCH/fit_RUN.json, one file per run, and skips a run that has one. Prints SDs only.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402

import json
import os
import time

for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[_name] = "1"

import numpy as np
import pandas as pd

sys.path[:0] = [".", "docs/checks/part4-replication"]
from fitter import Fit, Model

from src import part4_data as p4
from src.predict_base import INPUTS

STARTS = [(0.02, 0.3), (1.0, 1.0)]
LOST_SD = 0.02
PROOF = {"dep": (0.585, 0.605), "muni": (0.80, 0.825), "urban": (-0.343, -0.337)}
SD_TOL, CRITERION_TOL = 0.01, 0.01


def build(train_csv: str, cells: Path) -> tuple[Model, list[str]]:
    """Return the model of one run's cells and the names of its fixed terms."""
    d = pd.read_parquet(cells)
    keys = p4.EXTENDED if "school" in d.columns else p4.CORE
    towns = pd.read_csv(train_csv, usecols=["muni_2002", *INPUTS]).drop_duplicates()
    codes, names = [], ["(Intercept)"]
    for key in keys:
        code, levels = pd.factorize(d[key], sort=True)
        codes.append(code.astype(np.int64))
        names += [f"{key}{level}" for level in levels[1:]]
    muni, order = pd.factorize(d["muni_2002"], sort=True)
    if not towns["muni_2002"].is_unique:
        raise ValueError("a municipal input varies within a municipality")
    x = towns.set_index("muni_2002").loc[order, INPUTS].to_numpy(float)
    _, dep_of = np.unique(np.asarray(order) // 100, return_inverse=True)
    first = d.groupby("muni_2002")["dep"].first().loc[order].to_numpy()
    if not (first == np.asarray(order) // 100).all():
        raise ValueError("a municipality lies outside the department of its code")
    ev, py = d["ev"].to_numpy(float), d["py"].to_numpy(float)
    return Model(codes, muni.astype(np.int64), dep_of.astype(np.int64), x, ev, py), names + INPUTS


def pack(model: Model, fit: Fit) -> dict[str, object]:
    """Return a fit's SDs, criterion, fixed coefficients and their standard errors."""
    n = model.n_fixed
    se = np.sqrt(np.diag(np.linalg.inv(fit.hessian))[:n])
    return {"sds": list(fit.sds), "criterion": fit.criterion, "coef": fit.coef[:n].tolist(), "se": se.tolist()}


def one(train_csv: str, folder: Path, run: str) -> str:
    """Fit one run, check its starts, and write its file."""
    began = time.time()
    model, names = build(train_csv, folder / f"{run}.parquet")
    later = run.startswith("b_") and run != "b_00"
    starts = [tuple(json.loads((folder / "fit_b_00.json").read_text())["best"]["sds"])] if later else STARTS
    fits = [model.optimise(s)[0] for s in starts]
    best = max(fits, key=lambda f: f.criterion)
    for f in fits:
        far = np.abs(np.log(np.array(f.sds) / np.array(best.sds))).max()
        if far > SD_TOL or best.criterion - f.criterion > CRITERION_TOL:
            raise RuntimeError(f"{run}: the starts disagree: {[g.sds for g in fits]}")
    out: dict[str, object] = {"run": run, "names": names, "rows": len(model.events), "best": pack(model, best)}
    out["starts"] = [{"start": s, "sds": f.sds, "criterion": f.criterion} for s, f in zip(starts, fits, strict=True)]
    if run == "main":
        got = {"dep": best.sds[0], "muni": best.sds[1], "urban": float(best.coef[names.index("Urban__urbana")])}
        if any(not low <= got[k] <= high for k, (low, high) in PROOF.items()):
            raise RuntimeError(f"the proof on the main run failed: {got}")
    if not later:
        out["lost"] = pack(model, model.profile(LOST_SD, best))
    part = folder / f"fit_{run}.part"
    part.write_text(json.dumps(out) + "\n", encoding="utf-8")
    os.replace(part, folder / f"fit_{run}.json")
    return f"{run} {np.round(best.sds, 4).tolist()} {best.criterion:.2f} {time.time() - began:.0f} s"


def main(argv: list[str]) -> None:
    """Fit the runs asked for, in order."""
    folder = Path(argv[1])
    for run in argv[2:]:
        if (folder / f"fit_{run}.json").exists():
            continue
        if run != "main" and not (folder / "fit_main.json").exists():
            raise RuntimeError("the main run comes first")
        sys.stdout.write(one(argv[0], folder, run) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main(sys.argv[1:])
