"""Quantitative bias analysis: tipping points, probabilistic draws and a planted check. Method and rules: plan.md.

Run from the project root: .venv/bin/python docs/checks/bias-analysis/bias.py STAGE.
STAGE: tipping, draws, plant, check, refits or further.
Municipal counts, corrected or simulated, live in memory and in temporary files that src/part2.py deletes; none is
printed or saved.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import os
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np
import pandas as pd
from scipy import optimize, special, stats

sys.path.insert(0, ".")
sys.path.insert(0, "docs/checks/bias-analysis")
import fitter

from src.part2 import EARLIER, fit, model_frame, model_specs
from src.themes import load_config

HERE = Path("docs/checks/bias-analysis")
R_FILE = Path("src/glmm.R")
SEED, WORKERS, DRAWS, CHECKS, REPS = 20261226, int(os.environ.get("BIAS_WORKERS", "2")), 5000, 40, 30
R_MID, W_MID, TOP = 0.51, 0.29, 0.95
Z, T17 = stats.norm.ppf(0.975), stats.t.ppf(0.975, 17)
OWN = {"Urban": "Urban__urbana", "Earlier": EARLIER, "Education": "Education", "Geography": "dist_frontera_mx_km"}
SPECS = {n: v for n, v in model_specs() if n in OWN}
PUB = pd.read_csv("reports/part2_models.csv").set_index(["modelo", "termino"])
JACK = pd.read_csv("docs/checks/cluster-intervals/part2_departments.csv").set_index(["modelo", "termino"])
SD_SEX = 0.142779  # leave-one-department-out error of the published log odds ratio, part4_departments.csv
B_SEX = -1.474088
YEARS = 5.0  # person-years lost with each missing emigrant

FRAME = model_frame(
    pd.read_csv("data/derived/dataset_dev.csv"),
    pd.read_csv("data/derived/geo_2002.csv"),
    load_config(Path("config/themes.json")),
)
X = FRAME[list(OWN.values())].to_numpy()
Y, N = FRAME["y"].to_numpy(float), FRAME["n"].to_numpy(float)
DEP = FRAME["departamento"].to_numpy()


def recording(score: np.ndarray, y: np.ndarray, avg: float, shape: str = "log") -> np.ndarray:
    """Return each municipality's recording rate, with total recorded over total true equal to avg."""

    def rate(c: float) -> np.ndarray:
        return special.expit(c + score) if shape == "logit" else np.exp(np.minimum(0, c + score))

    c = optimize.brentq(lambda c: y.sum() / (y / rate(c)).sum() - avg, -40, 40)
    return np.asarray(rate(c))


def correct(y: np.ndarray, n: np.ndarray, r: np.ndarray, w: float) -> tuple[np.ndarray, np.ndarray, int]:
    """Return corrected emigrant households, corrected base and how many municipalities reached the top share."""
    true = y / r
    base = n + w * (true - y)
    over = true > TOP * base
    # at the limit: true = TOP * (n + w (true - y))
    true = np.where(over, TOP * (n - w * y) / (1 - TOP * w), true)
    return true, n + w * (true - y), int(over.sum())


ORDER = np.argsort(DEP, kind="stable")
AGREE = 0.002  # largest difference from mgcv allowed, in log odds, for coefficients and errors


def quick(theme: str, y: np.ndarray, n: np.ndarray, out: int | None = None) -> tuple[float, float]:
    """Fit the study's model with fitter.py (same criterion as mgcv), leaving one department out if asked."""
    rows = ORDER if out is None else ORDER[DEP[ORDER] != out]
    x = np.column_stack([np.ones(len(rows)), FRAME[SPECS[theme]].to_numpy()[rows]])
    start = np.append(np.unique(DEP[rows], return_index=True)[1], len(rows))
    b, cov, _, _, ok = fitter.fit(
        x, np.zeros(len(rows)), start, np.rint(y[rows]), np.rint(n[rows]), np.log(np.array([0.8, 0.7]))
    )
    if not ok:
        raise RuntimeError(f"{theme}: no convergence")
    j = 1 + SPECS[theme].index(OWN[theme])
    return float(b[j]), float(np.sqrt(cov[j, j]))


def refit(theme: str, y: np.ndarray, n: np.ndarray, engine: str, keep: np.ndarray | None = None) -> tuple[float, float]:
    """Fit the study's own model for the theme on these counts; return its own coefficient and standard error."""
    f = FRAME.assign(y=np.rint(y), n=np.rint(n))
    t = fit(f if keep is None else f[keep], [(theme, SPECS[theme])], R_FILE, engine).set_index("termino")
    return float(t.loc[OWN[theme], "estimado"]), float(t.loc[OWN[theme], "ee"])


def run(jobs: list[tuple]) -> list[tuple[float, float]]:
    """Run refits, at most WORKERS at once."""
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        return list(pool.map(lambda j: refit(*j), jobs))


def near(b: float, half: float) -> float:
    """Return the interval end nearer zero, or 0 if the interval already includes zero."""
    return float(np.sign(b) * max(0.0, abs(b) - half))


def corrected(g: np.ndarray, avg: float, w: float, shape: str = "log") -> tuple[np.ndarray, np.ndarray, int, int]:
    """Return corrected counts and how many municipalities reached a recording rate of 1 and the top share."""
    r = recording(X @ g, Y, avg, shape)
    y, n, over = correct(Y, N, r, w)
    return y, n, int((r >= 1).sum()), over


RULES = {"estimate": 0.0, "published": Z, "leave-one-out": T17}  # half-widths of each rule's interval, in errors
LAST = "leave-one-out"


def rule_gradients(theme: str, term: str) -> list[tuple[str, float]]:
    """Return, for each rule, the gradient that by algebra takes the finding to zero."""
    pub = PUB.loc[(theme, term)]
    b, se, sj = pub["estimado"], pub["ee"], JACK.loc[(theme, term), "ee_jack"]
    return [("estimate", b), ("published", near(b, Z * se)), (LAST, near(b, T17 * sj))]


def tilt(theme: str, g: float, shape: str) -> np.ndarray:
    """Return the gradient vector with one condition's slope; logistic: same relative change at the average."""
    v = np.zeros(len(OWN))
    v[list(OWN).index(theme)] = g / (1 - R_MID) if shape == "logit" else g
    return v


def tipping_cases() -> list[tuple]:
    """Return every (finding, rule, gradient, shape, w) of the tipping table."""
    shapes = (("log", 0.0), ("log", W_MID), ("log", 1.0), ("logit", W_MID))
    return [(t, *r, *s) for t, term in OWN.items() for r in rule_gradients(t, term) for s in shapes]


def tipping_jobs() -> tuple[list[dict], list[tuple]]:
    """Return the table's rows, each with the place of its refits, and the refits."""
    rows, jobs = [], []
    for theme, rule, g, shape, w in tipping_cases():
        row = {"finding": theme, "rule": rule, "shape": shape, "w": w, "algebra": g}
        middle = shape == "log" and w == W_MID
        if rule == LAST and not (middle and g != 0):
            if middle:
                rows.append(row | {"note": "already includes zero"})
            continue
        y, n, ones, over = corrected(tilt(theme, g, shape), R_MID, w, shape)
        keeps = [None] if rule != LAST else [None, *(d != DEP for d in np.unique(DEP))]
        rows.append(row | {"at_rate_1": ones, "at_top_share": over, "first": len(jobs), "fits": len(keeps)})
        jobs += [(theme, y, n, "gam", q) for q in keeps]
    return rows, jobs


def read_refit(row: dict, got: list[tuple[float, float]]) -> None:
    """Add to a row its refitted coefficient, what is left of the criterion and the secant's next gradient."""
    row["b_refit"], row["se_refit"] = got[0]
    if row["rule"] == LAST:
        rest = np.array([x[0] for x in got[1:]])
        row["se_refit"] = float(np.sqrt(17 / 18 * ((rest - got[0][0]) ** 2).sum()))
    sign = np.sign(row["algebra"])
    # the criterion after correction: 0 at the tipping point
    row["left"] = row["b_refit"] - sign * (RULES[row["rule"]] * row["se_refit"])
    row["agrees"] = abs(row["left"]) <= 0.05
    row["secant"] = row["algebra"] + row["left"]


def tipping() -> None:
    """Tipping gradients by algebra and by refitting, with the logistic shape and the leave-one-out interval."""
    rows, jobs = tipping_jobs()
    done, second = run(jobs), []
    for row in rows:
        if "first" not in row:
            continue
        read_refit(row, done[row["first"] : row["first"] + row["fits"]])
        if row["rule"] != LAST:
            second.append(row)
    jobs = []
    for row in second:
        y, n, _, _ = corrected(tilt(row["finding"], row["secant"], row["shape"]), R_MID, row["w"], row["shape"])
        jobs.append((row["finding"], y, n, "gam"))
    for row, (b, se) in zip(second, run(jobs), strict=True):
        row["left_after_secant"] = b - np.sign(row["algebra"]) * (RULES[row["rule"]] * se)
    out = pd.DataFrame(rows).drop(columns=["first", "fits"])
    out.round(4).to_csv(HERE / "tipping.csv", index=False)
    print(out.round(3).to_string())
    units().round(4).to_csv(HERE / "units.csv", index=False)
    print(units().round(3).to_string())
    sex_tipping()


def units() -> pd.DataFrame:
    """Turn a tipping gradient per SD into a recording ratio per plain unit and over the middle 90% of places."""
    data = pd.read_csv("data/derived/dataset_dev.csv")
    geo = FRAME[["muni_2002"]].merge(pd.read_csv("data/derived/geo_2002.csv"), on="muni_2002", how="left")
    cfg = load_config(Path("config/themes.json"))["Urban"]["shares"]["urbana"]
    urban = 100 * data[cfg["num"]].sum(axis=1) / data[cfg["den"]]
    sd = {
        "Urban": urban.std(ddof=0),
        "Earlier": data[EARLIER].std(ddof=0),
        "Education": 1.0,
        "Geography": geo["dist_frontera_mx_km"].std(ddof=0),
    }
    step = {"Urban": 20.0, "Earlier": 1.0, "Education": 1.0, "Geography": 16.0}
    rows = []
    for k, (theme, term) in enumerate(OWN.items()):
        b, se, sj = PUB.loc[(theme, term), "estimado"], PUB.loc[(theme, term), "ee"], JACK.loc[(theme, term), "ee_jack"]
        spread = float(np.subtract(*np.percentile(X[:, k], [95, 5])))
        for rule, g in (("estimate", b), ("published", near(b, Z * se)), ("leave-one-out", near(b, T17 * sj))):
            rows.append(
                {
                    "finding": theme,
                    "rule": rule,
                    "sd_in_units": sd[theme],
                    "step": step[theme],
                    "per_sd": g,
                    "ratio_per_step": np.exp(g * step[theme] / sd[theme]),
                    "ratio_per_sd": np.exp(g),
                    "ratio_middle_90pct": np.exp(g * spread),
                }
            )
    return pd.DataFrame(rows)


def logistic(y: np.ndarray, n: np.ndarray, x: np.ndarray) -> np.ndarray:
    """Return the coefficients of a binomial logistic model, by Newton's method."""
    b = np.zeros(x.shape[1])
    b[0] = special.logit(y.sum() / n.sum())
    for _ in range(50):
        p = special.expit(x @ b)
        step = np.linalg.solve(x.T @ (x * (n * p * (1 - p))[:, None]), x.T @ (y - n * p))
        b += step
        if np.abs(step).max() < 1e-10:
            return b
    raise RuntimeError("no convergence")


def sex_table(which: int) -> tuple[pd.DataFrame, np.ndarray, str]:
    """Return a published sex table (8 by department, 1 by age), its design matrix and its second key."""
    key = {8: "dep", 1: "age_b"}[which]
    t = pd.read_csv(f"reports/probabilidades/cruce_{which}.csv")
    t = t[t["mostrado"].astype(str) == "True"].reset_index(drop=True)
    x = np.column_stack([np.ones(len(t)), t["sex"] == 2, pd.get_dummies(t[key], drop_first=True)]).astype(float)
    return t, x, key


def sex_correct(t: pd.DataFrame, ratio: float, avg: float = R_MID) -> tuple[np.ndarray, np.ndarray]:
    """Correct departures and person-years when women are recorded ratio times as often as men."""
    ev, woman = t["eventos"].to_numpy(float), t["sex"].to_numpy() == 2
    men = avg * (ev[~woman].sum() + ev[woman].sum() / ratio) / ev.sum()
    true = ev / np.where(woman, men * ratio, men)
    return true, t["persona_anios"].to_numpy(float) + YEARS * (true - ev)


def sex_tipping() -> None:
    """Check the sex tipping points on published tables; the leave-one-out line uses the table by department."""
    rows = []
    for which in (8, 1):
        t, x, key = sex_table(which)
        for label, ratio in (("none", 1.0), ("estimate", np.exp(B_SEX)), ("interval", np.exp(B_SEX + T17 * SD_SEX))):
            y, n = (
                (t["eventos"].to_numpy(float), t["persona_anios"].to_numpy(float))
                if label == "none"
                else sex_correct(t, ratio)
            )
            b = logistic(y, n, x)[1]
            row = {"table": key, "correction": label, "ratio": ratio, "or": np.exp(b)}
            if which == 8:
                rest = []
                for d in t["dep"].unique():
                    keep = (t["dep"] != d).to_numpy()
                    x2 = x[keep]
                    x2 = x2[:, [0, 1, *(j for j in range(2, x2.shape[1]) if 0 < x2[:, j].sum())]]
                    if d == t["dep"].min():  # its row was the reference: another department takes its place
                        x2 = np.delete(x2, 2, axis=1)
                    rest.append(logistic(y[keep], n[keep], x2)[1])
                k = len(rest)
                half = T17 * np.sqrt((k - 1) / k * ((np.array(rest) - b) ** 2).sum())
                row |= {"or_inf": np.exp(b - half), "or_sup": np.exp(b + half), "departments": k}
            rows.append(row)
    t, _, _ = sex_table(8)
    ev = t.groupby("sex")["eventos"].sum()
    share = ev[2] / ev.sum()
    for label, ratio in (("estimate", np.exp(B_SEX)), ("interval", np.exp(B_SEX + T17 * SD_SEX))):
        rows.append(
            {
                "table": "women among all who left",
                "correction": label,
                "ratio": ratio,
                "recorded_share": share,
                "true_share_needed": share / ratio / (share / ratio + 1 - share),
            }
        )
    out = pd.DataFrame(rows)
    out.round(4).to_csv(HERE / "sex_tipping.csv", index=False)
    print(out.round(3).to_string())


def projector(theme: str, keep: np.ndarray) -> np.ndarray:
    """Return the weights that turn a change in municipal log-odds into a change in the theme's coefficient (GLS)."""
    f = FRAME[keep]
    x = np.column_stack([np.ones(len(f)), f[SPECS[theme]].to_numpy()])
    p = (Y[keep] + 0.5) / (N[keep] + 1)
    pub = PUB.loc[(theme, OWN[theme])]
    same = DEP[keep][:, None] == DEP[keep][None, :]
    v = pub["sd_dep"] ** 2 * same + np.diag(pub["sd_muni"] ** 2 + 1 / (N[keep] * p * (1 - p)))
    vx = np.linalg.solve(v, x)
    out = np.zeros(len(FRAME))
    j = 1 + SPECS[theme].index(OWN[theme])
    out[keep] = np.linalg.solve(x.T @ vx, vx.T)[j]
    return out


def gradients(rng: np.random.Generator, name: str, size: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Draw recording gradients per SD, average recording rates and shares that left whole for a prior set."""
    centre, spread = (0.0 if name == "neutral" else 1.0), (2.0 if name == "wide" else 1.0)
    per20 = units().set_index("finding")["sd_in_units"]["Urban"].iloc[0] / 20
    ub = pd.read_csv("reports/sensibilidad/modelos_tema.csv").query("corrida == 'cota_superior'")
    ub = ub.set_index(["modelo", "termino"])["estimado"]
    g = np.empty((size, len(OWN)))
    for k, (theme, term) in enumerate(OWN.items()):
        if theme == "Urban":
            g[:, k] = per20 * (centre * np.log(0.95) + spread * 0.04 * rng.standard_normal(size))
        else:
            seen = PUB.loc[(theme, term), "estimado"] - ub[theme, term]
            g[:, k] = centre * rng.uniform(0.5, 1, size) * seen + spread * 0.10 * rng.standard_normal(size)
    avg = rng.uniform(0.56, 0.83, size) if name == "declared" else rng.triangular(0.43, R_MID, 0.63, size)
    return g, avg, rng.uniform(0.10, 0.60, size)


def summary(b: np.ndarray, noise: np.ndarray, se: float, sj: np.ndarray, sign: float) -> dict[str, float]:
    """Summarise corrected coefficients: ranges from bias alone and with random error, and shares changed."""
    out = {}
    for label, v in (("bias", b), ("published", b + se * noise[0]), ("leave_one_out", b + sj * noise[1])):
        out |= dict(
            zip([f"{label}_inf", f"{label}_med", f"{label}_sup"], np.percentile(v, [2.5, 50, 97.5]), strict=True)
        )
    s = sign * b
    return out | {
        "flips": np.mean(s <= 0),
        "published_includes": np.mean(s - Z * se <= 0),
        "leave_one_out_includes": np.mean(s - T17 * sj <= 0),
    }


def shifts(g: np.ndarray, avg: np.ndarray, w: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return each draw's change of the municipal log-odds, and how many municipalities reached each limit."""
    shift, limits = np.empty((len(g), len(FRAME))), np.zeros((len(g), 2))
    for i in range(len(g)):
        y, n, *limits[i] = corrected(g[i], avg[i], w[i])
        shift[i] = np.log(y / (n - y)) - np.log(Y / (N - Y))
    return shift, limits


def check_projection(checks: list[tuple[str, int, float]], g: np.ndarray, avg: np.ndarray, w: np.ndarray) -> None:
    """Refit the first draws in full; write approximation.csv and print whether the projection is accepted."""
    jobs = []
    for t, i, _ in checks:
        y, n, _, _ = corrected(g[i], avg[i], w[i])
        jobs.append((t, y, n, "bam"))
    c = pd.DataFrame(
        [(t, i, a, b, se) for (t, i, a), (b, se) in zip(checks, run(jobs), strict=True)],
        columns=["finding", "draw", "projected", "refitted", "se_refitted"],
    )
    c["error"] = c["projected"] - c["refitted"]
    c.round(5).to_csv(HERE / "approximation.csv", index=False)
    per = c.groupby("finding").agg(
        worst=("error", lambda e: e.abs().max()), mean=("error", "mean"), se=("se_refitted", "mean")
    )
    print(per.round(4).to_string())
    print("accepted:", bool((per["worst"] <= 0.03).all() and (per["mean"].abs() <= 0.01).all()))


def cross_moves(proj: dict[str, np.ndarray]) -> pd.DataFrame:
    """Return how each finding moves when recording falls 10% per SD of each condition."""
    moves = []
    for driver in OWN:
        y, n, _, _ = corrected(tilt(driver, np.log(0.9), "log"), R_MID, W_MID)
        s = np.log(y / (n - y)) - np.log(Y / (N - Y))
        moves.append({"recording_falls_10pct_per_sd_of": driver, **{t: -float(s @ proj[t][0]) for t in OWN}})
    return pd.DataFrame(moves)


def sex_draws(rng: np.random.Generator) -> list[dict]:
    """Return the summary of the sex difference for its three prior sets."""
    rows = []
    for name, centre, sd in (("main", np.log(0.70), 0.22), ("neutral", 0.0, 0.22), ("wide", np.log(0.70), 0.44)):
        b = B_SEX - (centre + sd * rng.standard_normal(DRAWS))
        noise = np.array([rng.standard_normal(DRAWS), rng.standard_t(17, DRAWS)])
        found = summary(b, noise, 0.006503, np.full(DRAWS, SD_SEX), -1.0)
        rows.append({"set": name, "finding": "Woman", "published": B_SEX, **found})
    return rows


def jackknife_se(rest: np.ndarray, full: np.ndarray | float) -> np.ndarray:
    """Return the leave-one-department-out error; the last axis of `rest` holds the 18 departments."""
    return np.asarray(np.sqrt(17 / 18 * ((rest - full) ** 2).sum(axis=-1)))


def set_rows(name: str, shifted: tuple, noise: np.ndarray, proj: dict, rest: dict) -> tuple[list[dict], dict]:
    """Return one prior set's summary per finding, and each finding's projected coefficients."""
    shift, limits = shifted
    rows, projected = [], {}
    for t in OWN:
        pub = PUB.loc[(t, OWN[t])]
        move = shift @ proj[t].T
        b = projected[t] = pub["estimado"] + move[:, 0]
        sj = jackknife_se(rest[t] + move[:, 1:], b[:, None])
        found = summary(b, noise, pub["ee"], sj, np.sign(pub["estimado"]))
        rows.append({"set": name, "finding": t, "published": pub["estimado"], **found}
                    | {"max_at_rate_1": limits[:, 0].max(), "max_at_top_share": limits[:, 1].max()})
    return rows, projected


def published_projections() -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
    """Return each finding's projection weights, in full and without each department, and its 18 refits."""
    keeps = [np.ones(len(FRAME), bool), *(d != DEP for d in np.unique(DEP))]
    proj = {t: np.array([projector(t, k) for k in keeps]) for t in OWN}
    base, size = run([(t, Y, N, "bam", k) for t in OWN for k in keeps[1:]]), len(keeps) - 1
    return proj, {t: np.array([b[0] for b in base[i * size : (i + 1) * size]]) for i, t in enumerate(OWN)}


def draws() -> None:
    """Draw from the priors, correct, project; check the projection against full refits; summarise."""
    rng, (proj, rest), rows = np.random.default_rng(SEED), published_projections(), []
    for name in ("main", "neutral", "wide", "declared"):
        g, avg, w = gradients(rng, name, DRAWS)
        noise = np.array([rng.standard_normal(DRAWS), rng.standard_t(17, DRAWS)])
        own, projected = set_rows(name, shifts(g, avg, w), noise, proj, rest)
        rows += own
        if name == "main":
            check_projection([(t, i, b[i]) for t, b in projected.items() for i in range(CHECKS)], g, avg, w)
    out, moves = pd.DataFrame(rows + sex_draws(rng)), cross_moves(proj)
    out.round(4).to_csv(HERE / "draws.csv", index=False)
    moves.round(4).to_csv(HERE / "cross.csv", index=False)
    print(out.round(3).to_string())
    print(moves.round(3).to_string())
    print({t: round(float(jackknife_se(rest[t], PUB.loc[(t, OWN[t]), "estimado"])), 4) for t in OWN})


def plant() -> None:
    """Plant a known undercount in simulated municipalities and see which correction gives the truth back."""
    rng = np.random.default_rng(SEED + 1)
    rows, jobs = [], []
    for case, theme, truth, g in (
        ("false finding", "Urban", 0.0, PUB.loc[("Urban", OWN["Urban"]), "estimado"]),
        ("hidden finding", "Education", 0.226, -0.226),
    ):
        table = fit(FRAME, [(theme, SPECS[theme])], R_FILE, "bam").set_index("termino")
        beta = table["estimado"].copy()
        beta[OWN[theme]] = truth
        eta = FRAME[SPECS[theme]].to_numpy() @ beta[SPECS[theme]].to_numpy()
        v = np.zeros(len(OWN))
        v[list(OWN).index(theme)] = g
        for rep in range(REPS):
            u = rng.normal(0, table["sd_dep"].iloc[0], DEP.max() + 1)[DEP] + rng.normal(
                0, table["sd_muni"].iloc[0], len(Y)
            )
            size = N.astype(int)
            c = optimize.brentq(lambda c, e=eta + u: (N * special.expit(c + e)).sum() - Y.sum() / R_MID, -20, 20)
            true = rng.binomial(size, special.expit(c + eta + u))
            a = optimize.brentq(
                lambda a, t=true, e=X @ v: (t * np.exp(np.minimum(0, a + e))).sum() / t.sum() - R_MID, -40, 40
            )
            seen = rng.binomial(true, np.exp(np.minimum(0, a + X @ v)))
            gone = rng.binomial(true - seen, W_MID)
            y, n = seen.astype(float), (size - gone).astype(float)
            sets = {"complete data": (true, size), "recorded, no correction": (y, n)}
            for label, vec, avg in (
                ("right gradient", v, R_MID),
                ("reversed gradient", -v, R_MID),
                ("right gradient, wrong average", v, 0.63),
            ):
                sets[label] = correct(y, n, recording(X @ vec, y, avg), W_MID)[:2]
            for label, (yy, nn) in sets.items():
                rows.append({"case": case, "truth": truth, "rep": rep, "fit": label})
                jobs.append((theme, yy, nn, "bam"))
    d = pd.DataFrame(rows)
    d["b"] = [b for b, _ in run(jobs)]
    t, x, _ = sex_table(1)
    woman, py = x[:, 1], t["persona_anios"].to_numpy()
    b = logistic(t["eventos"].to_numpy(float), py, x)
    b[1] = 0.0
    more = []
    for rep in range(200):
        true = rng.binomial(py.astype(int), special.expit(x @ b))
        seen = rng.binomial(true, np.where(woman == 1, 0.60 * np.exp(B_SEX), 0.60))
        s = t.assign(eventos=seen, persona_anios=py - YEARS * (true - seen))
        avg = seen.sum() / true.sum()
        sets = {
            "complete data": (true, py),
            "recorded, no correction": (s["eventos"], s["persona_anios"]),
            "right gradient": sex_correct(s, np.exp(B_SEX), avg),
            "reversed gradient": sex_correct(s, np.exp(-B_SEX), avg),
        }
        more += [
            {
                "case": "sex",
                "truth": 0.0,
                "rep": rep,
                "fit": k,
                "b": logistic(np.asarray(yy, float), np.asarray(nn, float), x)[1],
            }
            for k, (yy, nn) in sets.items()
        ]
    d = pd.concat([d, pd.DataFrame(more)], ignore_index=True)
    full = d[d["fit"] == "complete data"].set_index(["case", "rep"])["b"]
    d["miss"] = d["b"] - full.reindex(pd.MultiIndex.from_frame(d[["case", "rep"]])).to_numpy()
    out = (
        d.groupby(["case", "truth", "fit"], sort=False)
        .agg(mean_b=("b", "mean"), mean_miss=("miss", "mean"), sd_miss=("miss", "std"), reps=("b", "size"))
        .reset_index()
    )
    out.round(4).to_csv(HERE / "plant.csv", index=False)
    print(out.round(3).to_string())
    miss = out.set_index(["case", "fit"])["mean_miss"].abs().unstack()
    print("passes:", bool((miss["right gradient"] <= 0.03).all() and (miss["reversed gradient"] >= 0.15).all()))


SETS = {"main": 1000, "neutral": 1000, "wide": 1000, "declared": 1000}


def check() -> None:
    """Compare fitter.py with every mgcv fit already on record: published, tipping points and 160 draws."""
    rows = []
    for t, term in OWN.items():
        rows.append(("published, gam", t, PUB.loc[(t, term), "estimado"], PUB.loc[(t, term), "ee"], *quick(t, Y, N)))
    for _, r in pd.read_csv(HERE / "tipping.csv").query("rule != 'leave-one-out'").iterrows():
        v = np.zeros(len(OWN))
        v[list(OWN).index(r["finding"])] = PUB.loc[(r["finding"], OWN[r["finding"]]), "estimado"]
        if r["rule"] == "published":
            v = np.sign(v) * np.maximum(0, np.abs(v) - Z * PUB.loc[(r["finding"], OWN[r["finding"]]), "ee"])
        y, n, _, _ = corrected(v / (1 - R_MID if r["shape"] == "logit" else 1), R_MID, r["w"], r["shape"])
        rows.append(("tipping, gam", r["finding"], r["b_refit"], r["se_refit"], *quick(r["finding"], y, n)))
    g, avg, w = gradients(np.random.default_rng(SEED), "main", DRAWS)
    for _, r in pd.read_csv(HERE / "approximation.csv").iterrows():
        i = int(r["draw"])
        y, n, _, _ = corrected(g[i], avg[i], w[i])
        rows.append(("draws, bam", r["finding"], r["refitted"], r["se_refitted"], *quick(r["finding"], y, n)))
    d = pd.DataFrame(rows, columns=["source", "finding", "b_mgcv", "se_mgcv", "b_quick", "se_quick"])
    d["b_gap"], d["se_gap"] = (d["b_quick"] - d["b_mgcv"]).abs(), (d["se_quick"] - d["se_mgcv"]).abs()
    out = d.groupby(["source", "finding"]).agg(fits=("b_gap", "size"), b_gap=("b_gap", "max"), se_gap=("se_gap", "max"))
    jack = {t: leave_out(t, Y, N, quick(t, Y, N)[0]) - JACK.loc[(t, term), "ee_jack"] for t, term in OWN.items()}
    out.round(6).to_csv(HERE / "fitter_check.csv")
    print(
        out.round(6).to_string(), "\nleave-one-out error, difference:", {t: round(float(v), 6) for t, v in jack.items()}
    )
    print("accepted:", bool((out[["b_gap", "se_gap"]] <= AGREE).all().all() and max(map(abs, jack.values())) <= AGREE))


def leave_out(theme: str, y: np.ndarray, n: np.ndarray, b: float) -> float:
    """Return the leave-one-department-out standard error on these counts."""
    rest = np.array([quick(theme, y, n, d)[0] for d in np.unique(DEP)])
    return float(np.sqrt(17 / 18 * ((rest - b) ** 2).sum()))


def refits() -> None:
    """Refit the study's models on every draw, in full and without each department (plan.md, amendments 1 and 2)."""
    rng = np.random.default_rng(SEED + 2)
    rows = []
    for name, size in SETS.items():
        g, avg, w = gradients(rng, name, size)
        counts = [corrected(g[i], avg[i], w[i]) for i in range(size)]
        noise = np.array([rng.standard_normal(size), rng.standard_t(17, size)])
        for t, term in OWN.items():
            b, se = np.array([quick(t, y, n) for y, n, _, _ in counts]).T
            sj = np.array([leave_out(t, y, n, bi) for (y, n, _, _), bi in zip(counts, b, strict=True)])
            pub = PUB.loc[(t, term), "estimado"]
            rows.append(
                {"set": name, "draws": size, "finding": t, "published": pub, **summary(b, noise, se, sj, np.sign(pub))}
                | {"stronger": np.mean(np.sign(pub) * (b - pub) > 0)}
                | {"most_at_rate_1": max(c[2] for c in counts), "most_at_top_share": max(c[3] for c in counts)}
            )
        print(name, "done", flush=True)
    out = pd.DataFrame(rows)
    out.round(4).to_csv(HERE / "draws_refitted.csv", index=False)
    print(out.round(3).to_string())


def further() -> None:
    """Follow the secant for the two findings whose estimate had not reached zero (plan.md, amendment 1)."""
    first = pd.read_csv(HERE / "tipping.csv").query("rule == 'estimate' and w == @W_MID")

    def follow(row: pd.Series) -> dict[str, object]:
        k = list(OWN).index(row["finding"])
        g0, b0, g1, b1 = row["algebra"], row["left"], row["secant"], row["left_after_secant"]
        for step in range(1, 6):  # noqa: B007 - reported below
            g0, b0, g1 = g1, b1, g1 - b1 * (g1 - g0) / (b1 - b0)
            v = np.zeros(len(OWN))
            v[k] = g1 / (1 - R_MID if row["shape"] == "logit" else 1)
            y, n, ones, _ = corrected(v, R_MID, W_MID, row["shape"])
            b1 = refit(row["finding"], y, n, "gam")[0]
            if abs(b1) <= 0.01:
                break
        r = recording(X @ v, Y, R_MID, row["shape"])
        middle = np.percentile(X[:, k], [5, 95])
        low, high = np.interp(middle, np.sort(X[:, k]), r[np.argsort(X[:, k])])
        return {
            "finding": row["finding"],
            "shape": row["shape"],
            "algebra": row["algebra"],
            "gradient": g1,
            "left": b1,
            "steps": step,
            "at_rate_1": ones,
            "rate_at_p5": low,
            "rate_at_p95": high,
        }

    rows = [r for _, r in first[first["finding"].isin(["Earlier", "Geography"])].iterrows()]
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        out = pd.DataFrame(list(pool.map(follow, rows)))
    out.round(3).to_csv(HERE / "tipping_further.csv", index=False)
    print(out.round(3).to_string())


STAGES: dict[str, Callable[[], None]] = {
    "tipping": tipping,
    "draws": draws,
    "plant": plant,
    "check": check,
    "refits": refits,
    "further": further,
}

if __name__ == "__main__":
    STAGES[sys.argv[1]]()
