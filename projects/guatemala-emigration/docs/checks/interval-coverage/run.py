"""Do the study's intervals do what they claim with 18 departments? A simulation (descriptive, computed after).

Plan, rules and seeds: PLAN.md in this folder. From the project root:
  .venv/bin/python docs/checks/interval-coverage/run.py check   <scratch>   the fast fitter against mgcv, 20 datasets
  .venv/bin/python docs/checks/interval-coverage/run.py sim     <scratch>   the simulation (resumable, 6 processes)
  .venv/bin/python docs/checks/interval-coverage/run.py table   <scratch>   coverage.csv, with Monte Carlo intervals
Simulated data are never written; <scratch> holds one row of estimates per simulated dataset.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import itertools
import os
import time
from concurrent.futures import ProcessPoolExecutor

for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ[_name] = "1"

import numpy as np  # noqa: E402 - one thread per process must be set first
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

sys.path[:0] = [".", str(Path(__file__).parent), str(Path(__file__).parents[1] / "cluster-intervals")]
from fitter import cr2, fit  # noqa: E402
from random_slope import random_slopes  # noqa: E402

from src import part2  # noqa: E402
from src.themes import load_config  # noqa: E402

HERE = Path(__file__).parent
SEED = 20261226
GLMM = Path("src/glmm.R")
SIMS, CHUNK, PROCESSES = 5000, 250, 6
SDS = (0.0, 0.15, 0.3, 0.5)
URBAN, EARLIER = "Urban__urbana", part2.EARLIER
# (model, condition, true average slopes); 0 gives false positives, the others power and coverage
MODELS = {"Urban": (URBAN, (0.0, -0.292876)), "Earlier": (EARLIER, (0.0, 0.292876, 0.716737))}
FIELDS = ["b", "se", "b_slope", "se_slope", "sd_slope", "se_jack", "se_cr2", "df_cr2", "mean18", "failed"]
BEGIN = np.log(np.array([0.8, 0.6]))


def design(name: str) -> dict:
    """Return the real inputs of one published model, sorted by department, and its fit (the simulation's truth)."""
    data = pd.read_csv("data/derived/dataset_dev.csv")
    frame = part2.model_frame(data, pd.read_csv("data/derived/geo_2002.csv"), load_config(Path("config/themes.json")))
    frame = frame.sort_values("departamento", kind="stable").reset_index(drop=True)
    term = MODELS[name][0]
    terms = [term, *(t for t in dict(part2.model_specs())[name] if t != term)]
    x = np.column_stack([frame[terms].to_numpy(float), np.ones(len(frame))])
    codes = frame["departamento"].to_numpy()
    start = np.r_[0, np.flatnonzero(np.diff(codes)) + 1, len(codes)]
    y, n = frame["y"].to_numpy(float), frame["n"].to_numpy(float)
    beta, cov, theta, _, ok = fit(x, x[:, 0].copy(), start, y, n, BEGIN)
    row = pd.read_csv("reports/part2_models.csv").set_index(["modelo", "termino"]).loc[(name, term)]
    mine = np.array([beta[0], np.sqrt(cov[0, 0]), np.exp(theta[1]), np.exp(theta[0])])
    gap = np.abs(mine - row[["estimado", "ee", "sd_dep", "sd_muni"]].to_numpy(float)).max()
    if not ok or gap > 2e-3:
        raise ValueError(f"{name}: the fitter does not give the published fit back (largest gap {gap})")
    return {"x": x, "start": start, "n": n, "beta": beta, "sd_muni": np.exp(theta[0]), "sd_dep": np.exp(theta[1]),
            "frame": frame, "terms": terms, "gap": gap}


def simulate(d: dict, slope: float, sd: float, rng: np.random.Generator, centred: bool = False) -> tuple:
    """Draw counts: the published fit with the condition's average slope replaced and one slope per department."""
    size = np.diff(d["start"])
    g = len(size)
    own = rng.normal(0, 1, g) * sd
    v = d["x"][:, 0]
    if centred:
        v = v - np.repeat(np.add.reduceat(v, d["start"][:-1]) / size, size)
    beta = np.r_[slope, d["beta"][1:]]
    eta = d["x"] @ beta + np.repeat(own, size) * v + np.repeat(rng.normal(0, d["sd_dep"], g), size)
    eta += rng.normal(0, d["sd_muni"], len(eta))
    y = rng.binomial(d["n"].astype(np.int64), 1 / (1 + np.exp(-eta))).astype(float)
    return y, slope + own.mean()


def without(d: dict, g: int) -> tuple[np.ndarray, np.ndarray]:
    """Return the rows kept and the new department starts when department g is left out."""
    a, b = d["start"][g], d["start"][g + 1]
    keep = np.r_[0:a, b : d["start"][-1]]
    return keep, np.r_[d["start"][: g + 1], d["start"][g + 2 :] - (b - a)]


def one(d: dict, y: np.ndarray, slopes: bool) -> list[float]:
    """Fit one dataset every way; returns FIELDS without the last two."""
    x, start, n = d["x"], d["start"], d["n"]
    z = x[:, 0].copy()
    beta, cov, theta, eta, ok = fit(x, z, start, y, n, BEGIN)
    failed = int(not ok)
    se_cr2, df = cr2(x, start, y, n, theta, eta, 0)
    left = []
    for g in range(len(start) - 1):
        keep, begin = without(d, g)
        b, _, _, _, ok = fit(x[keep], z[keep], begin, y[keep], n[keep], theta)
        failed += not ok
        left.append(b[0])
    k = len(left)
    jack = np.sqrt((k - 1) / k * np.sum((np.array(left) - beta[0]) ** 2))
    out = [np.nan] * 3
    if slopes:
        b, c, t, _, ok = fit(x, z, start, y, n, np.r_[theta, np.log(0.2)])
        failed += not ok
        out = [b[0], np.sqrt(c[0, 0]), np.exp(t[2])]
    return [beta[0], np.sqrt(cov[0, 0]), *out, jack, se_cr2, df, failed]


def arms() -> list[tuple]:
    """Return (model, SD index, slope index, centred) for every arm; the last two are the sensitivity."""
    main = [(m, s, b, False) for m, (_, slopes) in MODELS.items() for s, b in
            itertools.product(range(len(SDS)), range(len(slopes)))]
    return [*main, ("Urban", 2, 0, True), ("Urban", 2, 1, True)]


def chunk(job: tuple) -> str:
    """Simulate and fit one chunk of one arm, and save its estimates; skipped when the file exists."""
    folder, (name, s, b, centred), c = job
    path = Path(folder) / f"{name}_{s}_{b}_{int(centred)}_{c:03d}.npy"
    if path.exists():
        return "kept"
    d = design(name)
    code = [SEED, list(MODELS).index(name), s, b, int(centred), c]
    rng = np.random.default_rng(np.random.SeedSequence(code))
    rows = []
    for _ in range(CHUNK):
        y, mean18 = simulate(d, MODELS[name][1][b], SDS[s], rng, centred)
        got = one(d, y, name == "Urban")
        rows.append([*got[:-1], mean18, got[-1]])
    tmp = path.with_suffix(".tmp.npy")
    np.save(tmp, np.array(rows))
    tmp.rename(path)
    return "done"


def compare_fits(d: dict, i: int, rng: np.random.Generator) -> tuple[list[list], float, float]:
    """Fit simulated dataset i with the fast fitter and with mgcv; return the gaps and the seconds of each."""
    name = "Urban" if i < 14 else "Earlier"
    e, sd = d[name], SDS[i % 4]
    y, _ = simulate(e, MODELS[name][1][i % 2], sd, rng)
    frame = e["frame"].assign(y=y)
    keep, begin = without(e, i % 18)
    z = e["x"][:, 0].copy()
    pairs = [("full", np.arange(len(y)), e["start"], BEGIN), ("one out", keep, begin, BEGIN)]
    if name == "Urban":
        pairs.append(("slope", np.arange(len(y)), e["start"], np.r_[BEGIN, np.log(0.2)]))
    rows, slow, fast = [], 0.0, 0.0
    for kind, rows_kept, starts, theta in pairs:
        t0 = time.perf_counter()
        b, c, t, _, ok = fit(e["x"][rows_kept], z[rows_kept], starts, y[rows_kept], e["n"][rows_kept], theta)
        t1 = time.perf_counter()
        spec = [(name, e["terms"])]
        kept = frame.iloc[rows_kept]
        r = (random_slopes(kept, spec) if kind == "slope" else part2.fit(kept, spec, GLMM, "gam")).iloc[0]
        fast, slow = fast + t1 - t0, slow + time.perf_counter() - t1
        rows.append([i, name, kind, sd, ok, b[0] - r["estimado"], np.sqrt(c[0, 0]) - r["ee"],
                     np.exp(t[2]) - r["sd_pendiente"] if kind == "slope" else np.nan])
    return rows, slow, fast


def check(folder: Path) -> None:
    """Compare the fast fitter with the study's own mgcv scripts on 20 simulated datasets; stop if one differs."""
    d = {name: design(name) for name in MODELS}
    print({k: f"published fit given back within {v['gap']:.1e}" for k, v in d.items()})
    rng = np.random.default_rng(np.random.SeedSequence([SEED, 99]))
    rows, slow, fast = [], 0.0, 0.0
    for i in range(20):
        own, own_slow, own_fast = compare_fits(d, i, rng)
        rows, slow, fast = rows + own, slow + own_slow, fast + own_fast
    out = pd.DataFrame(rows, columns=["dataset", "model", "fit", "slope_sd", "converged", "d_estimate", "d_se", "d_sd"])
    out.round(6).to_csv(HERE / "fitter_check.csv", index=False)
    worst = out.groupby("fit")[["d_estimate", "d_se", "d_sd"]].agg(lambda v: v.abs().max())
    print(worst, "\nconverged", out["converged"].all())
    print(f"mean seconds: fast {fast / len(out):.4f}, mgcv {slow / len(out):.2f}")
    agrees = worst["d_estimate"].max() <= 0.01 and worst["d_se"].max() <= 0.01
    if not (agrees and out["converged"].all()):
        raise SystemExit("the fast fitter does not match mgcv")


def sim(folder: Path) -> None:
    """Run every chunk that has no file yet, arms interleaved so that a stopped run is still balanced."""
    jobs = [(str(folder), a, c) for c in range(SIMS // CHUNK) for a in arms()]
    t0 = time.time()
    with ProcessPoolExecutor(PROCESSES) as pool:
        for i, _ in enumerate(pool.map(chunk, jobs), 1):
            if i % 22 == 0:
                print(f"{i}/{len(jobs)} chunks, {time.time() - t0:.0f} s", flush=True)


def wilson(hits: int, n: int) -> tuple[float, float]:
    """Return the 95% Wilson interval of a share, in percent."""
    r = stats.binomtest(hits, n).proportion_ci(method="wilson")
    return 100 * r.low, 100 * r.high


def intervals(d: pd.DataFrame, name: str) -> dict[str, tuple]:
    """Return estimate, standard error and critical value of each interval."""
    z, t = stats.norm.ppf(0.975), lambda df: stats.t.ppf(0.975, df)
    out = {
        "model-based, z (published)": (d["b"], d["se"], z),
        "jackknife, t17 (later check)": (d["b"], d["se_jack"], t(17)),
        "jackknife, t12": (d["b"], d["se_jack"], t(12)),
        "CR2, Satterthwaite t": (d["b"], d["se_cr2"], t(d["df_cr2"])),
    }
    if name == "Urban":
        out["random slope, z (later check)"] = (d["b_slope"], d["se_slope"], z)
        out["random slope, t17"] = (d["b_slope"], d["se_slope"], t(17))
    else:
        out["model-based, t12"] = (d["b"], d["se"], t(12))
    return out


def table(folder: Path) -> None:
    """Write coverage.csv: per arm and interval, coverage and rejection rate with Monte Carlo intervals, and width."""
    rows = []
    for name, s, b, centred in arms():
        files = plain_errors.files(folder, f"{name}_{s}_{b}_{int(centred)}_*.npy")
        files = [f for f in files if ".tmp" not in f.name]
        d = pd.DataFrame(np.vstack([np.load(f) for f in files]), columns=FIELDS)
        slope = MODELS[name][1][b]
        has_sd = name == "Urban"
        for label, (est, se, crit) in intervals(d, name).items():
            low, high = est - crit * se, est + crit * se
            cover, reject = (low <= slope) & (slope <= high), (low > 0) | (high < 0)
            c18 = (low <= d["mean18"]) & (d["mean18"] <= high)
            rows.append({"model": name, "slope_sd": SDS[s], "slope_on": "within" if centred else "input",
                         "true_slope": slope, "interval": label, "sims": len(d), "coverage": 100 * cover.mean(),
                         "cov_low": wilson(cover.sum(), len(d))[0], "cov_high": wilson(cover.sum(), len(d))[1],
                         "excludes_0": 100 * reject.mean(), "exc_low": wilson(reject.sum(), len(d))[0],
                         "exc_high": wilson(reject.sum(), len(d))[1], "cover_mean_of_18": 100 * c18.mean(),
                         "bias": est.mean() - slope, "true_se": est.std(), "mean_se": se.mean(),
                         "median_width": (high - low).median(), "median_df_cr2": d["df_cr2"].median(),
                         "sd_hat_at_least_0238": 100 * (d["sd_slope"] >= 0.238018).mean() if has_sd else np.nan,
                         "sims_with_failed_fit": int((d["failed"] > 0).sum())})
    out = pd.DataFrame(rows)
    out.round(4).to_csv(HERE / "coverage.csv", index=False)
    print(out.round(3).to_string())


if __name__ == "__main__":
    where = Path(sys.argv[2])
    where.mkdir(parents=True, exist_ok=True)
    {"check": check, "sim": sim, "table": table}[sys.argv[1]](where)
