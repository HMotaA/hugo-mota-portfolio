"""Second extension: alike slopes, a missing condition, the wild bootstrap, other conditions, Holm over the 12.

Descriptive, computed after. Plan, rules and seeds: the second addendum in PLAN.md. From the project root:
  .venv/bin/python docs/checks/interval-coverage/stress.py calibrate <scratch>           strengths, before any coverage
  .venv/bin/python docs/checks/interval-coverage/stress.py sim       <scratch> 12:00 3   until that time, 3 processes
  .venv/bin/python docs/checks/interval-coverage/stress.py table     <scratch>           coverage_stress.csv, holm.csv
Simulated data are never written; <scratch> holds one row of estimates per simulated dataset.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json
import time
from concurrent.futures import ProcessPoolExecutor
from functools import cache

sys.path[:0] = [".", str(Path(__file__).parent), "docs/checks/urban-shape"]
import extend  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import run  # noqa: E402 - sets one thread per process before numpy loads
import shape_lib as sl  # noqa: E402
from fitter import fit  # noqa: E402
from scipy import stats  # noqa: E402

from src import part2  # noqa: E402
from src.spatial import moran  # noqa: E402

EDU, BORDER = "Education", "dist_frontera_mx_km"
run.MODELS |= {"Education": (EDU, (0.0, 0.226094)), "Geography": (BORDER, (0.0, -0.517306))}
SD = {"Urban": 0.24, "Education": 0.570514, "Geography": 0.264988}  # each condition's own random-slope estimate
ADJUST = {"Urban": extend.ADJUST, "Education": [run.EARLIER, "Identity__maya", "Identity__idioma_maya", run.URBAN],
          "Geography": ["dist_capital_km"]}
SD_OTHER = 0.24  # slopes of the adjusting variables, as in the first addendum
CHUNK, CHUNKS = 100, 50
# arm: (model, seed code, options, indexes of the true slopes). Codes 0 and 4 repeat the first addendum's datasets.
ALL3 = {"near": True, "heavy": True, "others": True}
ARMS = {
    "urban plain": ("Urban", 0, {}, (0, 1)),
    "urban all three": ("Urban", 4, ALL3, (0, 1)),
    "urban alike slopes 0.3": ("Urban", 10, {"alike": 0.3}, (0, 1)),
    "urban alike slopes 0.6": ("Urban", 11, {"alike": 0.6}, (0, 1)),
    "urban missing, r 0.3, a third": ("Urban", 12, {"missing": (0.3, 1 / 3)}, (0, 1)),
    "urban missing, r 0.3, all": ("Urban", 13, {"missing": (0.3, 1.0)}, (0,)),
    "urban missing, r 0.5, all": ("Urban", 14, {"missing": (0.5, 1.0)}, (0,)),
    "education plain": ("Education", 20, {}, (0, 1)),
    "education all three": ("Education", 21, ALL3, (0, 1)),
    "border plain": ("Geography", 22, {}, (0, 1)),
    "border all three": ("Geography", 23, ALL3, (0, 1)),
}
EXTRA = ["moran", "p_wild_0", "p_wild_true", "moran_slopes"]
# joint datasets for Holm: which of the 12 are real, and whether neighbours and heavy tails are added
FOUR = [run.URBAN, run.EARLIER, EDU, BORDER]
JOINT = {"none real": (0, False), "four real": (4, False), "all real": (12, False), "none real, hard": (0, True),
         "four real, hard": (4, True)}
JOINT_SD = {"slope": 0.17, "muni": 0.76, "dep": 0.55}  # from `calibrate`: the urban model then looks as on real data
VIEWS = ["recommended", "published"]


def centre(v: np.ndarray, start: np.ndarray) -> np.ndarray:
    """Subtract department means."""
    size = np.diff(start)
    return v - np.repeat(np.add.reduceat(v, start[:-1], axis=0) / size.reshape(-1, *[1] * (v.ndim - 1)), size, axis=0)


def gls_row(x: np.ndarray, start: np.ndarray, w: np.ndarray, sds: tuple, col: int = 0) -> np.ndarray:
    """Return the weights that the linearised model gives each municipality for one coefficient."""
    muni, dep, slope = sds
    z = x[:, col]
    vx = np.zeros_like(x)
    for a, b in zip(start[:-1], start[1:], strict=True):
        v = np.diag(1 / w[a:b] + muni**2) + dep**2 + slope**2 * np.outer(z[a:b], z[a:b])
        vx[a:b] = np.linalg.solve(v, x[a:b])
    return np.linalg.solve(x.T @ vx, vx.T)[col]


@cache
def setup(model: str) -> dict:
    """Return one model's design, the municipal and department neighbour structure and the missing condition's parts."""
    base = extend.setup()
    d = base | run.design(model)
    start, n = d["start"], d["n"]
    d["adjust"] = [d["terms"].index(t) for t in ADJUST[model]]
    p = d["frame"]["y"].sum() / n.sum()
    d["work"] = n * p * (1 - p)
    geo = pd.read_csv("data/derived/geo_2002.csv").set_index("muni_2002").loc[d["frame"]["muni_2002"]]
    size = np.diff(start)
    lat, lon = (np.add.reduceat(geo[c].to_numpy(), start[:-1]) / size for c in ("lat", "lon"))
    km = sl.km_between(lat, lon, lat, lon)
    code = np.repeat(np.arange(len(size)), size)
    i, j = np.nonzero(d["w"])
    link = np.zeros_like(km)
    link[code[i], code[j]] = 1
    np.fill_diagonal(link, 0)
    d["dep_link"], d["dep_roots"] = link, {}
    for r in (0.3, 0.6):  # exponential decay whose average correlation between adjoining departments is r
        low, high = 1.0, 5000.0
        for _ in range(60):
            mid = (low + high) / 2
            low, high = (mid, high) if np.exp(-km / mid)[link > 0].mean() < r else (low, mid)
        d["dep_roots"][r] = np.linalg.cholesky(np.exp(-km / mid))
    own = centre(d["x"][:, 0], start)
    step = np.eye(len(n)) + d["w"]
    smooth = centre(step @ (step @ own), start)
    d["smooth"] = smooth / np.sqrt((smooth**2).sum() / (size - 1).sum())
    d["r_smooth"] = float(np.corrcoef(d["smooth"], own)[0, 1])
    d["row"] = gls_row(d["x"], start, d["work"], (d["sd_muni"], d["sd_dep"], 0))
    return d


def missing_parts(d: dict, r: float, part: float) -> tuple[float, float]:
    """Return the smooth share c and the effect per SD of a missing condition with correlation r.

    The effect is set so that the published model's estimate moves by `part` of the published one.
    """
    c = r / d["r_smooth"]
    if c > 1:
        raise ValueError("no smooth condition can be that close to the urban share")
    return c, part * extend.SLOPES[1] / (c * float(d["row"] @ d["smooth"]))


def simulate(d: dict, model: str, options: dict, slope: float, rng: np.random.Generator) -> tuple[np.ndarray, float]:
    """Draw counts; with no option or the three of the first addendum, the draws are those of extend.simulate."""
    size = np.diff(d["start"])
    g = len(size)
    heavy = options.get("heavy", False)

    def draw() -> np.ndarray:
        return rng.standard_t(3, g) / np.sqrt(3) if heavy else rng.normal(0, 1, g)

    own = draw()
    if "alike" in options:
        own = d["dep_roots"][options["alike"]] @ own
    own = own * SD[model]
    eta = d["x"] @ np.r_[slope, d["beta"][1:]] + np.repeat(own, size) * d["x"][:, 0]
    if options.get("others"):
        for j in d["adjust"]:
            eta += np.repeat(draw() * SD_OTHER, size) * d["x"][:, j]
    eta += np.repeat(rng.normal(0, d["sd_dep"], g), size)
    muni = rng.normal(0, 1, len(eta)) * d["sd_muni"]
    if options.get("near"):
        muni = d["sd_muni"] * (d["root"] @ rng.normal(0, 1, d["root"].shape[1]))
    if "missing" in options:
        c, effect = missing_parts(d, *options["missing"])
        field = centre(d["root"] @ rng.normal(0, 1, d["root"].shape[1]), d["start"])
        left = d["sd_muni"] ** 2 - effect**2 * (1 - options["missing"][0] ** 2)
        if left <= 0:
            raise ValueError("the missing condition would explain more than all the municipality variance")
        muni = muni * np.sqrt(left) / d["sd_muni"] + effect * (c * d["smooth"] + np.sqrt(1 - c**2) * field)
    eta += muni
    return rng.binomial(d["n"].astype(np.int64), 1 / (1 + np.exp(-eta))).astype(float), slope + own.mean()


def extras(d: dict, y: np.ndarray, slope: float, flips: np.ndarray) -> list[float]:
    """Return EXTRA: map clustering, the study's wild cluster bootstrap at 0 and at the truth, clustering of slopes."""
    x, start, n = d["x"], d["start"], d["n"]
    _, _, theta, eta, _ = fit(x, x[:, 0].copy(), start, y, n, run.BEGIN)
    mu = 1 / (1 + np.exp(-eta))
    w = n * mu * (1 - mu)
    order = np.r_[x.shape[1] - 1, np.arange(x.shape[1] - 1)]  # shape_lib puts the intercept first
    codes = d["frame"]["departamento"].to_numpy()
    a, b = sl.products(eta + (y - n * mu) / w, w, x[:, order], codes, np.exp(theta[1]), np.exp(theta[0]))
    est, se = sl.cv1(a, b, 1, len(y))
    wild = [sl.bootstrap_p(a, b, 1, null, (est - null) / se, flips, len(y), "S") for null in (0.0, slope)]
    _, _, t2, eta2, _ = fit(x, x[:, 0].copy(), start, y, n, np.r_[theta, np.log(0.2)])
    slopes = np.exp(2 * t2[2]) * np.add.reduceat(x[:, 0] * (y - n / (1 + np.exp(-eta2))), start[:-1])
    alike = moran(slopes, d["dep_link"]) if t2[2] > np.log(0.01) else np.nan
    return [moran(np.exp(2 * theta[0]) * (y - n * mu), d["w"]), *wild, alike]


def flips(draws: int = 1999) -> np.ndarray:
    """Return a fixed random set of department sign patterns."""
    return sl.signs(18, draws, np.random.default_rng(np.random.SeedSequence([run.SEED, 80])))


# --- the 12 conditions together ---


def theme_designs(frame: pd.DataFrame, start: np.ndarray, w: np.ndarray) -> tuple[list, list, list]:
    """Return each theme model's design, and one GLS row and (condition, published estimate) per condition and slope."""
    pub = pd.read_csv("reports/part2_models.csv").set_index(["modelo", "termino"])
    models, rows, keys = [], [], []
    for name, terms in part2.model_specs():
        if name.endswith("_directo"):
            continue
        x = np.column_stack([frame[terms].to_numpy(float), np.ones(len(frame))])
        own = part2.NODES[name]
        models.append((name, x, own))
        for col, term in enumerate(own):
            r = pub.loc[(name, term)]
            for slope in (0.0, 0.0 if term == run.EARLIER else SD_OTHER):
                rows.append(gls_row(x, start, w, (r["sd_muni"], r["sd_dep"], slope), col))
                keys.append((term, float(r["estimado"])))
    return models, rows, keys


def mean_surface(rows: np.ndarray, keys: list[tuple[str, float]], real: list[str]) -> np.ndarray:
    """Return the smallest surface that gives each row's condition its estimate if real, else 0."""
    want = np.array([v if k in real else 0.0 for k, v in keys])
    return rows.T @ np.linalg.solve(rows @ rows.T, want)


@cache
def joint() -> dict:
    """Return the 10 theme designs on one frame and, for each set of real conditions, the matching mean surface."""
    d = setup("Urban")
    frame = d["frame"]
    models, rows, keys = theme_designs(frame, d["start"], d["work"])
    terms = list(dict.fromkeys(k for k, _ in keys))
    use = [i for i, (k, _) in enumerate(keys) if k != run.EARLIER or keys.index(keys[i]) == i]
    rows, keys = np.array(rows)[use], [keys[i] for i in use]
    surface = {count: mean_surface(rows, keys, real) for count, real in ((0, []), (4, FOUR), (12, terms))}
    slopes = frame[[t for t in terms if t != run.EARLIER]].to_numpy(float)
    return d | {"models": models, "terms": terms, "surface": surface, "slopes": slopes}


def simulate_joint(d: dict, arm: str, rng: np.random.Generator, sds: dict) -> np.ndarray:
    """Draw counts whose 12 model coefficients are the published ones for the real conditions and 0 for the others."""
    count, hard = JOINT[arm]
    size = np.diff(d["start"])
    shape = (len(size), d["slopes"].shape[1])
    own = (rng.standard_t(3, shape) / np.sqrt(3) if hard else rng.normal(0, 1, shape)) * sds["slope"]
    eta = d["beta"][-1] + d["surface"][count] + (np.repeat(own, size, axis=0) * d["slopes"]).sum(axis=1)
    eta += np.repeat(rng.normal(0, sds["dep"], len(size)), size)
    noise = d["root"] @ rng.normal(0, 1, d["root"].shape[1]) if hard else rng.normal(0, 1, len(eta))
    eta += sds["muni"] * noise
    return rng.binomial(d["n"].astype(np.int64), 1 / (1 + np.exp(-eta))).astype(float)


def test_twelve(d: dict, y: np.ndarray) -> list[float]:
    """Return the 12 recommended p-values, the 12 published ones, the 12 recommended estimates, and failed fits."""
    start, n, found, failed = d["start"], d["n"], {}, 0
    for _, x, own in d["models"]:
        beta, cov, theta, _, ok = fit(x, x[:, 0].copy(), start, y, n, run.BEGIN)
        failed += not ok
        for col, term in enumerate(own):
            plain = 2 * stats.norm.sf(abs(beta[col]) / np.sqrt(cov[col, col]))
            if term == run.EARLIER:
                left = []
                for g in range(len(start) - 1):
                    keep, begin = run.without(d, g)
                    b, _, _, _, ok = fit(x[keep], x[keep, col].copy(), begin, y[keep], n[keep], theta)
                    failed += not ok
                    left.append(b[col])
                k = len(left)
                est, se = beta[col], np.sqrt((k - 1) / k * np.sum((np.array(left) - beta[col]) ** 2))
            else:
                b, c, _, _, ok = fit(x, x[:, col].copy(), start, y, n, np.r_[theta, np.log(0.2)])
                failed += not ok
                est, se = b[col], np.sqrt(c[col, col])
            found[term] = (2 * stats.t.sf(abs(est / se), 17), plain, est)
    out = np.array([found[t] for t in d["terms"]])
    return [*out[:, 0], *out[:, 1], *out[:, 2], failed]


# --- commands ---


def calibrate(_: Path) -> None:
    """Print the strengths that the plan needs; no interval is looked at."""
    d = setup("Urban")
    x, start, y = d["x"], d["start"], d["frame"]["y"].to_numpy(float)
    got = extras(d, y, extend.SLOPES[1], sl.signs(18, None))
    print("real urban data: Moran's I of effects, wild p at 0, (skip), Moran's I of slopes", np.round(got, 4))
    print("closest a smooth condition gets to the urban share within departments:", round(d["r_smooth"], 3))
    for r in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6):
        if r <= d["r_smooth"]:
            _, e = missing_parts(d, r, 1.0)
            print(f"r {r}: effect per SD needed {e:.3f}, odds ratio {np.exp(-abs(e)):.2f}, "
                  f"share of municipality variance {e**2 * (1 - r**2) / d['sd_muni'] ** 2:.2f}")
    size = np.diff(start)
    spread = lambda v: np.sqrt((centre(v, start) ** 2).sum() / (size - 1).sum())  # noqa: E731
    pub = pd.read_csv("reports/part2_models.csv").drop_duplicates("termino").set_index("termino")["estimado"]
    own = centre(x[:, 0], start)
    for t in joint()["terms"]:
        if t != run.EARLIER:
            v = d["frame"][t].to_numpy(float)
            print(f"  {t}: published effect per SD within departments {pub[t] * spread(v):+.3f}, "
                  f"r with the urban share {np.corrcoef(centre(v, start), own)[0, 1]:+.2f}")
    for r in (0.3, 0.6):
        rng = np.random.default_rng(np.random.SeedSequence([run.SEED, 81]))
        near = [extras(d, simulate(d, "Urban", {"alike": r}, 0.0, rng)[0], 0.0, flips(9))[3] for _ in range(100)]
        print("alike slopes", r, "average Moran's I of fitted slopes", np.round(np.nanmean(near), 3))
    j = joint()
    print("spread within departments of the mean surface:", {k: round(spread(v), 3) for k, v in j["surface"].items()})
    print("real urban fit: SD of slopes 0.238, municipalities 0.817, departments 0.670")
    for slope, muni, dep in ((0.05, 0.8, 0.8), (0.1, 0.8, 0.7), (0.15, 0.8, 0.6), (0.2, 0.75, 0.5), (0.24, 0.7, 0.4)):
        rng = np.random.default_rng(np.random.SeedSequence([run.SEED, 82]))
        seen = []
        for _ in range(100):
            y = simulate_joint(j, "none real", rng, {"slope": slope, "muni": muni, "dep": dep})
            _, _, t, _, _ = fit(x, x[:, 0].copy(), start, y, d["n"], run.BEGIN)
            t3 = fit(x, x[:, 0].copy(), start, y, d["n"], np.r_[t, np.log(0.2)])[2]
            seen.append([np.exp(t3[2]), np.exp(t[0]), np.exp(t[1])])
        print("joint", slope, muni, dep, "-> fitted slope, municipality, department SD", np.round(np.mean(seen, 0), 3))


def chunk(job: tuple) -> None:
    """Simulate and fit one chunk unless it exists or the deadline has passed."""
    folder, kind, arm, b, c, deadline = job
    name = f"{'iv' if kind == 'interval' else 'hm'}_{arm.replace(' ', '_').replace(',', '')}_{b}_{c:03d}.npy"
    path = Path(folder) / name
    if path.exists() or time.time() > deadline:
        return
    rows = []
    if kind == "interval":
        model, code, options, _ = ARMS[arm]
        d, slope, signs = setup(model), run.MODELS[model][1][b], flips()
        rng = np.random.default_rng(np.random.SeedSequence([run.SEED, 77, code, b, c]))
        for _ in range(CHUNK):
            y, mean18 = simulate(d, model, options, slope, rng)
            got = run.one(d, y, True)
            rows.append([*got[:-1], mean18, got[-1], *extras(d, y, slope, signs)])
    else:
        d = joint()
        rng = np.random.default_rng(np.random.SeedSequence([run.SEED, 79, list(JOINT).index(arm), c]))
        rows = [test_twelve(d, simulate_joint(d, arm, rng, JOINT_SD)) for _ in range(CHUNK)]
    tmp = path.with_suffix(".tmp.npy")
    np.save(tmp, np.array(rows))
    tmp.rename(path)


def sim(folder: Path) -> None:
    """Run the chunks, arms interleaved so that a stopped run is balanced."""
    until = time.mktime(time.strptime(time.strftime("%Y-%m-%d ") + sys.argv[3], "%Y-%m-%d %H:%M"))
    each = [("interval", a, b) for a, v in ARMS.items() for b in v[3]] + [("joint", a, 0) for a in JOINT]
    jobs = [(str(folder), *e, c, until) for c in range(CHUNKS) for e in each]
    t0 = time.time()
    with ProcessPoolExecutor(int(sys.argv[4])) as pool:
        for i, _ in enumerate(pool.map(chunk, jobs), 1):
            if i % len(each) == 0:
                print(f"{i // len(each)}/{CHUNKS} rounds of {CHUNK} per arm, {time.time() - t0:.0f} s", flush=True)


def load(folder: Path, prefix: str) -> np.ndarray:
    """Return the rows of every finished chunk of one arm."""
    files = [f for f in sorted(folder.glob(f"{prefix}_[0-9][0-9][0-9].npy"))]
    return np.vstack([np.load(f) for f in files]) if files else np.empty((0, 0))


def share(hit: np.ndarray, label: str) -> dict:
    """Return a percentage with its 95% Wilson interval."""
    low, high = run.wilson(int(hit.sum()), len(hit))
    return {label: 100 * hit.mean(), f"{label}_low": low, f"{label}_high": high}


def interval_rows(d: pd.DataFrame, arm: str, truth: float) -> list[dict]:
    """Return one arm and true slope's row for each interval."""
    names = ["model-based, z (published)", "jackknife, t17 (later check)", "random slope, t17", "CR2, Satterthwaite t"]
    made, rows = run.intervals(d, "Urban"), []
    for name in [*names, "wild cluster bootstrap"]:
        if name in made:
            est, se, crit = made[name]
            cover, hit = (est - truth).abs() <= crit * se, est.abs() > crit * se
            c18 = 100 * ((est - d["mean18"]).abs() <= crit * se).mean()
            width = (2 * crit * se).median()
        else:
            est, cover, hit = d["b"], d["p_wild_true"] >= 0.05, d["p_wild_0"] < 0.05
            c18 = width = np.nan
        rows.append({"arm": arm, "true_slope": truth, "interval": name, "sims": len(d)}
                    | share(cover, "coverage") | share(hit, "excludes_0")
                    | {"cover_mean_of_18": c18, "mean_estimate": est.mean(), "true_se": est.std(),
                       "median_width": width, "mean_moran": d["moran"].mean(),
                       "mean_moran_slopes": d["moran_slopes"].mean(),
                       "sims_with_failed_fit": int((d["failed"] > 0).sum())})
    return rows


def holm_row(hit: np.ndarray, real: np.ndarray) -> dict:
    """Return how often a test finds a false condition and a true one, where the arm has any."""
    row = {}
    if not real.all():
        row |= share(hit[:, ~real].any(axis=1), "any_false")
    if real.any():
        row |= share(hit[:, real].any(axis=1), "any_true") | {"mean_true_found": hit[:, real].sum(1).mean()}
    return row


def joint_tables(got: np.ndarray, arm: str, real: np.ndarray, terms: list[str]) -> tuple[list[dict], list[dict]]:
    """Return one joint arm's rows by test and rule, and the same by condition."""
    rows, each = [], []
    for v, view in enumerate(VIEWS):
        p = got[:, 12 * v : 12 * (v + 1)]
        adjusted = np.apply_along_axis(sl.holm, 1, p)
        for rule, q in (("Holm", adjusted), ("no adjustment", p)):
            hit = q < 0.05
            row = {"arm": arm, "test": view, "rule": rule, "sims": len(p)} | holm_row(hit, real)
            rows.append(row | {"sims_with_failed_fit": int((got[:, -1] > 0).sum())})
            each += [{"arm": arm, "test": view, "rule": rule, "condition": t, "real": bool(r),
                      "rejected": 100 * h, "mean_estimate": m}
                     for t, r, h, m in zip(terms, real, hit.mean(0), got[:, 24:36].mean(0), strict=True)]
    return rows, each


def table(folder: Path) -> None:
    """Write coverage_stress.csv (six intervals per arm and true slope) and holm.csv (the 12 together)."""
    plain_errors.files(folder, "*_[0-9][0-9][0-9].npy")  # stop before the tables are written
    rows = []
    for arm, (model, _, _, which) in ARMS.items():
        for b in which:
            got = load(folder, f"iv_{arm.replace(' ', '_').replace(',', '')}_{b}")
            if len(got):
                rows += interval_rows(pd.DataFrame(got, columns=[*run.FIELDS, *EXTRA]), arm, run.MODELS[model][1][b])
    out = pd.DataFrame(rows)
    out.round(4).to_csv(run.HERE / "coverage_stress.csv", index=False)
    terms, joint_rows, each = joint()["terms"], [], []
    for arm, (count, _) in JOINT.items():
        got = load(folder, f"hm_{arm.replace(' ', '_').replace(',', '')}_0")
        if not len(got):
            continue
        real = np.array([count == 12 or (count == 4 and t in FOUR) for t in terms])
        by_test, by_condition = joint_tables(got, arm, real, terms)
        joint_rows += by_test
        each += by_condition
    pd.DataFrame(joint_rows).round(4).to_csv(run.HERE / "holm.csv", index=False)
    pd.DataFrame(each).round(4).to_csv(run.HERE / "holm_by_condition.csv", index=False)
    print(json.dumps({"interval_rows": len(out), "holm_rows": len(joint_rows)}))


if __name__ == "__main__":
    where = Path(sys.argv[2])
    where.mkdir(parents=True, exist_ok=True)
    {"calibrate": calibrate, "sim": sim, "table": table}[sys.argv[1]](where)
