"""Part 4 final fit and department-cluster refits (prereg-part4 §4-§5, §8; amendment 1, §10)."""

import os
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.special import logit

from src import part4_folds as pf
from src import part4_ml as ml
from src.fits import binomial_glm
from src.run_inputs import guard

N_REFITS = 200
FOLDS_DIR = Path("sealed/part4/bakeoff")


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


def fit_full(name: str, tr: pd.DataFrame, te: pd.DataFrame, keys: list[str], workdir: Path,  # noqa: PLR0913 - one run's inputs, passed explicitly
             mlp_seed: int | None = None) -> np.ndarray:
    """Fit on tr and predict te; with mlp_seed the MLP is one network with that seed, else pf.fit_predict."""
    if name == "mlp" and mlp_seed is not None:
        lv = ml.levels(tr, keys)
        x, y, w = ml.rows(ml.onehot(tr, keys, lv), tr["py"].to_numpy(float), tr["ev"].to_numpy(float))
        p: np.ndarray = ml.fit_mlp(x, y, w, [mlp_seed])[0].predict_proba(ml.onehot(te, keys, lv))[:, 1]
        return p
    return pf.fit_predict(name, tr, te, keys, workdir)[0]


def pooled_map(name: str, folds_dir: Path) -> tuple[float, float]:
    """Amendment 1: (a, b) of logit E[ev/py] = a + b logit p over every fold_*.parquet's held-out column `name`."""
    files = sorted(Path(folds_dir).glob("fold_*.parquet"))
    if not files:
        raise FileNotFoundError(f"no fold_*.parquet in {folds_dir}")
    d = pd.concat([pd.read_parquet(f, columns=["ev", "py", name]) for f in files], ignore_index=True)
    lp = logit(np.clip(d[name].to_numpy(float), 1e-12, 1 - 1e-12))
    a, b = binomial_glm(d["ev"].to_numpy(), d["py"].to_numpy(), sm.add_constant(lp))
    return float(a), float(b)


def final_map(name: str, frame: pd.DataFrame, keys: list[str], recalibrate: bool,
              workdir: Path) -> tuple[float, float]:
    """Return (0.0, 1.0) unless recalibrate, else pooled_map(name, FOLDS_DIR); keys and workdir are unused.

    The bake-off holds out each department of frame once, so another number of fold files means an unfinished run.
    """
    if not recalibrate:
        return (0.0, 1.0)
    found, expected = len(list(FOLDS_DIR.glob("fold_*.parquet"))), frame["dep"].nunique()
    if found != expected:
        raise RuntimeError(f"{FOLDS_DIR}: {found} fold files for {expected} departments")
    return pooled_map(name, FOLDS_DIR)


def refit(b: int, name: str, frame: pd.DataFrame, target: pd.DataFrame, keys: list[str],  # noqa: PLR0913 - one run's inputs, passed explicitly
          ab: tuple[float, float], workdir: Path) -> Path:
    """Refit b as float32 workdir/refit_{b:03d}.npy (kept if present); temp dir workdir/tmp/{b:03d}, removed once saved.

    Fit on resample(frame, draw(b, departments)), predict target, apply ab unless identity; the MLP is one network
    with seed seed6(5, b, N_REFITS), other models get no seed. Written to a part file, then renamed.
    """
    path = workdir / f"refit_{b:03d}.npy"
    if not path.exists():
        seed = pf.seed6(5, b, N_REFITS) if name == "mlp" else None
        p = fit_full(name, resample(frame, draw(b, frame["dep"].nunique())), target, keys,
                     workdir / "tmp" / f"{b:03d}", seed)
        p = p if ab == (0.0, 1.0) else pf.apply_map(p, ab)
        workdir.mkdir(parents=True, exist_ok=True)
        part = workdir / f"refit_{b:03d}.part.npy"
        np.save(part, p.astype(np.float32))
        os.replace(part, path)
        shutil.rmtree(workdir / "tmp" / f"{b:03d}", ignore_errors=True)
    return path


def refits(name: str, frame: pd.DataFrame, target: pd.DataFrame, keys: list[str], ab: tuple[float, float],  # noqa: PLR0913 - one run's inputs, passed explicitly
           workdir: Path, count: int = N_REFITS, workers: int = 1) -> np.ndarray:
    """Columns b < count from refit(b, ...), in order; workers > 1 runs the missing refits in a thread pool."""
    if workers < 1:
        raise ValueError("workers must be at least 1")
    guard(workdir, "refit_*.npy", name=name, frame=frame, target=target, keys=keys, ab=ab)
    if workers == 1:
        paths = [refit(b, name, frame, target, keys, ab, workdir) for b in range(count)]
    else:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            jobs = [pool.submit(refit, b, name, frame, target, keys, ab, workdir) for b in range(count)]
            paths = [j.result() for j in jobs]
    return np.column_stack([np.load(p) for p in paths])
