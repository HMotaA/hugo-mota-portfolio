"""The study's 12 tests on one dataset, by both columns, and the datasets with no average association."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from multilevel import START_SD, Fit, Model, Vector
from scipy import stats

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from src.part2 import EARLIER, NODES, model_frame, theme_terms  # noqa: E402 - the study's inputs and its models
from src.themes import load_config  # noqa: E402

CONDITIONS = [(theme, c) for theme, own in NODES.items() for c in own]
VARYING = [c for _, c in CONDITIONS if c != EARLIER]
SD_DEPARTMENT, SD_MUNICIPALITY = 0.55, 0.76
FAR_KM = 100
T_DF = 3
TINY = 1e-9


def load() -> pd.DataFrame:
    """Return the study's frame: scaled inputs, department means, counts."""
    d = ROOT / "data/derived"
    return model_frame(pd.read_csv(d / "dataset_dev.csv"), pd.read_csv(d / "geo_2002.csv"),
                       load_config(ROOT / "config/themes.json"))


def one_hot(frame: pd.DataFrame) -> Vector:
    """Return one 0/1 column per department."""
    return pd.get_dummies(frame["departamento"]).to_numpy(dtype=float)


class Tests:
    """The models of the 12 conditions, built once; only the counts change between datasets."""

    def __init__(self, frame: pd.DataFrame, *, reml: bool = True) -> None:
        """Build one published model per theme, one random-slope model per condition, 18 jackknife models."""
        self.n = frame["n"].to_numpy(dtype=float)
        hot = one_hot(frame)
        self.terms = {t: theme_terms(t, []) for t in NODES}
        x = {t: np.column_stack([np.ones(len(frame)), frame[v].to_numpy(dtype=float)]) for t, v in self.terms.items()}
        self.plain = {t: Model(x[t], [hot], reml=reml) for t in NODES}
        self.slope = {c: Model(x[t], [hot, hot * frame[c].to_numpy(dtype=float)[:, None]], reml=reml)
                      for t, c in CONDITIONS if c != EARLIER}
        self.without = []
        for g in range(hot.shape[1]):
            rows = hot[:, g] == 0
            self.without.append((rows, Model(x["Earlier"][rows], [np.delete(hot[rows], g, axis=1)], reml=reml)))

    def jackknife(self, y: Vector, full: Fit, place: int, factor: float | None = None) -> tuple[float, bool]:
        """Return the delete-one-department standard error of a coefficient, centred on the full estimate."""
        sd = (float(full.sd[0]), float(full.sd[1]))
        fits = [m.fit(y[rows], self.n[rows], sd) for rows, m in self.without]
        count = len(fits)
        off = np.array([f.beta[place] for f in fits]) - full.beta[place]
        factor = (count - 1) / count if factor is None else factor
        return float(np.sqrt(factor * (off @ off))), all(f.ok for f in fits)

    def run(self, y: Vector) -> dict[str, Vector]:
        """Return estimates, standard errors and p-values of both columns, slope SDs and the count of failed fits."""
        size = len(CONDITIONS)
        out = {k: np.full(size, np.nan) for k in ("est", "se", "p", "est_rec", "se_rec", "p_rec", "sd_slope")}
        fits = {t: m.fit(y, self.n, (START_SD[0], START_SD[2])) for t, m in self.plain.items()}
        failed = sum(not f.ok for f in fits.values())
        for i, (theme, c) in enumerate(CONDITIONS):
            place = 1 + self.terms[theme].index(c)
            full = fits[theme]
            out["est"][i], out["se"][i] = full.beta[place], full.se[place]
            if c == EARLIER:
                out["est_rec"][i] = full.beta[place]
                out["se_rec"][i], fine = self.jackknife(y, full, place)
            else:
                f = self.slope[c].fit(y, self.n, (float(full.sd[0]), START_SD[1], float(full.sd[1])))
                out["est_rec"][i], out["se_rec"][i] = f.beta[place], f.se[place]
                out["sd_slope"][i], fine = f.sd[1], f.ok
            failed += not fine
        out["p"] = 2 * stats.norm.sf(np.abs(out["est"] / out["se"]))
        out["p_rec"] = 2 * stats.t.sf(np.abs(out["est_rec"] / out["se_rec"]), len(self.without) - 1)
        out["failed"] = np.array(float(failed))
        return out


def holm_any(p: Vector, level: float = 0.05) -> Vector:
    """Say for each row whether Holm rejects anything: it does exactly when the smallest p is under level / count."""
    return p.min(axis=-1) <= level / p.shape[-1]


def neighbour_root(frame: pd.DataFrame, edges: pd.DataFrame) -> Vector:
    """Return a matrix that turns normal draws into effects alike between neighbours (intrinsic autoregression)."""
    where = {m: i for i, m in enumerate(frame["muni_2002"])}
    near = edges[edges["km"] <= FAR_KM]
    q = np.zeros((len(frame), len(frame)))
    for a, b in zip(near["muni_a"], near["muni_b"], strict=True):
        i, j = where[a], where[b]
        q[i, j] = q[j, i] = -1
    q[np.diag_indices_from(q)] = -q.sum(axis=1)
    value, vector = np.linalg.eigh(q)
    use = value > TINY
    root = vector[:, use] / np.sqrt(value[use])
    hot = one_hot(frame)
    count = hot.sum(axis=0)
    inside = root - hot @ ((hot.T @ root) / count[:, None])
    spread = (hot.T @ (inside**2).sum(axis=1)) / (count - 1)
    return root * SD_MUNICIPALITY / np.sqrt(spread @ count / count.sum())


class Simulator:
    """Draws counts whose average associations are all zero."""

    def __init__(self, frame: pd.DataFrame, intercept: float, root: Vector | None = None) -> None:
        """Keep the real inputs; a root matrix makes the hard setting."""
        self.x = frame[VARYING].to_numpy(dtype=float)
        self.n = frame["n"].to_numpy()
        self.dept = one_hot(frame).argmax(axis=1)
        self.count = int(self.dept.max()) + 1
        self.intercept, self.root = intercept, root

    def draw(self, spread: float, rng: np.random.Generator) -> Vector:
        """Return one dataset of counts."""
        shape = (self.count, self.x.shape[1])
        if self.root is None:
            slopes = rng.normal(size=shape)
            own = SD_MUNICIPALITY * rng.normal(size=len(self.n))
        else:
            slopes = rng.standard_t(T_DF, size=shape) / np.sqrt(T_DF / (T_DF - 2))
            own = self.root @ rng.normal(size=self.root.shape[1])
        eta = self.intercept + SD_DEPARTMENT * rng.normal(size=self.count)[self.dept] + own
        eta = eta + spread * (slopes[self.dept] * self.x).sum(axis=1)
        return rng.binomial(self.n, 1 / (1 + np.exp(-eta))).astype(float)
