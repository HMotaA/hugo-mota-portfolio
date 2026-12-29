"""Inputs, graphs and small statistics shared by the parts of the committee check."""

import json
import os
import sys
from pathlib import Path

os.environ.update(
    dict.fromkeys(["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"], "1")
)
import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, ".")
import fitter

from src.part2 import EARLIER, model_frame, theme_terms
from src.themes import load_config

HERE = Path("docs/checks/committee")
PARTS = Path.home() / "gtm-work" / "tmp-committee"  # partial results, outside the repository
GRAPHS = {"delaunay": "data/derived/vecinos_2002.csv", "knn5": "data/derived/vecinos_knn5_dev.csv"}
URBAN, SCHOOL, BORDER = "Urban__urbana", "Education", "dist_frontera_mx_km"
CAP_KM = 100
T17 = stats.t.ppf(0.975, 17)
Z = stats.norm.ppf(0.975)


def frame() -> pd.DataFrame:
    """Return the study's own Part 2 table, with the urban share in points added."""
    data = pd.read_csv("data/derived/dataset_dev.csv")
    f = model_frame(data, pd.read_csv("data/derived/geo_2002.csv"), load_config(Path("config/themes.json")))
    f["urban_points"] = (100 * data["a1__urbana"] / data["a1__poblacion_total"]).to_numpy()
    return f


def design(f: pd.DataFrame, terms: list[str]) -> np.ndarray:
    """Return the intercept and the terms."""
    return np.column_stack([np.ones(len(f)), f[terms].to_numpy(float)])


def graph(f: pd.DataFrame, name: str) -> np.ndarray:
    """Return the 0/1 matrix of neighbours, without links over 100 km."""
    e = pd.read_csv(GRAPHS[name])
    ids = {m: i for i, m in enumerate(f["muni_2002"])}
    e = e[(e["km"] <= CAP_KM) & e["muni_a"].isin(ids) & e["muni_b"].isin(ids)]
    a = np.zeros((len(f), len(f)))
    i, j = e["muni_a"].map(ids), e["muni_b"].map(ids)
    a[i, j] = a[j, i] = 1
    return a


def effects(f: pd.DataFrame) -> list[np.ndarray]:
    """Return the covariances of the department and municipality effects."""
    return [fitter.same(f["departamento"].to_numpy()), np.eye(len(f))]


def within(v: np.ndarray, g: np.ndarray) -> np.ndarray:
    """Return v (one column per variable or draw) minus its department means."""
    t = pd.DataFrame(v)
    return (t - t.groupby(g).transform("mean")).to_numpy().reshape(np.shape(v))


def moran(v: np.ndarray, a: np.ndarray) -> np.ndarray:
    """Return Moran's I of each column of v (mean 0), each place's neighbours weighted equally, none counting 0."""
    links = a.sum(axis=1)
    w = a / np.where(links > 0, links, 1)[:, None]
    return (len(v) / w.sum()) * np.sum(v * (w @ v), axis=0) / np.sum(v * v, axis=0)


def plain(f: pd.DataFrame, terms: list[str], y: np.ndarray | None = None, n: np.ndarray | None = None) -> fitter.Fit:
    """Fit the study's plain model."""
    y, n = (f[c].to_numpy(float) if v is None else v for c, v in (("y", y), ("n", n)))
    return fitter.fit(design(f, terms), y, n, effects(f), [0.6, 0.8])


def slope(f: pd.DataFrame, terms: list[str], y: np.ndarray | None = None, n: np.ndarray | None = None) -> fitter.Fit:
    """Fit the plain model with a slope per department for the first term."""
    y, n = (f[c].to_numpy(float) if v is None else v for c, v in (("y", y), ("n", n)))
    z = f[terms[0]].to_numpy(float)
    dep, muni = effects(f)
    return fitter.fit(design(f, terms), y, n, [dep, muni, dep * np.outer(z, z)], [0.6, 0.8, 0.2])


def spatial(f: pd.DataFrame, terms: list[str], smooth: np.ndarray, y: np.ndarray | None = None) -> fitter.Fit:
    """Fit the plain model with the neighbour-smoothed term."""
    y = f["y"].to_numpy(float) if y is None else y
    return fitter.fit(design(f, terms), y, f["n"].to_numpy(float), [*effects(f), smooth], [0.6, 0.4, 0.8])


def settled(r: fitter.Fit) -> fitter.Fit:
    """Return the fit, or stop if it did not settle."""
    if not r.ok:
        raise RuntimeError("a fit on the real data did not settle")
    return r


def jackknife(f: pd.DataFrame, terms: list[str], y: np.ndarray | None = None, n: np.ndarray | None = None) -> dict:
    """Return the first term's estimate and its interval with one department left out at a time (t, 17 df)."""
    y, n = (f[c].to_numpy(float) if v is None else v for c, v in (("y", y), ("n", n)))
    g = f["departamento"].to_numpy()
    full = settled(plain(f, terms, y, n)).b[1]
    rest = np.array([settled(plain(f[g != d], terms, y[g != d], n[g != d])).b[1] for d in np.unique(g)])
    return interval(full, np.sqrt((len(rest) - 1) / len(rest) * np.sum((rest - full) ** 2)), T17)


def interval(b: float, se: float, q: float) -> dict:
    """Return estimate, standard error, limits and p; q is the t or normal quantile."""
    p = 2 * (stats.t.sf(abs(b / se), 17) if q == T17 else stats.norm.sf(abs(b / se)))
    return {
        "estimado": b,
        "ee": se,
        "ic_inf": b - q * se,
        "ic_sup": b + q * se,
        "p": p,
    }  # names read by the interval gate


def holm(p: np.ndarray) -> np.ndarray:
    """Return Holm-adjusted p-values."""
    p = np.asarray(p, float)
    order = np.argsort(p)
    out = np.empty(len(p))
    out[order] = np.minimum(np.maximum.accumulate(p[order] * np.arange(len(p), 0, -1)), 1)
    return out


def save(name: str, table: pd.DataFrame, digits: int = 4) -> None:
    """Write a table of this folder."""
    table.round(digits).to_csv(HERE / name, index=False)
    print(table.round(digits).to_string(), flush=True)


def note(key: str, value: object) -> None:
    """Keep a result under its key in summary.json."""
    path = HERE / "summary.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    path.write_text(json.dumps({**old, key: value}, indent=1, sort_keys=True) + "\n", encoding="utf-8")


__all__ = ["BORDER", "EARLIER", "SCHOOL", "URBAN", "theme_terms"]
