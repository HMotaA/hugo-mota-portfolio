"""Harder tests of the municipal-history finding (RULE.md, addendum 1). Tables hold totals and scores only.

Run from the project root: .venv/bin/python docs/checks/municipal-history/stress.py PART [WORKERS]
PART: check, map, error, halves, beside, beside_gp, noise, concentration
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json
import os
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from functools import cache

os.environ.update(dict.fromkeys(["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                                 "VECLIB_MAXIMUM_THREADS"], "1"))
import numpy as np
import pandas as pd
from scipy.special import expit

sys.path.insert(0, "docs/checks/municipal-history")
import common as c
from falsify import spread

from src import predict_base as pb
from src import predict_ml
from src.inference import jackknife as delete_one
from src.part2 import fit, model_frame, model_specs

RUNS = 200
S_GRID, M_GRID, LINKS = [0, 0.5, 0.75, 1, 1.25, 1.5, 2, 1.3, 1.35, 1.4], [0, 0.10, 0.25, 0.40], [0, 0.25, 0.5, 0.75, 1]
Z = np.random.default_rng(0).normal(size=100_000)
RELIABILITY = [1.0, 0.9, 0.8, 0.7, 0.6, 0.5]
LAMBDAS, DRAWS = [0.5, 1.0, 1.5, 2.0], 6


def rng_for(part: int, *more: int) -> np.random.Generator:
    """Return the generator of one part and run."""
    return np.random.default_rng(np.random.SeedSequence([*c.SEED, 100 + part, *more]))


def log_var(s: float) -> float:
    """Return the variance of log r when logit r is normal around 0 with SD s."""
    return float(np.var(np.log(expit(s * Z))))


def s_for(variance: float) -> float:
    """Return the s whose log r has this variance."""
    lo, hi = 0.0, 8.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if log_var(mid) < variance else (lo, mid)
    return (lo + hi) / 2


@cache
def base(version: str) -> dict:
    """Return one version's counts, spreads, fold inputs and (b)'s input, as arrays in one municipality order."""
    x = c.counts(version).sort_values("muni_2002").reset_index(drop=True)
    data, geo, config = c.inputs()
    x[pb.EARLIER] = x["muni_2002"].map(data.set_index("muni_2002")[pb.EARLIER])
    dep = x["departamento"].to_numpy()
    folds, frames = [], []
    for g in np.unique(dep):
        tr, te = pb.fold_frames(data, geo, config, int(g))
        ztr, zte = pb.standardise(tr, te, pb.INPUTS)
        z = pd.DataFrame(np.vstack([ztr, zte]), index=[*tr["muni_2002"], *te["muni_2002"]]).loc[x["muni_2002"]]
        folds.append((dep != g, z.to_numpy()))
        frames.append((int(g), tr, te))
    (mh, vh), (my, vy) = spread(x["k"], x["n"], x["departamento"]), spread(x["y"], x["n"], x["departamento"])
    return {"x": x, "dep": dep, "codes": np.unique(dep, return_inverse=True)[1], "n": x["n"].to_numpy(),
            "k": x["k"].to_numpy(), "y": x["y"].to_numpy(), "prev": x[pb.EARLIER].to_numpy(), "folds": folds,
            "frames": frames, "mh": mh, "vh": vh, "my": my, "vy": vy}


def demean(v: np.ndarray, codes: np.ndarray) -> np.ndarray:
    """Return values minus their department's mean."""
    return v - (np.bincount(codes, v) / np.bincount(codes))[codes]


def logit_fit(x: np.ndarray, y: np.ndarray, n: np.ndarray) -> np.ndarray:
    """Return a binomial GLM's coefficients (Newton steps)."""
    b = np.zeros(x.shape[1])
    b[0] = np.log((y.sum() + 0.5) / (n.sum() - y.sum() + 0.5))
    for _ in range(50):
        p = expit(x @ b)
        step = np.linalg.solve((x * (n * p * (1 - p))[:, None]).T @ x, x.T @ (y - n * p))
        b += step
        if np.abs(step).max() < 1e-9:
            return b
    raise RuntimeError("the simple model did not converge")


def errors(d: dict, y: np.ndarray, n: np.ndarray, hist: np.ndarray | None, conditions: bool = False) -> np.ndarray:
    """Return each municipality's held-out error in points: (b) when hist is None, else history (and conditions)."""
    out = np.zeros(len(n))
    for train, z in d["folds"]:
        cols = [np.ones(len(n)), d["prev"] / 10 if hist is None else hist + 4]
        x = np.column_stack([*cols, z] if conditions else cols)
        p = expit(x[~train] @ logit_fit(x[train], y[train], n[train]))
        out[~train] = np.abs(100 * (p - y[~train] / n[~train]))
    return out


def slope(d: dict, k: np.ndarray, y: np.ndarray, nk: np.ndarray, ny: np.ndarray) -> float:
    """Return the within-department least-squares slope of the outcome logit on the history logit."""
    h, o = demean(pb.emp_logit(k, nk), d["codes"]), demean(pb.emp_logit(y, ny), d["codes"])
    return float(h @ o / (h @ h))


def draw(d: dict, s: float, m: float, link: float, rng: np.random.Generator, even: float | None = None) -> tuple:
    """Return simulated (k, y). With `even` = s of the uneven world: its true places, reported evenly and dated right."""
    vu = log_var(s if even is None else even)
    size = len(d["n"])
    r = rng.normal(0, 1, size)
    th = rng.normal(0, 1, size) * np.sqrt(max(d["vh"] - vu, 0))
    ty = link * th + rng.normal(0, 1, size) * np.sqrt(max(d["vy"] - vu - link**2 * max(d["vh"] - vu, 0), 0))
    u = np.log(expit(s * r)) - np.log(expit(s * Z)).mean()
    k = rng.binomial(d["n"], expit(d["mh"] + th + u))
    y = rng.binomial(d["n"], expit(d["my"] + ty + u))
    late = rng.binomial(k, m)
    return k - late, np.minimum(y + late, d["n"])


def one_run(d: dict, k: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """Return the gain of (h) over (b) and the slope of one data set."""
    gain = errors(d, y, d["n"], None).mean() - errors(d, y, d["n"], pb.emp_logit(k, d["n"])).mean()
    return float(gain), slope(d, k, y, d["n"], d["n"])


def real(version: str) -> tuple[float, float]:
    """Return the data's gain and slope."""
    d = base(version)
    return one_run(d, d["k"], d["y"])


def check() -> None:
    """The fast model must give the study's own errors for (b) and (h)."""
    s = pd.read_csv(c.WORK / "fast.csv")
    for v in ("any", "one"):
        d = base(v)
        for m, h in (("b", None), ("h", pb.emp_logit(d["k"], d["n"]))):
            p = s[(s["version"] == v) & (s["modelo"] == m)].sort_values("muni_2002")
            worst = np.abs(errors(d, d["y"], d["n"], h) - (100 * (p["pred"] - p["y"] / p["n"])).abs().to_numpy()).max()
            print(v, m, f"largest difference {worst:.1e}")
            if not worst < 1e-6:
                raise ValueError("the fast model is not the study's")
        full = errors(d, d["y"], d["n"], pb.emp_logit(d["k"], d["n"]), True).mean()
        print(v, "gain and slope", np.round(real(v), 3), "history and conditions, error", round(full, 3),
              "within SDs", round(d["vh"] ** 0.5, 3), round(d["vy"] ** 0.5, 3))


def cell(args: tuple) -> dict:
    """Return one cell of the map."""
    version, i, j, q = args
    d, s, m, link = base(version), S_GRID[i], M_GRID[j], LINKS[q]
    runs = np.array([one_run(d, *draw(d, s, m, link, rng_for(1, i, j, q, r))) for r in range(RUNS)])
    (gl, gm, gh), (sl, sm, sh) = (np.quantile(runs[:, a], [0.025, 0.5, 0.975]) for a in (0, 1))
    gain, slp = real(version)
    possible = log_var(s) <= min(d["vh"], d["vy"])
    return {"version": version, "s": s, "reports_low": expit(-1.6448536 * s), "reports_high": expit(1.6448536 * s),
            "misdated": m, "true_link": link, "gain_lo": gl, "gain_median": gm, "gain_hi": gh, "slope_lo": sl,
            "slope_median": sm, "slope_hi": sh, "possible": possible,
            "gain_reached": bool(gain <= gh), "slope_reached": bool(slp <= sh),
            "could_produce_the_data": bool(possible and gl <= gain <= gh and sl <= slp <= sh)}


def draw_map(workers: int) -> None:
    """Write the map of false and true links."""
    jobs = [(v, i, j, q) for v in ("any", "one") for i in range(len(S_GRID)) for j in range(len(M_GRID))
            for q in range(len(LINKS))]
    jobs = [a for a in jobs if a[1] < 7 or a[3] == 0]  # amendment 2: finer near the ceiling, no true link
    with ProcessPoolExecutor(max_workers=workers) as pool:
        t = pd.DataFrame(list(pool.map(cell, jobs)))
    t = t.sort_values(["version", "true_link", "s", "misdated"])
    t.round(3).to_csv(c.HERE / "map.csv", index=False)
    for v in ("any", "one"):
        z = t[(t["version"] == v) & (t["true_link"] == 0)]
        print(v, "no true link: gain median, 97.5th, slope median")
        print(z.pivot(index="s", columns="misdated", values=["gain_median", "gain_hi", "slope_median"]).round(2))
        print(t[(t["version"] == v) & t["could_produce_the_data"]].groupby("true_link")[["s", "misdated"]].agg(list))


def link_for(d: dict, s: float, m: float, target: float) -> float:
    """Return the true link whose mean simulated slope (40 runs, same draws) equals the target."""
    lo, hi = -0.5, 1.6
    for _ in range(12):
        mid = (lo + hi) / 2
        got = np.mean([slope(d, *draw(d, s, m, mid, rng_for(2, r)), d["n"], d["n"]) for r in range(40)])
        lo, hi = (mid, hi) if got < target else (lo, mid)
    return (lo + hi) / 2


def error_job(args: tuple) -> dict:
    """Return, for one level of unevenness, the false gain and the part of the gain due to error."""
    version, level, s, m = args
    d = base(version)
    gain, slp = real(version)
    link = link_for(d, s, m, slp)
    world = np.array([one_run(d, *draw(d, s, m, link, rng_for(3, r)))[0] for r in range(RUNS)])
    clean = np.array([one_run(d, *draw(d, 0, 0, link, rng_for(3, r), even=s))[0] for r in range(RUNS)])
    false = np.array([one_run(d, *draw(d, s, m, 0, rng_for(4, r))) for r in range(RUNS)])
    part = 1 - clean.mean() / world.mean()
    return {"version": version, "level": level, "s": s, "misdated": m,
            "possible": log_var(s) <= min(d["vh"], d["vy"]), "data_gain": gain, "true_link_needed": link,
            "gain_with_error": world.mean(), "gain_without_error": clean.mean(), "part_due_to_error": part,
            "false_gain_median": np.median(false[:, 0]), "false_gain_hi": np.quantile(false[:, 0], 0.975),
            "data_slope": slp, "false_slope_hi": np.quantile(false[:, 1], 0.975),
            "stands": bool(gain > np.quantile(false[:, 0], 0.975) and part <= 0.5)}


def levels() -> tuple[dict[str, float], float]:
    """Return s for each level of part 2, and the bound on wrong dates."""
    q = json.loads((c.HERE / "quality.json").read_text())
    return {k: s_for(v) for k, v in q["reporting_log_variance"].items()}, q["misdated_bound"]


def error_part(workers: int) -> None:
    """Write how much of the gain could be error at each level the census supports, and at s = 1."""
    lv, bound = levels()
    jobs = [(v, k, s, m) for v in ("any", "one") for k, s in [*lv.items(), ("s = 1", 1.0)] for m in (0.0, bound)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        t = pd.DataFrame(list(pool.map(error_job, jobs)))
    d = base("any")
    q = pd.read_csv(c.WORK / "quality.csv").sort_values("muni_2002")
    seen = ((q["visible"] + 0.5) / (q["declaring"] + 0.5)).to_numpy()
    k, y = (np.minimum(d[a] / seen, d["n"] - 1) for a in ("k", "y"))
    fixed = one_run(d, k, y)
    t.round(3).to_csv(c.HERE / "error_part.csv", index=False)
    (c.HERE / "listing_corrected.json").write_text(json.dumps(dict(zip(["gain", "slope"], np.round(fixed, 2).tolist(),
                                                                       strict=True))) + "\n")
    print(t.round(3).to_string(), "corrected for listing: gain, slope", np.round(fixed, 2))


def halves(workers: int) -> None:
    """Write the split-half results: history from one half of the households, outcome from the other."""
    t = pd.read_csv(c.WORK / "municipal_history.csv").sort_values("muni_2002")
    both = t["both_periods"].to_numpy()
    kinds = np.column_stack([t["early"] - both, t["late"] - both, both, t["n"] - t["early"] - t["late"] + both])
    rows = []
    for v in ("any", "one"):
        d, use = base(v), kinds if v == "any" else kinds * np.array([1, 1, 0, 1])
        for r in range(RUNS):
            rng = rng_for(5, r)
            a = np.array([rng.multivariate_hypergeometric(row, row.sum() // 2) for row in use])
            b = use - a
            ka, kb, y, na, nb = a[:, 0] + a[:, 2], b[:, 0] + b[:, 2], b[:, 1] + b[:, 2], a.sum(axis=1), b.sum(axis=1)
            ha, hb = pb.emp_logit(ka, na), pb.emp_logit(kb, nb)
            eb, eh = errors(d, y, nb, None), errors(d, y, nb, ha)
            zs = [demean(q, d["codes"]) for q in (ha, hb, pb.emp_logit(y, nb))]
            boot = boot_low(eb - eh, d["codes"])
            rows.append({"version": v, "error_b": eb.mean(), "error_h": eh.mean(), "gain": (eb - eh).mean(),
                         "gain_low": boot, "rule": float((eb - eh).mean() >= 0.5 and boot > 0),
                         "slope": zs[0] @ zs[2] / (zs[0] @ zs[0]), "reliability_of_a_half": np.corrcoef(zs[0], zs[1])[0, 1],
                         "y_a": 0.0})
            a_out = demean(pb.emp_logit(a[:, 1] + a[:, 2], na), d["codes"])
            rows[-1]["slope_instrument"] = (zs[0] @ zs[2] / (zs[0] @ zs[1]) + zs[1] @ a_out / (zs[0] @ zs[1])) / 2
    out = pd.DataFrame(rows).drop(columns="y_a").groupby("version").agg(
        ["mean", lambda s: s.quantile(0.025), lambda s: s.quantile(0.975)])
    out.columns = [f"{a}_{b}" for a, _ in out.columns[::3] for b in ("mean", "lo", "hi")]
    out.round(3).to_csv(c.HERE / "halves.csv")
    print(out.round(3).T.to_string())


def boot_low(diff: np.ndarray, codes: np.ndarray) -> float:
    """Return the lower end of the study's interval for a gain: 2,000 resamples of whole departments."""
    sums, counts, k = np.bincount(codes, diff), np.bincount(codes), codes.max() + 1
    pick = np.random.default_rng(np.random.SeedSequence(pb.SEED).spawn(2)[1]).integers(0, k, (2000, k))
    return float(np.quantile(sums[pick].sum(axis=1) / counts[pick].sum(axis=1), 0.025))


def null_world(d: dict, s: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Simulate later emigration that depends on true history only; conditions keep their relation to history."""
    noise = 1 / (d["k"] + 0.5) + 1 / (d["n"] - d["k"] + 0.5)
    z, vu = pb.emp_logit(d["k"], d["n"]), log_var(s)
    inside = demean(z, d["codes"]) * d["vh"] / (d["vh"] + noise)
    df = len(z) - len(np.unique(d["codes"]))
    true = inside * np.sqrt(max(d["vh"] - vu, 0) / (inside @ inside / df))
    seen = slope(d, d["k"], d["y"], d["n"], d["n"]) * (d["vh"] + noise.mean())  # covariance within departments
    link = (seen - vu) / (d["vh"] - vu)
    # departments: the outcome's level follows history's with the same link, plus a department's own part
    means_h, means_y = (np.bincount(d["codes"], a) / np.bincount(d["codes"]) for a in (d["mh"], d["my"]))
    rest = means_y - link * means_h
    level = link * means_h + rest.mean() + rng.normal(0, rest.std(ddof=1), len(rest))
    ty = link * true + rng.normal(0, np.sqrt(max(d["vy"] - vu - link**2 * (d["vh"] - vu), 0)), len(z))
    u = np.log(expit(s * rng.normal(size=len(z)))) - np.log(expit(s * Z)).mean()
    return rng.binomial(d["n"], expit(d["mh"] + true + u)), rng.binomial(d["n"], expit(level[d["codes"]] + ty + u))


def extra(d: dict, k: np.ndarray, y: np.ndarray) -> tuple[float, float, float]:
    """Return the error with history alone, the extra gain of the 12 conditions beside it, and the slope."""
    h = pb.emp_logit(k, d["n"])
    alone = errors(d, y, d["n"], h).mean()
    return alone, alone - errors(d, y, d["n"], h, True).mean(), slope(d, k, y, d["n"], d["n"])


def beside_job(args: tuple) -> dict:
    """Return the null distribution of the conditions' extra gain for one version and unevenness."""
    version, name, s = args
    d = base(version)
    runs = np.array([extra(d, *null_world(d, s, rng_for(6, r))) for r in range(RUNS)])
    got = extra(d, d["k"], d["y"])
    hi = np.quantile(runs[:, 1], 0.975)
    return {"version": version, "level": name, "s": s, "data_error_history": got[0], "data_extra_gain": got[1],
            "null_error_history": runs[:, 0].mean(), "null_slope": runs[:, 2].mean(), "data_slope": got[2],
            "null_extra_lo": np.quantile(runs[:, 1], 0.025), "null_extra_median": np.median(runs[:, 1]),
            "null_extra_hi": hi, "survives": bool(got[1] > hi)}


def beside(workers: int) -> None:
    """Write whether the 2002 conditions' extra gain beside history survives the null."""
    jobs = [(v, n, s) for v in ("any", "one") for n, s in (("even", 0.0), ("supported", levels()[0]["supported"]),
                                                          ("s = 1", 1.0))]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        t = pd.DataFrame(list(pool.map(beside_job, jobs)))
    t.round(3).to_csv(c.HERE / "beside.csv", index=False)
    print(t.round(3).to_string())


def gp_job(args: tuple) -> float:
    """Return one held-out department's summed error of (e+h) minus that of (h), on one null data set (cached)."""
    name, s, run, f = args
    path = c.WORK / "gp" / f"{name}_{run:02d}_{f:02d}.txt"
    if not path.exists():
        d = base("any")
        k, y = null_world(d, s, rng_for(7, run))
        g, tr, te = d["frames"][f]
        new = pd.DataFrame({"muni_2002": d["x"]["muni_2002"], c.HIST: pb.emp_logit(k, d["n"]), "y": y, "n": d["n"]})
        tr, te = (q.drop(columns=["y", "n"]).merge(new, on="muni_2002") for q in (tr, te))
        predict_ml.INPUTS = [*pb.INPUTS, c.HIST]
        p = predict_ml.model_e(tr, te, 1000 * run + f, False)[0]["pred"].to_numpy()
        gp = np.abs(100 * (p - te["y"] / te["n"])).sum()
        h = errors(d, y, d["n"], pb.emp_logit(k, d["n"]))[d["dep"] == g].sum()
        path.parent.mkdir(exist_ok=True)
        path.write_text(f"{h - gp}")
    return float(path.read_text())


def beside_gp(workers: int) -> None:
    """Write the null extra gain of the Gaussian process beside history, 12 data sets per level."""
    rows = []
    for name, s in (("supported", levels()[0]["supported"]), ("s1", 1.0)):
        jobs = [(name, s, r, f) for r in range(12) for f in range(18)]
        with ProcessPoolExecutor(max_workers=workers) as pool:
            got = np.array(list(pool.map(gp_job, jobs))).reshape(12, 18).sum(axis=1) / 266
        rows.append({"level": name, "runs": 12, "null_extra_min": got.min(), "null_extra_median": np.median(got),
                     "null_extra_max": got.max()})
        pd.DataFrame(rows).round(3).to_csv(c.HERE / "beside_gp.csv", index=False)
        print(rows[-1], flush=True)


def jack(full: np.ndarray, rest: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return the interval ends from the estimates without each department (rows), t with 17 degrees of freedom."""
    j = delete_one(full, rest)
    return j.low, j.high


def linear(d: dict, columns: tuple, keep: np.ndarray, rel: float) -> np.ndarray:
    """Return history's slope alone, the urban share's and history's together, for a reliability of history."""
    o, h, *others = columns
    codes = np.unique(d["dep"][keep], return_inverse=True)[1]
    x = np.column_stack([demean(v[keep], codes) for v in (h, *others)])
    y, one = demean(o[keep], codes), demean(h[keep], codes)
    xx = x.T @ x
    xx[0, 0] -= (1 - rel) * (one @ one)
    b = np.linalg.solve(xx, x.T @ y)
    return np.array([one @ y / (rel * (one @ one)), b[1], b[0]])


def noisy_fits(frame: pd.DataFrame, noisy: list[tuple], keys: list[tuple], workers: int) -> np.ndarray:
    """Refit both models on every noisy history, in full and without each department: 19 x histories x 3."""
    own = [c.HIST, "m_" + c.HIST]
    specs = [("alone", own), ("urban", dict(model_specs())["Urban"] + own)]
    jobs = [(i, g) for g in [0, *np.unique(frame["departamento"])] for i in range(len(noisy))]

    def job(a: tuple) -> np.ndarray:
        f = frame.assign(**{c.HIST: noisy[a[0]][1]})
        f = f[f["departamento"] != a[1]].copy()
        f["m_" + c.HIST] = f.groupby("departamento")[c.HIST].transform("mean")
        t = fit(f, specs, Path("src/glmm.R"), "bam").set_index(["modelo", "termino"])["estimado"]
        return t[keys].to_numpy()

    with ThreadPoolExecutor(max_workers=workers) as pool:
        return np.array(list(pool.map(job, jobs))).reshape(19, len(noisy), 3)


def simex(got: np.ndarray, noisy: list[tuple]) -> dict[str, np.ndarray]:
    """Return the estimates as measured and extrapolated back to no sampling noise, 19 x 3 each."""
    lam = np.array([a for a, _ in noisy])
    at = np.array([0.0, *LAMBDAS])
    means = np.stack([got[:, lam == a].mean(axis=1) for a in at], axis=1)  # 19 x 5 x 3
    back = np.array([[np.polyval(np.polyfit(at, means[g, :, q], 2), -1.0) for q in range(3)] for g in range(19)])
    return {"as measured": means[:, 0], "SIMEX, sampling noise removed": back}


def noise_part(workers: int) -> None:
    """Write the slope and the urban share corrected for noise in history: SIMEX and assumed reliabilities."""
    c.use_private_temp()
    frame = model_frame(*c.inputs()).sort_values("muni_2002").reset_index(drop=True)
    d = base("any")
    e = 1 / (d["k"] + 0.5) + 1 / (d["n"] - d["k"] + 0.5)
    h = pb.emp_logit(d["k"], d["n"])
    keys = [("alone", c.HIST), ("urban", "Urban__urbana"), ("urban", c.HIST)]
    draws = rng_for(8).normal(size=(DRAWS, len(h)))
    noisy = [(0.0, h)] + [(lam, h + np.sqrt(lam * e) * z) for lam in LAMBDAS for z in draws]

    def rows_of(method: str, est: np.ndarray, rest: np.ndarray) -> list[dict]:
        lo, hi = jack(est, rest)
        return [{"method": method, "model": m, "term": t, "estimate": est[q], "lo": lo[q], "hi": hi[q]}
                for q, (m, t) in enumerate(keys)]

    rows = []
    for name, est in simex(noisy_fits(frame, noisy, keys, workers), noisy).items():
        rows += rows_of(name, est[0], est[1:])
    others = frame[[t for t in dict(model_specs())["Urban"] if not t.startswith("m_") and t != pb.EARLIER
                    and t != "Urban__urbana"]].to_numpy()
    columns = (pb.emp_logit(d["y"], d["n"]), h, frame["Urban__urbana"].to_numpy(), *others.T)
    for rel in RELIABILITY:
        rest = np.array([linear(d, columns, d["dep"] != g, rel) for g in np.unique(d["dep"])])
        rows += rows_of(f"linear, reliability {rel}", linear(d, columns, np.ones(len(h), bool), rel), rest)
    t = pd.DataFrame(rows)
    t.round(3).to_csv(c.HERE / "noise.csv", index=False)
    print("reliability of history within departments", round(d["vh"] / (d["vh"] + e.mean()), 3))
    print(t.round(3).to_string())


def concentration(_: int) -> None:
    """Write the gain by department as ranges, and the gain without the departments that carry most of it."""
    rows = []
    for v in ("any", "one"):
        d = base(v)
        diff = errors(d, d["y"], d["n"], None) - errors(d, d["y"], d["n"], pb.emp_logit(d["k"], d["n"]))
        by, order = np.bincount(d["codes"], diff) / np.bincount(d["codes"]), np.argsort(-np.bincount(d["codes"], diff))
        q = np.quantile(by, [0, 0.25, 0.5, 0.75, 1])
        rows.append({"version": v, **dict(zip(["min", "q1", "median", "q3", "max"], q, strict=True)),
                     "departments_above_0": int((by > 0).sum()), "municipalities_above_0": float((diff > 0).mean()),
                     **{f"gain_without_top_{i}": diff[~np.isin(d["codes"], order[:i])].mean() for i in (1, 3, 5)}})
    pd.DataFrame(rows).round(2).to_csv(c.HERE / "concentration.csv", index=False)
    print(pd.DataFrame(rows).round(2).T.to_string())


if __name__ == "__main__":
    parts = {"map": draw_map, "error": error_part, "halves": halves, "beside": beside, "beside_gp": beside_gp,
             "noise": noise_part, "concentration": concentration}
    if sys.argv[1] == "check":
        check()
    else:
        parts[sys.argv[1]](int(sys.argv[2]) if len(sys.argv) > 2 else 3)
