"""The real run of RULE.md: reproduce, five new tests, model checks, and the score bootstrap of four associations.

Usage: .venv/bin/python docs/checks/urban-shape/run.py <scratch-folder>   (the folder, outside the repository, keeps
finished fits so that a stopped run can resume; it holds coefficients only)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json
import os
from concurrent.futures import ThreadPoolExecutor

os.environ.update(dict.fromkeys(["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"], "1"))
os.environ["R_STDERR_LOG"] = "docs/checks/urban-shape/r_stderr.log"
sys.path.insert(0, "docs/checks/urban-shape")
import numpy as np
import pandas as pd
import shape_lib as sl
from scipy import stats
from scipy.sparse.csgraph import minimum_spanning_tree
from shape_lib import HERE

from src import spatial
from src.part2 import EARLIER, fit

WORKERS = 3
MATCH = 1e-6
GRID = np.arange(0.10, 0.851, 0.05)  # urban shares at which the curve is written
CURVES = {"A1_urban_curve": ("Urban_bend", "Urban__urbana", "share"),
          "B2_education_curve": ("Education_bend", "Education", "Education")}


def coefficients(cache: Path, key: str, f: pd.DataFrame, terms: list[str]) -> pd.Series:
    """Fit one model with the study's own R script, or read it back; return every coefficient."""
    path = cache / f"{key}.csv"
    if not path.exists():
        fit(f, [(key, terms)], Path("src/glmm.R"), "gam").to_csv(path, index=False)
    return pd.read_csv(path).set_index("termino")["estimado"]


def subset_edges(f: pd.DataFrame) -> pd.DataFrame:
    """Return a connected graph for the rural rows: 5 nearest neighbours joined with the shortest spanning tree."""
    km = sl.km_between(f["lat"].to_numpy(), f["lon"].to_numpy(), f["lat"].to_numpy(), f["lon"].to_numpy())
    np.fill_diagonal(km, np.inf)
    pairs = {tuple(sorted((i, int(j)))) for i in range(len(f)) for j in np.argsort(km[i])[:5]}
    tree = minimum_spanning_tree(np.where(np.isinf(km), 0, km)).tocoo()
    pairs |= {tuple(sorted((int(i), int(j)))) for i, j in zip(tree.row, tree.col, strict=True)}
    ids = f["muni_2002"].to_numpy()
    return pd.DataFrame([{"muni_a": ids[i], "muni_b": ids[j], "km": km[i, j]} for i, j in sorted(pairs)])


def edges_for(f: pd.DataFrame, everyone: bool) -> pd.DataFrame:
    """Return the study's own graph (100 km cap) for all municipalities, or the rural graph."""
    if not everyone:
        return subset_edges(f)
    e = pd.read_csv("data/derived/vecinos_2002.csv")
    ids = set(f["muni_2002"])
    return e[(e["km"] <= spatial.CAP_KM) & e["muni_a"].isin(ids) & e["muni_b"].isin(ids)]


def model_checks(test: sl.Test, f: pd.DataFrame, terms: list[str]) -> dict[str, float]:
    """Overdispersion, Moran's I of the municipality effects and the estimate with a neighbour-smoothed term."""
    edges = edges_for(f, bool(test.rows.all()))
    work = sl.run_extra("work", f, terms)
    w = spatial.weights(edges, f["muni_2002"].tolist(), np.inf)
    i, p = spatial.moran_test(work["re"].to_numpy(), w, spatial.N_PERM, spatial.SEED)
    smooth = sl.run_extra("mrf", f, terms, edges).iloc[0]
    est, half = smooth["estimate"] * test.scale, stats.norm.ppf(0.975) * smooth["se"] * abs(test.scale)
    first = work.iloc[0]
    return {"sd_department": first["sd_dep"], "sd_municipality": first["sd_muni"],
            "dispersion_without_effects": first["dispersion_pooled"], "dispersion_with_effects": first["dispersion_mixed"],
            "moran_i": i, "moran_p": p, "spatial_estimate": est, "spatial_low": est - half, "spatial_high": est + half,
            "spatial_edf": smooth["edf"], "converged": bool(first["converged"] and smooth["converged"])}


def curve_table(name: str, coefs: list[pd.Series], f: pd.DataFrame, knots: list[float]) -> pd.DataFrame:
    """Return the curve on a fixed grid, relative to its middle knot, with leave-one-department-out intervals."""
    bend, line, source = CURVES[name]
    t = np.array(knots)
    u = GRID if source == "share" else np.arange(-1.4, 1.41, 0.2)
    sd = f["share"].std(ddof=0) if source == "share" else 1.0  # the centre drops out
    db = sl.bend(u, t) - sl.bend(t[1:2], t)
    values = np.array([c[line] * (u - t[1]) / sd + c[bend] * db for c in coefs])
    rows = []
    for j, at in enumerate(u):
        k = sl.jackknife(values[0, j], values[1:, j])
        rows.append({"curve": name, "input": round(float(at), 2), "log_odds_vs_middle_knot": k["estimate"],
                     "low": k["low"], "high": k["high"]})
    return pd.DataFrame(rows)


def fit_all(f: pd.DataFrame, tests: list[sl.Test], cache: Path) -> dict[str, list[pd.Series]]:
    """Return each test's coefficients: the full fit, then the fit without each department."""
    jobs = []
    for t in tests:
        sub, terms = sl.test_frame(f, t)
        jobs += [(t.name, g, sub if g == 0 else sub[sub["departamento"] != g], terms)
                 for g in [0, *sorted(sub["departamento"].unique())]]
    with ThreadPoolExecutor(WORKERS) as pool:
        done = list(pool.map(lambda j: coefficients(cache, f"{j[0]}_{j[1]}", j[2], j[3]), jobs))
    return {t.name: [c for (name, *_), c in zip(jobs, done, strict=True) if name == t.name] for t in tests}


def education_slopes(f: pd.DataFrame, coefs: list[pd.Series]) -> list[dict[str, float]]:
    """Return the slope of education at three quantiles of the departments' earlier emigration."""
    rates, rows = f.groupby("departamento")[EARLIER].first(), []
    for q in (0.25, 0.5, 0.75):
        s = np.array([c["Education"] + c["Education_x_Earlier"] * rates.quantile(q) for c in coefs])
        rows.append({"earlier_emigration_quantile": q, **sl.jackknife(s[0], s[1:])})
    return rows


def verdict_tests(f: pd.DataFrame, tests: list[sl.Test], knots: dict[str, list[float]], cache: Path) -> None:
    """Fit the new tests in full and without each department; write results.csv, curves.csv and slopes.csv."""
    fits = fit_all(f, tests, cache)
    with ThreadPoolExecutor(WORKERS) as pool:
        checks = list(pool.map(lambda t: model_checks(t, *sl.test_frame(f, t)), tests))
    rows, curves, slopes = [], [], []
    for t, check in zip(tests, checks, strict=True):
        coefs = fits[t.name]
        own = np.array([c[t.terms[0]] for c in coefs]) * t.scale
        rows.append({"test": t.name, "municipalities": int(t.rows.sum()), **sl.jackknife(own[0], own[1:]),
                     "least_without_one": own[1:].min(), "most_without_one": own[1:].max(), **check})
        if t.name in CURVES:
            curves.append(curve_table(t.name, coefs, f, knots[t.name]))
        if t.name.startswith("B1"):
            slopes += education_slopes(f, coefs)
    out = pd.DataFrame(rows)
    out.insert(out.columns.get_loc("p") + 1, "p_holm", sl.holm(out["p"].to_numpy()))
    out.round(5).to_csv(HERE / "results.csv", index=False)
    pd.concat(curves).round(4).to_csv(HERE / "curves.csv", index=False)
    pd.DataFrame(slopes).round(4).to_csv(HERE / "education_slopes.csv", index=False)
    print(out.round(3).T.to_string(), pd.DataFrame(slopes).round(3).to_string(), sep="\n")


def invert(a: np.ndarray, b: np.ndarray, v: np.ndarray, rows: int) -> tuple[float, float]:
    """Return the values that the S bootstrap does not reject at 5%, in the model linearised at the full fit."""
    est, se = sl.cv1(a, b, 1, rows)
    ends = []
    for side in (-1, 1):
        near, far = 0.0, 1.0
        while sl.bootstrap_p(a, b, 1, est + side * far * se, -side * far, v, rows, "S") >= 0.05:
            near, far = far, far * 2
            if far > 64:
                break
        for _ in range(20):
            mid = (near + far) / 2
            inside = sl.bootstrap_p(a, b, 1, est + side * mid * se, -side * mid, v, rows, "S") >= 0.05
            near, far = (mid, far) if inside else (near, mid)
        ends.append(est + side * near * se)
    return ends[0], ends[1]


def bootstrap_four(f: pd.DataFrame) -> None:
    """Score bootstrap of the four published associations, all 2^17 sign vectors; write bootstrap.csv."""
    dep, y, n = f["departamento"].to_numpy(), f["y"].to_numpy(dtype=float), f["n"].to_numpy(dtype=float)
    v, pub = sl.signs(len(np.unique(dep)), None), sl.published()
    designs = {m: sl.published_design(f, m, own) for m, own in sl.FOUR.items()}
    jobs = [(m, terms) for m, own in designs.items() for terms in (own, own[1:])]
    with ThreadPoolExecutor(WORKERS) as pool:
        works = list(pool.map(lambda j: sl.run_extra("work", f, j[1]), jobs))
    rows = []
    for i, (m, terms) in enumerate(designs.items()):
        x = sl.design(f, terms)
        (a, b), (a0, b0) = (sl.products(k["z"].to_numpy(), k["w"].to_numpy(), x, dep, k["sd_dep"][0], k["sd_muni"][0])
                            for k in works[2 * i: 2 * i + 2])
        est, se = sl.cv1(a, b, 1, len(f))
        low, high = invert(a, b, v, len(f))
        _, z, w = sl.pooled_logit(y, n, x)
        pa, pb = sl.products(z, w, x, dep, 0.0, 0.0)
        _, z, w = sl.pooled_logit(y, n, np.delete(x, 1, axis=1))
        pa0, pb0 = sl.products(z, w, x, dep, 0.0, 0.0)
        pest, pse = sl.cv1(pa, pb, 1, len(f))
        rows.append({"association": m, "published": pub[m]["estimado"], "mixed_estimate": est, "mixed_cluster_se": se,
                     **{f"mixed_p_{k}": sl.bootstrap_p(a0, b0, 1, 0.0, est / se, v, len(f), k) for k in "SC"},
                     "mixed_low": low, "mixed_high": high, "pooled_estimate": pest, "pooled_cluster_se": pse,
                     **{f"pooled_p_{k}": sl.bootstrap_p(pa0, pb0, 1, 0.0, pest / pse, v, len(f), k) for k in "SC"}})
    out = pd.DataFrame(rows)
    out["mixed_p_S_holm4"] = sl.holm(out["mixed_p_S"].to_numpy())
    worst = float((out["mixed_estimate"] - out["published"]).abs().max())
    if worst > 1e-3:
        raise ValueError(f"the linearised model does not give the published estimates back: {worst}")
    out.round(5).to_csv(HERE / "bootstrap.csv", index=False)
    print(f"largest gap from the published estimates: {worst:.2g}", out.round(4).T.to_string(), sep="\n")


def main() -> None:
    """Reproduce the published urban coefficient, then run everything."""
    cache = Path(sys.argv[1])
    cache.mkdir(parents=True, exist_ok=True)
    f = sl.load_inputs()
    if set(f["departamento"]) & sl.test_department_codes():
        raise ValueError("the inputs hold a locked test department")
    f, tests, knots = sl.new_tests(f)
    terms = sl.published_design(f, "Urban", "Urban__urbana")
    gap = abs(coefficients(cache, "published_urban", f, terms)["Urban__urbana"] - sl.published()["Urban"]["estimado"])
    print(json.dumps({"published_urban_reproduced_within": float(gap), "knots": knots}))
    if gap > MATCH:
        raise ValueError("the published urban coefficient was not reproduced")
    bootstrap_four(f)
    verdict_tests(f, tests, knots, cache)


if __name__ == "__main__":
    main()
