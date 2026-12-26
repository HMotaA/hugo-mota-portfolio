"""Shared parts of the urban-shape check (RULE.md): designs, a fast mixed-model engine, jackknife, score bootstrap."""

import json
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit
from scipy import optimize, stats

sys.path.insert(0, ".")
from src.dataset import DEPT_CODES
from src.part2 import EARLIER, NODES, model_frame, model_specs
from src.rlog import run_rscript
from src.themes import load_config

HERE = Path("docs/checks/urban-shape")
SEED = 20261226
RURAL_BELOW = 0.5  # share of the 2002 population living in urban areas
TOWN = {"km50": 50_000, "km20": 20_000}  # urban residents in 2002: the definition, then the alternative
KNOTS = (0.10, 0.50, 0.90)
FOUR = {"Urban": "Urban__urbana", "Earlier": EARLIER, "Education": "Education", "Geography": "dist_frontera_mx_km"}


@dataclass
class Test:
    """One new test: the rows it uses, its terms with the tested one first, and coefficient-to-effect factor."""

    name: str
    rows: np.ndarray
    terms: list[str]
    scale: float


def km_between(lat1: np.ndarray, lon1: np.ndarray, lat2: np.ndarray, lon2: np.ndarray) -> np.ndarray:
    """Great-circle km between every point of the first set and every point of the second."""
    a1, o1 = np.radians(lat1)[:, None], np.radians(lon1)[:, None]
    a2, o2 = np.radians(lat2)[None], np.radians(lon2)[None]
    h = np.sin((a1 - a2) / 2) ** 2 + np.cos(a1) * np.cos(a2) * np.sin((o1 - o2) / 2) ** 2
    return 6371.0088 * 2 * np.arcsin(np.sqrt(h))


def bend(u: np.ndarray, t: np.ndarray) -> np.ndarray:
    """Return the non-linear column of a restricted cubic spline with 3 knots (straight beyond the outer knots)."""
    cube = [np.clip(u - k, 0, None) ** 3 for k in t]
    return (cube[0] - cube[1] * (t[2] - t[0]) / (t[2] - t[1]) + cube[2] * (t[1] - t[0]) / (t[2] - t[1])) / (
        t[2] - t[0]) ** 2


def mid_gap(t: np.ndarray) -> float:
    """Return the bend at the midpoint between the outer knots minus the mean of its values at those knots."""
    b = bend(np.array([t[0], (t[0] + t[2]) / 2, t[2]]), t)
    return float(b[1] - (b[0] + b[2]) / 2)


def load_inputs() -> pd.DataFrame:
    """Return the published model frame plus 2002 urban share, coordinates and distances to large towns."""
    data = pd.read_csv("data/derived/dataset_dev.csv")
    geo = pd.read_csv("data/derived/geo_2002.csv")
    f = model_frame(data, geo, load_config(Path("config/themes.json")))
    f["share"] = (data["a1__urbana"] / data["a1__poblacion_total"]).to_numpy()
    f = f.merge(geo[["muni_2002", "lon", "lat"]], on="muni_2002", how="left", validate="one_to_one")
    keys = pd.read_csv("data/crosswalk/filas_2002_a_codigo.csv").query("cuadro == 'A1'")
    towns = pd.read_csv("data/ine2002/cuadro_A1_municipios.csv").merge(
        keys[["departamento", "fila", "muni_2002"]], on=["departamento", "fila"], validate="one_to_one")
    towns = towns.merge(geo[["muni_2002", "lon", "lat"]], on="muni_2002", validate="one_to_one")
    for col, least in TOWN.items():
        t = towns[towns["urbana"] >= least]
        km = km_between(f["lat"].to_numpy(), f["lon"].to_numpy(), t["lat"].to_numpy(), t["lon"].to_numpy()).min(axis=1)
        f[col] = km
        f["town_" + col] = f["muni_2002"].isin(t["muni_2002"])
    return f


def with_means(f: pd.DataFrame, terms: list[str]) -> list[str]:
    """Add each term's department mean over the rows of f (not for the department-level rate); return all terms."""
    out = list(terms)
    for c in terms:
        if c != EARLIER:
            f["m_" + c] = f.groupby("departamento")[c].transform("mean")
            out.append("m_" + c)
    return out


def new_tests(f: pd.DataFrame) -> tuple[pd.DataFrame, list[Test], dict[str, list[float]]]:
    """Add the new columns to the frame; return it, the five tests and the knots."""
    specs = {m: [t for t in terms if not t.startswith("m_")] for m, terms in model_specs()}
    knots, tests, everyone = {}, [], np.ones(len(f), dtype=bool)
    for name, col, source, model in (("A1_urban_curve", "Urban_bend", "share", "Urban"),
                                     ("B2_education_curve", "Education_bend", "Education", "Education")):
        t = np.quantile(f[source], KNOTS)
        f[col] = bend(f[source].to_numpy(), t)
        knots[name] = [float(v) for v in t]
        tests.append(Test(name, everyone, with_means(f, [col, *specs[model]]), mid_gap(t)))
    f["Education_x_Earlier"] = f["Education"] * f[EARLIER]
    tests.append(Test("B1_education_x_earlier", everyone,
                      with_means(f, ["Education_x_Earlier", *specs["Education"]]), 1.0))
    for col in TOWN:
        rows = ((f["share"] < RURAL_BELOW) & ~f["town_" + col]).to_numpy()
        f["log2_" + col] = np.log2(f[col].clip(lower=1.0))
        tests.append(Test("A2_rural_town_" + col, rows, ["log2_" + col, *specs["Urban"]], 1.0))
    order = ["A1_urban_curve", "A2_rural_town_km50", "A2_rural_town_km20", "B1_education_x_earlier",
             "B2_education_curve"]
    return f, sorted(tests, key=lambda t: order.index(t.name)), knots


def test_frame(f: pd.DataFrame, test: Test) -> tuple[pd.DataFrame, list[str]]:
    """Return the test's own rows and terms; the rural tests get department means over the rural rows only."""
    if test.rows.all():
        return f, test.terms
    sub = f[test.rows].reset_index(drop=True)
    return sub, with_means(sub, test.terms)


def published_design(f: pd.DataFrame, model: str, own: str) -> list[str]:
    """Return a published model's terms with the tested one first."""
    terms = dict(model_specs())[model]
    assert own in NODES[model]
    return [own, *(t for t in terms if t != own)]


# --- fast engine: binomial mixed model by penalised quasi-likelihood with REML variances (simulations only) ---


@njit(cache=True)
def _reml(theta: np.ndarray, z: np.ndarray, w: np.ndarray, x: np.ndarray, start: np.ndarray) -> tuple:  # type: ignore[type-arg]
    """Return -2 REML log-likelihood and the per-department cross-products X'V^-1X and X'V^-1z."""
    vd, vm, k, groups = np.exp(2 * theta[0]), np.exp(2 * theta[1]), x.shape[1], len(start) - 1
    a, b = np.zeros((groups, k, k)), np.zeros((groups, k))
    logdet = zz = 0.0
    for g in range(groups):
        sd = sz = 0.0
        sx = np.zeros(k)
        for i in range(start[g], start[g + 1]):
            d = 1.0 / (1.0 / w[i] + vm)
            logdet -= np.log(d)
            sd += d
            sz += d * z[i]
            zz += d * z[i] * z[i]
            for p in range(k):
                dx = d * x[i, p]
                sx[p] += dx
                b[g, p] += dx * z[i]
                for q in range(p + 1):
                    a[g, p, q] += dx * x[i, q]
        c = vd / (1.0 + vd * sd)
        logdet += np.log(1.0 + vd * sd)
        zz -= c * sz * sz
        for p in range(k):
            b[g, p] -= c * sx[p] * sz
            for q in range(p + 1):
                a[g, p, q] -= c * sx[p] * sx[q]
                a[g, q, p] = a[g, p, q]
    total, rhs = np.zeros((k, k)), np.zeros(k)
    for g in range(groups):
        total += a[g]
        rhs += b[g]
    beta = np.linalg.solve(total, rhs)
    return logdet + zz - rhs @ beta + np.linalg.slogdet(total)[1], a, b, beta


@dataclass
class Fit:
    """A fitted model: coefficients (tested term second, after the intercept), variances and cluster products."""

    beta: np.ndarray
    sd_dep: float
    sd_muni: float
    a: np.ndarray
    b: np.ndarray


def starts(dep: np.ndarray) -> np.ndarray:
    """Return the first row of each department block, plus the end; rows must be sorted by department."""
    if (np.diff(dep) < 0).any():
        raise ValueError("rows are not sorted by department")
    return np.r_[0, np.flatnonzero(np.diff(dep)) + 1, len(dep)]


def pql(y: np.ndarray, n: np.ndarray, x: np.ndarray, dep: np.ndarray, theta0: tuple[float, float] = (-0.4, -0.2)) -> Fit:
    """Fit logit(p) = x beta + department + municipality effects; both variances by REML on the working response."""
    s, idx = starts(dep), np.unique(dep, return_inverse=True)[1]
    eta, theta = np.log((y + 0.5) / (n - y + 0.5)), np.array(theta0)
    for _ in range(12):
        mu = 1 / (1 + np.exp(-eta))
        w = n * mu * (1 - mu)
        z = eta + (y - n * mu) / w
        best = optimize.minimize(lambda t, z=z, w=w: _reml(np.clip(t, -7, 3), z, w, x, s)[0], theta, method="Nelder-Mead",
                                 options={"xatol": 1e-4, "fatol": 1e-6, "initial_simplex": theta + np.array(
                                     [[0, 0], [0.2, 0], [0, 0.1]])})
        theta = np.clip(best.x, -7, 3)
        _, a, b, beta = _reml(theta, z, w, x, s)
        vd, vm = np.exp(2 * theta)
        r, d = z - x @ beta, 1 / (1 / w + vm)
        sd, sr = np.bincount(idx, d), np.bincount(idx, d * r)
        u_dep = (vd * sr / (1 + vd * sd))[idx]
        new = x @ beta + u_dep + vm * d * (r - u_dep)
        step, eta = float(np.abs(new - eta).max()), new
        if step < 1e-5:
            break
    return Fit(beta, float(np.exp(theta[0])), float(np.exp(theta[1])), a, b)


def design(f: pd.DataFrame, terms: list[str]) -> np.ndarray:
    """Return the design matrix with an intercept first."""
    return np.column_stack([np.ones(len(f)), f[terms].to_numpy(dtype=float)])


# --- intervals ---


def jackknife(full: float, rest: np.ndarray) -> dict[str, float]:
    """Return the leave-one-department-out interval and p-value: t with (departments - 1) degrees of freedom."""
    g = len(rest)
    se = float(np.sqrt((g - 1) / g * ((rest - full) ** 2).sum()))
    half = float(stats.t.ppf(0.975, g - 1)) * se
    return {"estimate": full, "se": se, "low": full - half, "high": full + half,
            "p": float(2 * stats.t.sf(abs(full / se), g - 1)), "departments": g}


def holm(p: np.ndarray) -> np.ndarray:
    """Return Holm-adjusted p-values."""
    order = np.argsort(p)
    out = np.empty(len(p))
    out[order] = np.minimum(np.maximum.accumulate(p[order] * np.arange(len(p), 0, -1)), 1)
    return out


# --- wild cluster bootstrap on the scores of a linearised model ---


def signs(groups: int, draws: int | None, rng: np.random.Generator | None = None) -> np.ndarray:
    """Every Rademacher sign vector up to an overall flip (draws None), or a random set of them."""
    if draws is None:
        codes = np.arange(2 ** (groups - 1))
        return np.column_stack([np.ones(len(codes)), *(1.0 - 2.0 * ((codes >> i) & 1) for i in range(groups - 1))])
    assert rng is not None
    return rng.choice([-1.0, 1.0], size=(draws, groups))


def cv1(a: np.ndarray, b: np.ndarray, j: int, rows: int) -> tuple[float, float]:
    """Return coefficient j and its cluster-robust standard error (CV1) from per-cluster cross-products."""
    q = np.linalg.inv(a.sum(axis=0))
    beta = q @ b.sum(axis=0)
    s = (b - a @ beta) @ q[j]
    g, k = len(b), a.shape[1]
    return float(beta[j]), float(np.sqrt(g / (g - 1) * (rows - 1) / (rows - k) * (s @ s)))


def restricted(a: np.ndarray, b: np.ndarray, j: int, null: float) -> np.ndarray:
    """Return the least-squares coefficients with coefficient j held at null."""
    keep = np.arange(a.shape[0]) != j
    out = np.full(a.shape[0], null)
    out[keep] = np.linalg.solve(a[np.ix_(keep, keep)], b[keep] - a[keep, j] * null)
    return out


def bootstrap_p(a: np.ndarray, b: np.ndarray, j: int, null: float, t_obs: float, v: np.ndarray, rows: int,  # noqa: PLR0913
                kind: str) -> float:
    """Wild cluster restricted p-value; kind C uses the restricted scores, S those of leave-one-cluster-out fits."""
    ta, tb = a.sum(axis=0), b.sum(axis=0)
    g, k = len(b), a.shape[1]
    if kind == "C":
        s = b - a @ restricted(ta, tb, j, null)
    else:
        s = np.stack([b[i] - a[i] @ restricted(ta - a[i], tb - b[i], j, null) for i in range(g)])
    q = np.linalg.inv(ta)
    move = v @ s @ q  # beta* - beta_restricted, one row per draw
    scores = v * (s @ q[j]) - move @ (a @ q[j]).T
    se = np.sqrt(g / (g - 1) * (rows - 1) / (rows - k) * (scores**2).sum(axis=1))
    return float(np.mean(np.abs(move[:, j]) / se >= abs(t_obs) - 1e-10))


def products(z: np.ndarray, w: np.ndarray, x: np.ndarray, dep: np.ndarray, sd_dep: float, sd_muni: float) -> tuple[
        np.ndarray, np.ndarray]:
    """Per-department X'V^-1X and X'V^-1z for a working response z with weights w and two random effects."""
    theta = np.log(np.maximum([sd_dep, sd_muni], 1e-12))
    _, a, b, _ = _reml(theta, z, w, x, starts(dep))
    return a, b


def pooled_logit(y: np.ndarray, n: np.ndarray, x: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Plain binomial logit by Newton steps; return coefficients, working response and weights."""
    beta = np.zeros(x.shape[1])
    beta[0] = np.log(y.sum() / (n.sum() - y.sum()))
    for _ in range(50):
        mu = 1 / (1 + np.exp(-x @ beta))
        w = n * mu * (1 - mu)
        step = np.linalg.solve(x.T @ (w[:, None] * x), x.T @ (y - n * mu))
        beta = beta + step
        if np.abs(step).max() < 1e-10:
            break
    else:
        raise ValueError("the pooled logit did not converge")
    eta = x @ beta
    mu = 1 / (1 + np.exp(-eta))
    w = n * mu * (1 - mu)
    return beta, eta + (y - n * mu) / w, w


def run_extra(mode: str, f: pd.DataFrame, terms: list[str], edges: pd.DataFrame | None = None) -> pd.DataFrame:
    """Run extra.R on a temporary copy; its output holds municipality values, so callers never save or print it."""
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        f.to_csv(t / "d.csv", index=False)
        (edges if edges is not None else pd.DataFrame({"muni_a": [], "muni_b": []})).to_csv(t / "e.csv", index=False)
        run_rscript(["Rscript", str(HERE / "extra.R"), mode, str(t / "d.csv"), str(t / "e.csv"), str(t / "o.csv"),
                     ",".join(terms)])
        return pd.read_csv(t / "o.csv")


def published() -> dict[str, dict[str, float]]:
    """Return the published estimate, department SD, municipality SD and slope SD of the four associations."""
    main = pd.read_csv("reports/part2_models.csv").set_index(["modelo", "termino"])
    slope = pd.read_csv("docs/checks/cluster-intervals/part2_departments.csv").set_index(["modelo", "termino"])
    return {m: {**main.loc[(m, t), ["estimado", "sd_dep", "sd_muni"]].astype(float).to_dict(),
                "sd_slope": float(np.nan_to_num(slope.loc[(m, t), "sd_pendiente"]))} for m, t in FOUR.items()}


def test_department_codes() -> set[int]:
    """Return the codes of the 4 locked departments (to check that none is in a frame)."""
    given = json.loads(Path("config/test_departments.json").read_text(encoding="utf-8"))["test_departments"]
    return {DEPT_CODES[d] for d in given}
