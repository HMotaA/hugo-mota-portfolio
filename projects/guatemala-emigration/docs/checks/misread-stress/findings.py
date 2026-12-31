"""The study's findings, computed again from one table of inputs (RULE.md): Part 2, the prediction, the types."""

import importlib.util
import sys
import warnings
from pathlib import Path
from types import ModuleType
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats
from scipy.linalg import cho_solve, cholesky
from scipy.spatial.distance import cdist
from sklearn.gaussian_process import GaussianProcessRegressor

sys.path.insert(0, ".")
from src import compare, part2, predict_ml
from src import gmm_types as gt
from src import predict_base as pb
from src.inference import holm, jackknife
from src.themes import load_config
from src.types_muni import INPUTS as TYPE_INPUTS
from src.types_muni import MIN_MUNIS

GEO = "data/derived/geo_2002.csv"
NEIGHBOURS = "data/derived/vecinos_2002.csv"
URBAN = "Urban__urbana"
BEGIN = np.log(np.array([0.8, 0.6]))
TREES = (200, 600, 2000)
CAP_KM = 100


def load(check: str, name: str) -> ModuleType:
    """Return the fitter of another check by its path, because both files have the same name.

    The one of interval-coverage keeps its own name: numba's saved machine code looks for its module by that name.
    """
    spec = importlib.util.spec_from_file_location(name, f"docs/checks/{check}/fitter.py")
    if spec is None or spec.loader is None:
        raise FileNotFoundError(f"docs/checks/{check}/fitter.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


fast, committee = load("interval-coverage", "fitter"), load("committee", "committee_fitter")


def shared() -> tuple[pd.DataFrame, dict[str, Any]]:
    """Return the distances and the theme configuration, which no planted error touches."""
    return pd.read_csv(GEO), load_config(Path("config/themes.json"))


def fitted(x: np.ndarray, dep: np.ndarray, y: np.ndarray, n: np.ndarray, theta: np.ndarray) -> tuple:
    """Fit one multilevel model on rows sorted by department; return coefficients, covariance, log SDs, settled."""
    start = np.r_[0, np.flatnonzero(np.diff(dep)) + 1, len(dep)]
    b, cov, theta, _, ok = fast.fit(x, x[:, 0].copy(), start, y, n, theta)
    return b, cov, theta, bool(ok)


def part_two(data: pd.DataFrame) -> dict[str, Any]:
    """Return the 12 estimates with their errors, both Holm families, and what the urban share's three checks give."""
    geo, config = shared()
    f = part2.model_frame(data, geo, config).sort_values("departamento", kind="stable").reset_index(drop=True)
    dep, y, n = f["departamento"].to_numpy(), f["y"].to_numpy(float), f["n"].to_numpy(float)
    departments, unsettled = np.unique(dep), 0
    rows = []
    for theme, own in part2.NODES.items():
        terms = part2.theme_terms(theme, [])
        x = np.column_stack([f[terms].to_numpy(float), np.ones(len(f))])
        b, cov, theta, ok = fitted(x, dep, y, n, BEGIN)
        rest = []
        for g in departments:
            k = dep != g
            r = fitted(x[k], dep[k], y[k], n[k], theta)
            unsettled += not r[3]
            rest.append(r[0])
        unsettled += not ok
        jack = jackknife(b, np.array(rest))
        rows += [(t, b[i], np.sqrt(cov[i, i]), jack.se[i], jack.p[i]) for i, t in enumerate(terms) if t in own]
        if theme == "Urban":
            bs, cs, _, ok = fitted(x, dep, y, n, np.r_[theta, np.log(0.2)])
            signs = []
            for drop in part2.subsets(departments.tolist(), part2.N_SUB, part2.DROP, part2.SEED):
                k = ~np.isin(dep, drop)
                r = fitted(x[k], dep[k], y[k], n[k], theta)
                unsettled += not r[3]
                signs.append(np.sign(r[0][0]))
            unsettled += not ok
            slope, slope_se = float(bs[0]), float(np.sqrt(cs[0, 0]))
            kept = float(np.mean(np.array(signs) == np.sign(b[0])))
    t = pd.DataFrame(rows, columns=["term", "b", "se", "se_jack", "p_jack"]).set_index("term")
    if len(t) != 12:
        raise ValueError(f"{len(t)} coefficients, not 12")
    t["holm"] = holm(2 * stats.norm.sf((t["b"] / t["se"]).abs().to_numpy()))
    t["holm_jack"] = holm(t["p_jack"].to_numpy())
    u, z = t.loc[URBAN], stats.norm.ppf(0.975)
    high = float(u["b"] + z * u["se"])
    return {
        "urban": float(u["b"]), "urban_high": high, "urban_sign_kept": kept, "urban_holm": float(u["holm"]),
        "urban_slope": slope, "urban_slope_high": slope + stats.t.ppf(0.975, 17) * slope_se,
        "least_holm_jack": float(t["holm_jack"].min()), "unsettled": unsettled,
        "changed_2": not (u["b"] < 0 and high < 0 and kept >= part2.MIN_SIGN),
        "changed_2b": bool(u["holm"] >= 0.05),
        "changed_2c": bool(slope + stats.t.ppf(0.975, 17) * slope_se >= 0),
        "changed_3": bool(t["holm_jack"].min() < 0.05),
        "table": t.round(6).reset_index().to_dict("records"),
    }


class QuickGaussianProcess(GaussianProcessRegressor):
    """The study's Gaussian process; only the likelihood and its slope are computed with fewer steps.

    Kernel of `src/predict_ml.py`: constant times squared exponential, one length scale per input, plus noise. The slope
    for each length scale is a quadratic form, so no matrix per input is built. Same numbers as scikit-learn.
    """

    def log_marginal_likelihood(self, theta: Any = None, eval_gradient: bool = False, clone_kernel: bool = True) -> Any:  # noqa: ANN401, FBT001, FBT002 - scikit-learn's own signature
        """Return the log marginal likelihood and, when asked, its gradient."""
        if theta is None or not eval_gradient:
            return super().log_marginal_likelihood(theta, eval_gradient, clone_kernel)
        x, y, n = self.X_train_, self.y_train_.reshape(-1), len(self.X_train_)
        height, scale, noise = np.exp(theta[0]), np.exp(theta[1:-1]), np.exp(theta[-1])
        z = x / scale
        smooth = height * np.exp(-0.5 * cdist(z, z, "sqeuclidean"))
        k = smooth + np.diag(noise + self.alpha)
        try:
            low = cholesky(k, lower=True, check_finite=False)
        except np.linalg.LinAlgError:
            return -np.inf, np.zeros_like(theta)
        a = cho_solve((low, True), y, check_finite=False)
        inner = np.outer(a, a) - cho_solve((low, True), np.eye(n), check_finite=False)
        value = -0.5 * y @ a - np.log(np.diag(low)).sum() - n / 2 * np.log(2 * np.pi)
        m = inner * smooth
        slopes = m.sum(axis=1) @ (z * z) - np.einsum("ij,ij->j", z, m @ z)
        return value, np.r_[0.5 * m.sum(), slopes, 0.5 * noise * np.trace(inner)]


predict_ml.GaussianProcessRegressor = QuickGaussianProcess


class SearchTooShortError(ValueError):
    """The boosting search reached its last count of trees without stopping."""


def boosted(tr: pd.DataFrame, te: pd.DataFrame) -> pd.DataFrame:
    """Return model (d) of `src/predict_ml.py`; the search gets few trees first and more only when it did not stop."""

    def watched(depths: tuple[int, ...], key: Any) -> int:  # noqa: ANN401 - the key of the study's own `min`
        best = key.__closure__[0].cell_contents
        last = predict_ml.MAX_TREES // predict_ml.STEP - 1
        if predict_ml.MAX_TREES < TREES[-1] and any(best[d][0] >= last for d in depths):
            raise SearchTooShortError
        return min(depths, key=key)

    predict_ml.min = watched  # type: ignore[attr-defined] - seen by model_d before the built-in one
    try:
        for trees in TREES:
            predict_ml.MAX_TREES = trees
            try:
                return predict_ml.model_d(tr, te)[0]
            except SearchTooShortError:
                continue
    finally:
        predict_ml.MAX_TREES = TREES[-1]
        del predict_ml.min  # type: ignore[attr-defined]
    raise SearchTooShortError


def multilevel(tr: pd.DataFrame, te: pd.DataFrame) -> pd.DataFrame:
    """Return model (c): all inputs and a spatial term, predicted from the fixed part (no interval)."""
    xtr, xte = pb.standardise(tr, te, pb.INPUTS)
    e = pd.read_csv(NEIGHBOURS)
    ids = {m: i for i, m in enumerate(tr["muni_2002"])}
    e = e[(e["km"] <= CAP_KM) & e["muni_a"].isin(ids) & e["muni_b"].isin(ids)]
    a = np.zeros((len(tr), len(tr)))
    i, j = e["muni_a"].map(ids).to_numpy(), e["muni_b"].map(ids).to_numpy()
    a[i, j] = a[j, i] = 1
    parts = [committee.same(tr["departamento"].to_numpy()), np.eye(len(tr)), committee.neighbour(a)]
    x = np.column_stack([np.ones(len(tr)), xtr])
    r = committee.fit(x, tr["y"].to_numpy(float), tr["n"].to_numpy(float), parts, [0.6, 0.4, 0.8])
    out = pb.interval(np.column_stack([np.ones(len(te)), xte]) @ r.b, np.nan)
    return out.assign(settled=r.ok)


def fold(data: pd.DataFrame, dept: int, seed: int, with_e: bool) -> pd.DataFrame:
    """Return the predictions of every model for one held-out department."""
    warnings.filterwarnings("ignore")  # the Gaussian process's bound warnings, disclosed in docs/results-prediction.md
    tr, te = pb.fold_frames(data, *shared(), dept)
    out = {"b": pb.model_b(tr, te), "c": multilevel(tr, te), "d": boosted(tr, te)}
    out["e_lineal"] = predict_ml.model_e(tr, te, seed, True)[0]
    if with_e:
        predict_ml.GaussianProcessRegressor = GaussianProcessRegressor  # with all inputs, the quick one ends elsewhere
        try:
            out["e"] = predict_ml.model_e(tr, te, seed, False)[0]
        finally:
            predict_ml.GaussianProcessRegressor = QuickGaussianProcess
    keep = {"departamento": dept, **{c: te[c].to_numpy() for c in ("muni_2002", "y", "n")}}
    return pd.concat([o.assign(modelo=m, **keep) for m, o in out.items()], ignore_index=True)


def prediction(data: pd.DataFrame, with_e: bool = False) -> dict[str, Any]:
    """Return each model's gain over the baseline and the rule's verdict, by the study's own `compare`."""
    depts = sorted(data["departamento"].unique().tolist())
    seeds = [int(s.generate_state(1)[0]) for s in np.random.SeedSequence(pb.SEED).spawn(4)[3].spawn(len(depts))]
    pred = pd.concat([fold(data, d, s, with_e) for d, s in zip(depts, seeds, strict=True)], ignore_index=True)
    every = compare.MODELS
    compare.MODELS = [m for m in every if m in set(pred["modelo"])]
    try:
        got = compare.compare(pred, pb.SEED).set_index("modelo")
    finally:
        compare.MODELS = every
    return {
        "gains": got["mejora_vs_b"].round(4).to_dict(), "lows": got["ic_inf"].round(4).to_dict(),
        "highs": got["ic_sup"].round(4).to_dict(),
        "unsettled": int((~pred.loc[pred["modelo"] == "c", "settled"].astype(bool)).sum()),
        "changed_1": bool(got["supera_b"].any()),
    }


def types(data: pd.DataFrame) -> dict[str, Any]:
    """Return the rule's verdict on the number of municipality types, with the tests that decide it."""
    geo, config = shared()
    f = part2.model_frame(data, geo, config)
    x, _ = pb.standardise(f, f, TYPE_INPUTS)
    bic = gt.bic_path(x)
    ari, sizes, labels = {}, {}, {}
    for k in gt.CANDIDATES:
        labels[k] = gt.fit_gmm(x, k, gt.child_seed(0, k - 1, len(gt.KS)), gt.N_INIT).predict(x)
        sizes[k] = int(np.bincount(labels[k], minlength=k).min())
        gain = bic[k] - bic[k + 1]
        may_pass = gain < gt.GAIN_SHARE * gt.reference_gain(bic) and sizes[k] >= MIN_MUNIS
        ari[k] = gt.stability(x, k, labels[k]) if may_pass or k == 2 else np.nan
    choice = gt.choose_k(bic, ari, sizes, MIN_MUNIS)
    return {"changed_4": bool(choice["estable"]), "k": choice["k"], "ari_2": round(ari[2], 4),
            "best_ari_passing": round(max([ari[k] for k in ari if k > 2 and not np.isnan(ari[k])], default=0.0), 4),
            "labels_2": labels[2].tolist()}
