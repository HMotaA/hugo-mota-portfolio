"""Prove that each test can fail and find what the design can detect. Simulated outcomes on the real inputs only.

The real 2018 emigrant counts are overwritten with zeros right after loading and never used here.
Usage: .venv/bin/python docs/checks/urban-shape/plants.py [replications]   (writes detectable.csv, bootstrap_size.csv,
plants.json)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json
import os
from concurrent.futures import ProcessPoolExecutor

os.environ.update(dict.fromkeys(["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"], "1"))
sys.path.insert(0, "docs/checks/urban-shape")
import numpy as np
import pandas as pd
import shape_lib as sl
from scipy import stats
from shape_lib import HERE, SEED

from src import spatial
from src.part2 import EARLIER, fit

BASE_RATE = 0.0383  # published share of households with an emigrant, 2008-2018
SPATIAL_SHARE = 0.35  # share of the municipality variance that is smooth over neighbours (gives Moran's I near 0.2)
NEW = 5
ALPHAS = {"alone": 0.05, "holm_first_step": 0.05 / NEW}
WORKERS = 3


def world() -> dict:  # type: ignore[type-arg]
    """Return inputs, designs and the published variance terms; the outcome is zeroed."""
    f = sl.load_inputs()
    f["y"] = 0
    f, tests, _ = sl.new_tests(f)
    w = spatial.weights(pd.read_csv("data/derived/vecinos_2002.csv"), f["muni_2002"].tolist(), spatial.CAP_KM)
    smooth = (np.eye(len(f)) + w) @ (np.eye(len(f)) + w)
    smooth /= np.sqrt((smooth**2).sum(axis=1, keepdims=True))
    designs = {}
    for t in tests:
        sub, terms = sl.test_frame(f, t)
        designs[t.name] = {"rows": t.rows, "x": sl.design(sub, terms), "scale": t.scale}
    four = {m: sl.design(f, sl.published_design(f, m, own)) for m, own in sl.FOUR.items()}
    return {"f": f, "w": w, "smooth": smooth, "designs": designs, "four": four, "pub": sl.published()}


def simulate(d: dict, model: str, shift: np.ndarray, rng: np.random.Generator, own_slope: bool = True,  # type: ignore[type-arg]
             extra_slope: np.ndarray | None = None) -> np.ndarray:
    """Draw emigrant-household counts: published slope and variances of a model, slopes varying by department."""
    f, p = d["f"], d["pub"][model]
    idx = np.unique(f["departamento"], return_inverse=True)[1]
    k, own = idx.max() + 1, f[sl.FOUR[model]].to_numpy()
    noise = np.sqrt(1 - SPATIAL_SHARE) * rng.normal(size=len(f)) + np.sqrt(SPATIAL_SHARE) * d["smooth"] @ rng.normal(
        size=len(f))
    slope = (p["estimado"] if own_slope else 0.0) + rng.normal(0, p["sd_slope"], k)[idx]
    eta = np.log(BASE_RATE / (1 - BASE_RATE)) + slope * own + rng.normal(0, p["sd_dep"], k)[idx] + p["sd_muni"] * noise
    if extra_slope is not None:
        eta = eta + rng.normal(0, p["sd_slope"], k)[idx] * extra_slope
    return rng.binomial(f["n"].to_numpy(), 1 / (1 + np.exp(-(eta + shift))))


def loo(y: np.ndarray, n: np.ndarray, x: np.ndarray, dep: np.ndarray) -> tuple[sl.Fit, np.ndarray]:
    """Return the full fit and the tested coefficient without each department (fast engine)."""
    full = sl.pql(y, n, x, dep)
    start = (np.log(max(full.sd_dep, 0.05)), np.log(full.sd_muni))
    return full, np.array([sl.pql(y[dep != g], n[dep != g], x[dep != g], dep[dep != g], start).beta[1]
                           for g in np.unique(dep)])


def one_test(job: tuple[str, int, float]) -> tuple[float, float]:
    """One simulated data set for a new test with a planted effect: estimate and standard error, in effect units."""
    name, rep, effect = job
    d, spec = W, W["designs"][name]
    rows, x = spec["rows"], spec["x"]
    column = np.zeros(len(rows))
    column[rows] = x[:, 1]
    distance = (column - column[rows].mean()) / column[rows].std() * rows if name.startswith("A2") else None
    rng = np.random.default_rng([SEED, sorted(d["designs"]).index(name), rep, int(effect != 0)])
    model = "Education" if name.startswith("B") else "Urban"
    y = simulate(d, model, column * effect / spec["scale"], rng, extra_slope=distance)[rows]
    full, rest = loo(y, d["f"]["n"].to_numpy()[rows], x, d["f"]["departamento"].to_numpy()[rows])
    j = sl.jackknife(full.beta[1] * spec["scale"], rest * spec["scale"])
    return j["estimate"], j["se"]


def one_boot(job: tuple[str, int, bool]) -> dict[str, float]:
    """One simulated data set for a published association: p-values of every method, true slope zero or published."""
    model, rep, true = job
    d, x = W, W["four"][model]
    rng = np.random.default_rng([SEED, 100 + list(sl.FOUR).index(model), rep, int(true)])
    n, dep = d["f"]["n"].to_numpy(), d["f"]["departamento"].to_numpy()
    y = simulate(d, model, np.zeros(len(n)), rng, own_slope=true)
    full, rest = loo(y, n, x, dep)
    null = np.delete(x, 1, axis=1)
    v = sl.signs(len(np.unique(dep)), 1999, rng)
    base = sl.pql(y, n, null, dep)
    out = {"jackknife": sl.jackknife(full.beta[1], rest)["p"]}
    out |= boot_mixed(y, n, x, dep, full, base, v)
    out |= boot_pooled(y, n, x, dep, v)
    out["wald"] = float(2 * stats.norm.sf(abs(full.beta[1]) / np.sqrt(np.linalg.inv(full.a.sum(axis=0))[1, 1])))
    return out


def boot_mixed(y: np.ndarray, n: np.ndarray, x: np.ndarray, dep: np.ndarray, full: sl.Fit, base: sl.Fit,  # noqa: PLR0913
               v: np.ndarray) -> dict[str, float]:
    """Score bootstrap of the mixed model linearised at the restricted fit."""
    est, se = sl.cv1(full.a, full.b, 1, len(y))
    a, b = restricted_products(y, n, x, dep, base)
    return {f"mixed_{k}": sl.bootstrap_p(a, b, 1, 0.0, est / se, v, len(y), k) for k in "SC"}


def restricted_products(y: np.ndarray, n: np.ndarray, x: np.ndarray, dep: np.ndarray, base: sl.Fit) -> tuple[
        np.ndarray, np.ndarray]:
    """Rebuild the restricted fit's working response and weights, and its cross-products with the full design."""
    null, idx = np.delete(x, 1, axis=1), np.unique(dep, return_inverse=True)[1]
    eta = np.log((y + 0.5) / (n - y + 0.5))
    for _ in range(30):
        mu = 1 / (1 + np.exp(-eta))
        w = n * mu * (1 - mu)
        z = eta + (y - n * mu) / w
        r, d = z - null @ base.beta, 1 / (1 / w + base.sd_muni**2)
        u = (base.sd_dep**2 * np.bincount(idx, d * r) / (1 + base.sd_dep**2 * np.bincount(idx, d)))[idx]
        new = null @ base.beta + u + base.sd_muni**2 * d * (r - u)
        step, eta = np.abs(new - eta).max(), new
        if step < 1e-8:
            break
    return sl.products(z, w, x, dep, base.sd_dep, base.sd_muni)


def boot_pooled(y: np.ndarray, n: np.ndarray, x: np.ndarray, dep: np.ndarray, v: np.ndarray) -> dict[str, float]:
    """The method as published: a pooled logit, linearised at the restricted estimates, no random effects."""
    _, z, w = sl.pooled_logit(y, n, x)
    est, se = sl.cv1(*sl.products(z, w, x, dep, 0.0, 0.0), 1, len(y))
    _, z0, w0 = sl.pooled_logit(y, n, np.delete(x, 1, axis=1))
    a, b = sl.products(z0, w0, x, dep, 0.0, 0.0)
    return {f"pooled_{k}": sl.bootstrap_p(a, b, 1, 0.0, est / se, v, len(y), k) for k in "SC"}


def concentration(x: np.ndarray, dep: np.ndarray) -> dict[str, float]:
    """How much of the tested column's own variation (after the other terms) sits in few departments; inputs only."""
    other = np.delete(x, 1, axis=1)
    r = x[:, 1] - other @ np.linalg.lstsq(other, x[:, 1], rcond=None)[0]
    share = pd.Series(r**2).groupby(dep).sum().to_numpy() / (r @ r)
    return {"largest_department_share": round(float(share.max()), 3),
            "effective_departments": round(float(1 / (share**2).sum()), 1)}


def detectable(null: np.ndarray, alpha: float, df: int) -> float:
    """Smallest effect found in at least 80% of simulations, adding it to the estimates of the no-effect runs."""
    crit = stats.t.ppf(1 - alpha / 2, df)

    def power(e: float) -> float:
        return float(np.mean(np.abs(null[:, 0] + e) / null[:, 1] > crit))

    low, high = 0.0, 20 * float(np.median(null[:, 1]))
    for _ in range(40):
        mid = (low + high) / 2
        low, high = (low, mid) if power(mid) >= 0.8 else (mid, high)
    return high


def brute_force_agrees() -> float:
    """Compare the fast bootstrap with refitting each bootstrap sample by least squares; return the largest gap in p."""
    rng = np.random.default_rng(SEED)
    dep = np.repeat(np.arange(6), 9)
    x = np.column_stack([np.ones(54), rng.normal(size=(54, 2))])
    y = x @ [1, 0.3, 0] + rng.normal(size=54)
    a = np.stack([x[dep == g].T @ x[dep == g] for g in range(6)])
    b = np.stack([x[dep == g].T @ y[dep == g] for g in range(6)])
    keep, gaps = [0, 2], []
    est, se = sl.cv1(a, b, 1, 54)
    v = sl.signs(6, None)
    r0 = np.linalg.lstsq(x[:, keep], y, rcond=None)[0]
    fitted = x[:, keep] @ r0
    left_out = np.concatenate([y[dep == g] - x[dep == g][:, keep] @ np.linalg.lstsq(
        x[dep != g][:, keep], y[dep != g], rcond=None)[0] for g in range(6)])
    for kind, resid in (("C", y - fitted), ("S", left_out)):
        slow = []
        for row in v:
            star = fitted + row[dep] * resid
            e, s = sl.cv1(a, np.stack([x[dep == g].T @ star[dep == g] for g in range(6)]), 1, 54)
            slow.append(abs(e / s))
        fast = sl.bootstrap_p(a, b, 1, 0.0, est / se, v, 54, kind)
        gaps.append(abs(float(np.mean(np.array(slow) >= abs(est / se) - 1e-10)) - fast))
    return float(max(gaps))


W = world()


def share_beyond(got: np.ndarray, crit: float) -> float:
    """Return the share of rows (estimate, standard error) whose t passes the critical value."""
    return float(np.mean(np.abs(got[:, 0]) / got[:, 1] > crit))


def detectable_row(name: str, spec: dict, dep: np.ndarray, reps: int, pool: ProcessPoolExecutor) -> dict[str, object]:
    """Return one test's false alarms, detectable effects and how often a planted one is found."""
    df = len(np.unique(dep[spec["rows"]])) - 1
    null = np.array(list(pool.map(one_test, [(name, r, 0.0) for r in range(reps)], chunksize=20)))
    row = {"test": name, "municipalities": int(spec["rows"].sum()), "departments": df + 1,
           **concentration(spec["x"], dep[spec["rows"]]), "median_se": float(np.median(null[:, 1]))}
    for label, alpha in ALPHAS.items():
        crit = stats.t.ppf(1 - alpha / 2, df)
        effect = detectable(null, alpha, df)
        planted = np.array(list(pool.map(one_test, [(name, r, effect) for r in range(reps)], chunksize=20)))
        row |= {f"false_alarms_{label}": share_beyond(null, crit), f"detectable_{label}": effect,
                f"planted_found_{label}": share_beyond(planted, crit),
                f"planted_mean_estimate_{label}": float(planted[:, 0].mean())}
    return row


def bootstrap_sizes(reps: int, pool: ProcessPoolExecutor) -> list[dict[str, object]]:
    """Return how often each bootstrap rejects at 5%, for the four associations, at a zero and a published slope."""
    size = []
    for model in sl.FOUR:
        for true in (False, True):
            res = pd.DataFrame(pool.map(one_boot, [(model, r, true) for r in range(reps)], chunksize=20))
            size.append({"association": model, "true_slope": "published" if true else "zero",
                         **(res < 0.05).mean().to_dict()})
    return size


def main() -> None:
    """Run the plants, the detectable effects and the size and power of the bootstrap."""
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 250
    f, dep = W["f"], W["f"]["departamento"].to_numpy()
    if set(dep) & sl.test_department_codes():
        raise ValueError("the inputs hold a locked test department")
    rng = np.random.default_rng(SEED)
    base = [spatial.moran(np.sqrt(1 - SPATIAL_SHARE) * rng.normal(size=len(f)) + np.sqrt(SPATIAL_SHARE) * W["smooth"]
                          @ rng.normal(size=len(f)), W["w"]) for _ in range(300)]
    notes = {"moran_of_simulated_municipality_effects": round(float(np.mean(base)), 3),
             "bootstrap_vs_brute_force_gap": brute_force_agrees(), "replications": reps}
    with ProcessPoolExecutor(WORKERS) as pool:
        rows = [detectable_row(name, spec, dep, reps, pool) for name, spec in W["designs"].items()]
        size = bootstrap_sizes(reps, pool)
    pd.DataFrame(rows).round(4).to_csv(HERE / "detectable.csv", index=False)
    pd.DataFrame(size).round(4).to_csv(HERE / "bootstrap_size.csv", index=False)
    notes["r_engine"] = through_r()
    (HERE / "plants.json").write_text(json.dumps(notes, indent=1) + "\n", encoding="utf-8")
    print(pd.DataFrame(rows).round(3).T.to_string(), pd.DataFrame(size).round(3).to_string(), json.dumps(notes), sep="\n")


def through_r() -> dict[str, dict[str, float]]:
    """One planted curve and one planted interaction through the R fitter of the real run, beside the fast engine."""
    found, planted = pd.read_csv(HERE / "detectable.csv").set_index("test")["detectable_holm_first_step"], {}
    f, tests, _ = sl.new_tests(W["f"].copy())
    for t in tests:
        if t.name not in {"A1_urban_curve", "B1_education_x_earlier"}:
            continue
        effect, x = 1.5 * float(found[t.name]), W["designs"][t.name]["x"]
        rng = np.random.default_rng([SEED, 7])
        y = simulate(W, "Education" if t.name.startswith("B") else "Urban", x[:, 1] * effect / t.scale, rng)
        r = fit(f.assign(y=y), [(t.name, t.terms)], Path("src/glmm.R"), "gam").set_index("termino")["estimado"]
        q = sl.pql(y, f["n"].to_numpy(), x, f["departamento"].to_numpy())
        planted[t.name] = {"planted": effect, "r_estimate": float(r[t.terms[0]]) * t.scale,
                           "fast_estimate": float(q.beta[1]) * t.scale}
    return planted


if __name__ == "__main__":
    assert EARLIER in W["f"]
    main()
