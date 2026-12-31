"""Part 4 with each department left out, by the exact second program of docs/checks/fit-audit/part4.py (RULE.md).

Run from the project root: python docs/checks/part4-jackknife/run.py TRAIN_CSV CELLS_DIR SCRATCH PROCESSES RUN...
RUN: main, slopes, sin, sens, ext, b_00 to b_04. The full main fit comes first and must pass its proof.
Writes SCRATCH/fits/<fit>.json, one file per fit, and skips a fit that has one. Prints SDs only.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402

import json
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ[_name] = "1"

import numpy as np
import pandas as pd

sys.path[:0] = [".", "docs/checks/fit-audit"]
from part4 import Part4, totals

from src.part4_data import CORE, EXTENDED
from src.predict_base import INPUTS

STARTS = [(0.2, 0.4, 0.1), (1.2, 1.2, 0.6)]
THIRD = (0.6, 0.8, 0.3)
PROOF = {"dep": (0.591, 0.002), "muni": (0.818, 0.002), "urban": (-0.339, 0.001)}
SD_TOL, CRITERION_TOL, STEP_TOL, SMALL_SD = 0.01, 0.01, 1e-5, 0.05
DEPARTMENTS = 18


def cells(train_csv: Path, source: Path, folder: Path) -> None:
    """Write one run's cells in the form `Part4` reads: integer codes, and one row of inputs per municipality."""
    if (folder / "cells.npz").exists():
        return
    d = pd.read_parquet(source)
    names, codes = [], []
    for key in EXTENDED if "school" in d.columns else CORE:
        at, levels = pd.factorize(d[key], sort=True)
        codes.append(np.where(at > 0, len(names) + at - 1, -1))
        names += [f"{key}{level}" for level in levels[1:]]
    muni, order = pd.factorize(d["muni_2002"], sort=True)
    towns = pd.read_csv(train_csv, usecols=["muni_2002", "dep", *INPUTS]).drop_duplicates().set_index("muni_2002")
    if not towns.index.is_unique or towns["dep"].nunique() != DEPARTMENTS or set(d["dep"]) != set(towns["dep"]):
        raise ValueError("the municipal inputs or the departments are not those of the main run")
    folder.mkdir(parents=True, exist_ok=True)
    np.savez(
        folder / "part.npz",
        codes=np.column_stack(codes).astype(np.int16),
        muni=muni.astype(np.int32),
        py=d["py"].to_numpy(float),
        ev=d["ev"].to_numpy(float),
        dep=towns.loc[order, "dep"].to_numpy(),
        x=towns.loc[order, INPUTS].to_numpy(float),
        names=np.array(names),
    )
    os.replace(folder / "part.npz", folder / "cells.npz")


def last_step(m: Part4, log_sd: np.ndarray, chol: tuple[np.ndarray, bool]) -> float:
    """Return the largest move of one more Newton step at the answer: 0 when the gradient is 0."""
    from scipy.linalg import cho_solve  # noqa: PLC0415 - after the thread limits

    nd, nm = len(m.used), len(m.rows)
    pen = np.zeros(len(m.theta))
    pen[m.fixed : m.fixed + nd] = np.exp(-2 * log_sd[0])
    pen[m.fixed + nd : m.fixed + nd + nm] = np.exp(-2 * log_sd[1])
    if len(log_sd) > len(("dep", "muni")):
        pen[m.fixed + nd + nm :] = np.exp(-2 * log_sd[2])
    _, g_t, g_m, g_s, *_ = totals(m.codes, m.muni, m.dep, m.py, m.ev, *m.split(m.theta), m.keep)
    g = np.r_[g_t, m.place.T @ g_m]
    if m.extra:
        g = np.r_[g, g_s[m.used]]
    return float(np.abs(cho_solve(chol, g - pen * m.theta)).max())


def agree(a: dict, b: dict) -> bool:
    """Tell whether two starts reached the same answer (RULE.md)."""
    pairs = [(x, y) for x, y in zip(a["sds"], b["sds"], strict=True) if max(x, y) >= SMALL_SD]
    near = all(abs(np.log(x / y)) <= SD_TOL for x, y in pairs)
    return near and abs(a["criterion"] - b["criterion"]) <= CRITERION_TOL


def one(name: str, folder: str, left: int, slope: str) -> str:
    """Fit one model from its starts and write its file."""
    began, scratch = time.time(), Path(folder)
    path = scratch / "fits" / f"{name}.json"
    m = Part4(scratch / "cells" / name.split("__", maxsplit=1)[0], (left,) if left else (), slope)
    if len(m.used) != DEPARTMENTS - bool(left):
        raise ValueError(f"{name}: {len(m.used)} departments in the fit")
    k = 2 if slope == "none" else 3
    found = []
    for start in [*STARTS, THIRD]:
        if len(found) == len(STARTS) and agree(*found):
            break
        m.theta[:] = 0
        inside = m.keep[m.muni]
        m.theta[m.nt] = np.log(m.ev[inside].sum() / m.py[inside].sum())
        top, at, _ = m.best([np.log(np.array(start[:k]))])
        found.append({"start": start[:k], "sds": np.exp(at).tolist(), "criterion": top})
    best = max(found, key=lambda f: f["criterion"])
    at = np.log(np.array(best["sds"]))
    fit = m.at(at)
    move = last_step(m, at, fit["chol"])
    b, se = m.table(fit["chol"])
    out = {
        "fit": name, "slope": slope, "left_out": left, "names": ["(Intercept)", *m.names, *INPUTS],
        "sds": best["sds"], "criterion": fit["crit"], "coef": b.tolist(), "se": se.tolist(), "starts": found,
        "starts_agree": agree(*found[:2]), "last_step": move, "failed": not move <= STEP_TOL,
    }  # fmt: skip
    part = path.with_suffix(".part")
    part.write_text(json.dumps(out) + "\n", encoding="utf-8")
    os.replace(part, path)
    note = ("" if out["starts_agree"] else " STARTS DIFFER") + (" FAILED" if out["failed"] else "")
    return f"{name} {np.round(best['sds'], 4).tolist()} {fit['crit']:.2f} {time.time() - began:.0f} s{note}"


def prove(scratch: Path) -> None:
    """Stop unless the full main fit gives the known answer."""
    r = json.loads((scratch / "fits" / "main__00.json").read_text(encoding="utf-8"))
    got = {"dep": r["sds"][0], "muni": r["sds"][1], "urban": r["coef"][r["names"].index("Urban__urbana")]}
    if r["failed"] or any(abs(got[k] - want) > tol for k, (want, tol) in PROOF.items()):
        raise RuntimeError(f"the proof on the main run failed: {got}")
    sys.stdout.write(f"proof passed: { {k: round(v, 4) for k, v in got.items()} }\n")


def main(argv: list[str]) -> None:
    """Fit the runs asked for."""
    train_csv, source, scratch = (Path(a) for a in argv[:3])
    (scratch / "fits").mkdir(parents=True, exist_ok=True)
    cells(train_csv, source / "main.parquet", scratch / "cells" / "main")
    if not (scratch / "fits" / "main__00.json").exists():
        sys.stdout.write(one("main__00", str(scratch), 0, "none") + "\n")
    prove(scratch)
    deps = sorted(int(v) for v in np.unique(np.load(scratch / "cells" / "main" / "cells.npz")["dep"]))
    jobs = []
    for run in argv[4:]:
        if run == "slopes":
            jobs += [(f"main__slope-{s}", 0, s) for s in ["mujer", "Education", "Farm", "Urban__urbana"]]
            jobs += [(f"main__slope-{s}", 0, s) for s in INPUTS if s not in ("Education", "Farm", "Urban__urbana")]
            continue
        cells(train_csv, source / f"{run}.parquet", scratch / "cells" / run)
        jobs += [(f"{run}__{g:02d}", g, "none") for g in [0, *deps]]
    jobs = [j for j in jobs if not (scratch / "fits" / f"{j[0]}.json").exists()]
    with ProcessPoolExecutor(int(argv[3])) as pool:
        waiting = [pool.submit(one, name, str(scratch), left, slope) for name, left, slope in jobs]
        for i, done in enumerate(as_completed(waiting), 1):
            sys.stdout.write(f"{i}/{len(jobs)} {done.result()}\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main(sys.argv[1:])
