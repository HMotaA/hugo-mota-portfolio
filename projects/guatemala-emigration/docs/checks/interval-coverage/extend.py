"""Does the recommendation survive data that the random-slope model did not generate? (descriptive, computed after).

Plan, rules and seeds: the addendum in PLAN.md. Urban share only. From the project root, with a scratch folder:
  .venv/bin/python docs/checks/interval-coverage/extend.py calibrate <scratch>          share of neighbour correlation
  .venv/bin/python docs/checks/interval-coverage/extend.py sim       <scratch> 10:12    the arms, until that local time
  .venv/bin/python docs/checks/interval-coverage/extend.py table     <scratch>          coverage_extended.csv
  .venv/bin/python docs/checks/interval-coverage/extend.py holm      <scratch>          recommended_intervals.csv
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import time
from concurrent.futures import ProcessPoolExecutor

sys.path[:0] = [".", str(Path(__file__).parent)]
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import run  # noqa: E402 - sets one thread per process before numpy loads
from fitter import fit  # noqa: E402
from scipy import stats  # noqa: E402

from src.inference import holm as adjust  # noqa: E402
from src.part2 import EARLIER  # noqa: E402
from src.spatial import CAP_KM, moran, weights  # noqa: E402

SD, SIMS, CHUNK, PROCESSES = 0.24, 2000, 100, 3
SHARE = 1.0  # share of the municipality variance that follows the neighbour graph; from `calibrate` (PLAN.md)
SLOPES = (0.0, -0.292876)
# arm: (neighbour correlation, heavy-tailed slopes, adjusting variables' slopes vary)
ARMS = {"plain": (0, 0, 0), "neighbours": (1, 0, 0), "heavy tails": (0, 1, 0), "other slopes": (0, 0, 1),
        "all three": (1, 1, 1)}
ADJUST = [EARLIER, "dist_capital_km", "dist_frontera_mx_km"]


def setup() -> dict:
    """Return the urban design plus the neighbour graph's weights and the root of its smooth covariance."""
    d = run.design("Urban")
    w = weights(pd.read_csv("data/derived/vecinos_knn5_dev.csv"), d["frame"]["muni_2002"].tolist(), CAP_KM)
    link = (w > 0).astype(float)
    val, vec = np.linalg.eigh(np.diag(link.sum(axis=1)) - link)  # intrinsic autoregression: inverse of the Laplacian
    keep = val > 1e-9
    root = vec[:, keep] / np.sqrt(val[keep])
    centred = root.copy()
    for a, b in zip(d["start"][:-1], d["start"][1:], strict=True):
        centred[a:b] -= centred[a:b].mean(axis=0)
    size = np.diff(d["start"])
    within = (centred**2).sum() / (size - 1).sum()  # so that its spread within departments is 1, as the study's is
    return d | {"w": w, "root": root / np.sqrt(within), "adjust": [d["terms"].index(t) for t in ADJUST]}


def simulate(d: dict, arm: str, slope: float, rng: np.random.Generator, share: float) -> tuple[np.ndarray, float]:
    """Draw counts as run.simulate does, with the arm's departures from the random-slope model."""
    near, heavy, others = ARMS[arm]
    size = np.diff(d["start"])
    g = len(size)
    own = (rng.standard_t(3, g) / np.sqrt(3) if heavy else rng.normal(0, 1, g)) * SD
    eta = d["x"] @ np.r_[slope, d["beta"][1:]] + np.repeat(own, size) * d["x"][:, 0]
    if others:
        for j in d["adjust"]:
            draw = rng.standard_t(3, g) / np.sqrt(3) if heavy else rng.normal(0, 1, g)
            eta += np.repeat(draw * SD, size) * d["x"][:, j]
    eta += np.repeat(rng.normal(0, d["sd_dep"], g), size)
    muni = rng.normal(0, 1, len(eta))
    if near:
        muni = np.sqrt(1 - share) * muni + np.sqrt(share) * (d["root"] @ rng.normal(0, 1, d["root"].shape[1]))
    eta += d["sd_muni"] * muni
    return rng.binomial(d["n"].astype(np.int64), 1 / (1 + np.exp(-eta))).astype(float), slope + own.mean()


def fitted_moran(d: dict, y: np.ndarray) -> float:
    """Moran's I of the published model's fitted municipality effects."""
    _, _, theta, eta, _ = fit(d["x"], d["x"][:, 0].copy(), d["start"], y, d["n"], run.BEGIN)
    return moran(np.exp(2 * theta[0]) * (y - d["n"] / (1 + np.exp(-eta))), d["w"])


def calibrate(_: Path) -> None:
    """Print the real Moran's I on this graph and the simulated one by share; coverage is not looked at."""
    d = setup()
    print("real data, Urban model, k = 5 graph:", round(fitted_moran(d, d["frame"]["y"].to_numpy(float)), 3))
    for share in (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.85, 1.0):
        rng = np.random.default_rng(np.random.SeedSequence([run.SEED, 78]))
        got = [fitted_moran(d, simulate(d, "neighbours", SLOPES[1], rng, share)[0]) for _ in range(200)]
        print(share, round(np.mean(got), 3), "+/-", round(np.std(got) / np.sqrt(200), 3))


def chunk(job: tuple) -> None:
    """Simulate and fit one chunk of one arm unless it exists or the deadline has passed."""
    folder, arm, b, c, deadline = job
    code = list(ARMS).index(arm)
    path = Path(folder) / f"ext_{code}_{b}_{c:03d}.npy"
    if path.exists() or time.time() > deadline:
        return
    d = setup()
    rng = np.random.default_rng(np.random.SeedSequence([run.SEED, 77, code, b, c]))
    rows = []
    for _ in range(CHUNK):
        y, mean18 = simulate(d, arm, SLOPES[b], rng, SHARE)
        got = run.one(d, y, True)
        rows.append([*got[:-1], mean18, got[-1], fitted_moran(d, y)])
    tmp = path.with_suffix(".tmp.npy")
    np.save(tmp, np.array(rows))
    tmp.rename(path)


def sim(folder: Path) -> None:
    """Run the chunks, arms interleaved so that a stopped run is balanced."""
    until = time.mktime(time.strptime(time.strftime("%Y-%m-%d ") + sys.argv[3], "%Y-%m-%d %H:%M"))
    jobs = [(str(folder), a, b, c, until) for c in range(SIMS // CHUNK) for a in ARMS for b in range(2)]
    t0 = time.time()
    with ProcessPoolExecutor(PROCESSES) as pool:
        for i, _ in enumerate(pool.map(chunk, jobs), 1):
            if i % 10 == 0:
                print(f"{i}/{len(jobs)} chunks, {time.time() - t0:.0f} s", flush=True)


def table(folder: Path) -> None:
    """Write coverage_extended.csv: per arm and interval, coverage (both true slopes pooled), false positives, power."""
    names = ["model-based, z (published)", "jackknife, t17 (later check)", "random slope, t17", "CR2, Satterthwaite t"]
    rows = []
    for code, arm in enumerate(ARMS):
        parts = []
        for b in range(2):
            files = [f for f in plain_errors.files(folder, f"ext_{code}_{b}_*.npy") if ".tmp" not in f.name]
            parts.append(pd.DataFrame(np.vstack([np.load(f) for f in files]), columns=[*run.FIELDS, "moran"]))
        for name in names:
            cover, zero, bias, width = [], [], [], []
            for b, d in enumerate(parts):
                est, se, crit = run.intervals(d, "Urban")[name]
                cover.append((est - SLOPES[b]).abs() <= crit * se)
                zero.append(est.abs() > crit * se)
                bias.append(est - SLOPES[b])
                width.append(2 * crit * se)
            both = pd.concat(cover)
            row = {"arm": arm, "interval": name, "sims_per_slope": len(parts[0]), "coverage": 100 * both.mean(),
                   "cov_low": run.wilson(both.sum(), len(both))[0], "cov_high": run.wilson(both.sum(), len(both))[1],
                   "coverage_at_0": 100 * cover[0].mean(), "coverage_at_effect": 100 * cover[1].mean()}
            for label, hit in (("false_positives", zero[0]), ("power", zero[1])):
                low, high = run.wilson(hit.sum(), len(hit))
                row |= {label: 100 * hit.mean(), f"{label}_low": low, f"{label}_high": high}
            rows.append(row | {"bias": pd.concat(bias).mean(), "true_se": pd.concat(bias).std(),
                               "median_width": pd.concat(width).median(),
                               "mean_moran": pd.concat(parts)["moran"].mean(),
                               "sims_with_failed_fit": sum(int((p["failed"] > 0).sum()) for p in parts)})
    out = pd.DataFrame(rows)
    out.round(4).to_csv(run.HERE / "coverage_extended.csv", index=False)
    print(out.round(3).to_string())


def holm(_: Path) -> None:
    """Write recommended_intervals.csv: random slope with t17 for 11 conditions, jackknife for the 12th, with Holm."""
    d = pd.read_csv("docs/checks/cluster-intervals/part2_departments.csv")
    slope = d["ee_pa"].notna()
    out = d[["modelo", "termino"]].copy()
    out["vista"] = np.where(slope, "pendiente aleatoria, t17", "sin un departamento, t17")
    out["estimado"] = d["pendiente_aleatoria"].where(slope, d["estimado"])
    out["ee"] = d["ee_pa"].where(slope, d["ee_jack"])
    half = stats.t.ppf(0.975, 17) * out["ee"]
    out["ic_inf"], out["ic_sup"] = out["estimado"] - half, out["estimado"] + half
    out["p"] = 2 * stats.t.sf((out["estimado"] / out["ee"]).abs(), 17)
    out["holm"] = adjust(out["p"])
    out.round(6).to_csv(run.HERE / "recommended_intervals.csv", index=False)
    print(out.round(3).to_string())


if __name__ == "__main__":
    where = Path(sys.argv[2])
    where.mkdir(parents=True, exist_ok=True)
    {"calibrate": calibrate, "sim": sim, "table": table, "holm": holm}[sys.argv[1]](where)
