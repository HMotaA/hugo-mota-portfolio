"""Scores, intervals and detectable gains of this check, written apart from src/compare.py and src/mde.py."""

import os
from pathlib import Path

os.environ.update(
    dict.fromkeys(["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"], "1")
)
import numpy as np
import pandas as pd
from scipy.stats import rankdata, t

HERE = Path("docs/checks/finding3")
WORK = Path.home() / "gtm-work" / "finding3"
MASTER = 20261208
BAR, N_BOOT, N_SIM = 0.5, 2000, 1000
RICH = ["c", "d", "e", "e_lineal"]
OTHERS = ["a", *RICH]


def weights(k: int, n_boot: int = N_BOOT) -> np.ndarray:
    """Return the published resamples of k departments as counts: one row a resample, one column a department."""
    rng = np.random.default_rng(np.random.SeedSequence(MASTER).spawn(2)[1])
    return np.stack([np.bincount(rng.choice(np.arange(k), k, replace=True), minlength=k) for _ in range(n_boot)])


def wide(pred: pd.DataFrame, target: str = "hogares_emig_2008_2018") -> pd.DataFrame:
    """Return one row a municipality: department, households, observed share, and each model's prediction.

    Counts come from the study's input table.
    """
    data = pd.read_csv("data/derived/dataset_dev.csv")[["muni_2002", "departamento", "hogares", target]]
    w = pred.pivot(index="muni_2002", columns="modelo", values="pred").reset_index()
    x = data.rename(columns={"hogares": "n", target: "y"}).merge(w, on="muni_2002", validate="one_to_one")
    if len(x) != len(data) or x.isna().any(axis=None):
        raise ValueError("a municipality has no prediction or no count")
    return x.assign(obs=x["y"] / x["n"]).sort_values(["departamento", "muni_2002"], ignore_index=True)


def sums(x: pd.DataFrame, model: str, base: str = "b", by: str | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Return each department's summed error difference (base minus model, points) and its weight."""
    w = np.ones(len(x)) if by is None else x[by].to_numpy(float)
    diff = 100 * ((x[base] - x["obs"]).abs() - (x[model] - x["obs"]).abs()).to_numpy()
    g = pd.DataFrame({"d": x["departamento"], "s": diff * w, "w": w}).groupby("d").sum()
    return g["s"].to_numpy(), g["w"].to_numpy()


def jackknife(leave: np.ndarray, est: float) -> tuple[float, float, float]:
    """Return the t interval and the two-sided p-value from the leave-one-department-out estimates."""
    k = len(leave)
    se = float(np.sqrt((k - 1) / k * ((leave - leave.mean()) ** 2).sum()))
    if se == 0:
        return est, est, 1.0
    half = float(t.ppf(0.975, k - 1)) * se
    return est - half, est + half, float(2 * t.sf(abs(est) / se, k - 1))


def gain(s: np.ndarray, w: np.ndarray, boot: np.ndarray) -> dict[str, float]:
    """Return a gain with its two intervals and p-value from department sums."""
    est = float(s.sum() / w.sum())
    lo, hi = np.quantile(boot @ s / (boot @ w), [0.025, 0.975])
    jlo, jhi, p = jackknife((s.sum() - s) / (w.sum() - w), est)
    return {"gain": est, "lo": float(lo), "hi": float(hi), "jack_lo": jlo, "jack_hi": jhi, "p": p}


def beats(g: dict[str, float]) -> bool:
    """Tell whether the published rule holds: at least 0.5 points and the bootstrap interval above 0."""
    return g["gain"] >= BAR and g["lo"] > 0


def detectable(g: dict[str, float]) -> int:
    """Return 1 or -1 when the bootstrap interval is above or below 0, else 0."""
    return int(g["lo"] > 0) - int(g["hi"] < 0)


def smallest_gain(s: np.ndarray, w: np.ndarray, stream: int = 7) -> float:
    """Return the true gain that the published rule finds in 80% of simulated sets (stream 7 is the published one)."""
    k, rng = len(s), np.random.default_rng(np.random.SeedSequence(MASTER).spawn(stream + 1)[stream])
    c = s - w * s.sum() / w.sum()
    need = np.empty(N_SIM)
    for i in range(N_SIM):
        pick, again = rng.integers(0, k, k), rng.integers(0, k, (N_BOOT, k))
        cs, cw = c[pick], w[pick]
        need[i] = max(BAR - cs.sum() / cw.sum(), -np.quantile(cs[again].sum(1) / cw[again].sum(1), 0.025))
    return float(np.sort(need)[int(np.ceil(0.8 * N_SIM)) - 1])


def holm(p: np.ndarray) -> np.ndarray:
    """Return Holm's adjusted p-values."""
    order, m = np.argsort(p), len(p)
    out = np.empty(m)
    out[order] = np.minimum(1, np.maximum.accumulate(np.asarray(p)[order] * (m - np.arange(m))))
    return out


def spearman(x: np.ndarray, y: np.ndarray) -> float:
    """Return Spearman's rank correlation, 0 when either side is constant."""
    a, b = rankdata(x), rankdata(y)
    return 0.0 if a.std() == 0 or b.std() == 0 else float(np.corrcoef(a, b)[0, 1])


def write(rows: list[dict] | pd.DataFrame, name: str, places: int = 3) -> pd.DataFrame:
    """Write a rounded table beside this script and print it."""
    out = pd.DataFrame(rows).round(places)
    out.to_csv(HERE / name, index=False)
    print(f"\n{name}\n{out.to_string(index=False)}", flush=True)
    return out
