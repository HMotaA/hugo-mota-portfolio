"""Set the simulated world from published aggregates and the public 2002 inputs: settings.json and calibration.csv.

Run from the project folder: .venv/bin/python docs/checks/design-power/calibrate.py (under a minute). The columns of
dataset_dev.csv that hold the outcome are never loaded.
"""

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: F401 - a missing file or argument is told in one line

sys.path[:0] = [str(Path(__file__).resolve().parent), "."]
import numpy as np
import pandas as pd
import power_models as pm
import power_world as pw
from scipy.optimize import brentq, fsolve
from scipy.special import expit

from src.themes import build_indices, load_config

DATA, GEO, THEMES = "data/derived/dataset_dev.csv", "data/derived/geo_2002.csv", "config/themes.json"
SIZES = "reports/prediccion/errores_departamento.csv"
OUTCOME = ("hogares_pei1", "hogares_emig", "emigrantes_")
PUBLISHED = {
    "error of (a)": 4.00,
    "error of (b)": 3.45,
    "error of (a), by household": 3.39,
    "error of (b), by household": 2.95,
    "median municipal share": 3.26,
    "mean municipal share": 5.29,
    "household rate": 3.83,
    "correlation between departments": 0.52,
    "SD of the log-odds": 1.16,
    "gain of (a) over (b)": -0.56,
}
HISTORY = 2.04 / 3.45  # error of a place's own history over that of (b), docs/checks/municipal-history
EARLIER_LEAVERS = 34997 / 108601  # households with a departure in 2002-2007 over those in 2008-2018, same page
LISTED = 0.22  # 90% of municipalities list between 22% and 78% of their emigrants, same page


def inputs() -> dict[str, Any]:
    """Return the conditions' correlations between and within departments, and the size of municipalities."""
    d = pd.read_csv(DATA, usecols=lambda c: not c.startswith(OUTCOME))
    idx, _ = build_indices(d, load_config(Path(THEMES)), pd.Series(True, index=d.index))
    far = ["dist_capital_km", "dist_frontera_mx_km"]
    x = idx.merge(pd.read_csv(GEO)[["muni_2002", *far]], on="muni_2002", how="left").drop(columns="muni_2002")
    a = x.to_numpy(float)
    a = (a - a.mean(0)) / a.std(0)
    z = d["emig_previa_1992_2002_pct"].to_numpy()
    z = (z - z.mean()) / z.std()
    dep = pd.factorize(d["departamento"])[0]
    n_dep = dep.max() + 1
    means = np.stack([a[dep == j].mean(0) for j in range(n_dep)])
    line = np.c_[np.ones(n_dep), [z[dep == j][0] for j in range(n_dep)]]
    rest = a - means[dep]
    within = rest.T @ rest / (len(a) - n_dep)
    coef = np.linalg.lstsq(line, means, rcond=None)[0]
    left = means - line @ coef
    values, vectors = np.linalg.eigh(left.T @ left / (n_dep - 2) - within * np.mean(1 / np.bincount(dep)))
    log_n = np.log(d["hogares"])
    return {
        "conditions": list(x.columns),
        "sizes": sorted(pd.read_csv(SIZES, usecols=["municipios"])["municipios"].tolist()),
        "mean_log_n": float(log_n.mean()),
        "sd_log_n": float(log_n.std()),
        "between": ((vectors * np.maximum(values, 1e-3)) @ vectors.T).tolist(),
        "within": within.tolist(),
        "with_earlier": coef[1].tolist(),
    }


def level(c: dict[str, Any]) -> tuple[float, float]:
    """Solve the intercept and the size slope for the published household rate and mean municipal share."""
    g = pw.DRAWS

    def off(q: np.ndarray) -> list[float]:
        rest = np.sqrt(max(pw.spread(c) - (q[1] * c["sd_log_n"]) ** 2, 0))
        p = expit(q[0] + c["slope"] * g[0] + rest * g[1] + q[1] * c["sd_log_n"] * g[2])
        n = np.exp(c["mean_log_n"] + c["sd_log_n"] * g[2])
        return [
            100 * (p * n).sum() / n.sum() - PUBLISHED["household rate"],
            100 * p.mean() - PUBLISHED["mean municipal share"],
        ]

    mu, k = fsolve(off, [-3.5, -0.2])
    return float(mu), float(k)


def persistence(c: dict[str, Any]) -> float:
    """Return the correlation between periods that gives a place's own history its published error."""

    def ratio(rho: float) -> float:
        out = []
        for i in range(40):
            g = np.random.default_rng([pw.SEED, 5, i])
            d = pw.make(g, c, 0.0, departments=60, persistence=rho)
            h, n, y = g.binomial(d["y"], EARLIER_LEAVERS), d["n"].astype(float), d["y2"].astype(float)
            err = []
            for v in (np.log((h + 0.5) / (n - h + 0.5)), d["z"]):
                e = 0.0
                for j in range(60):
                    t = d["dep"] == j
                    b = pm.glm2(v[~t], y[~t], n[~t])
                    e += np.abs(expit(b[0] + b[1] * v[t]) - y[t] / n[t]).sum()
                err.append(e)
            out.append(err[0] / err[1])
        return float(np.mean(out))

    lo, hi = 0.3, 0.99
    for _ in range(9):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if ratio(mid) > HISTORY else (lo, mid)
    return (lo + hi) / 2


def other_worlds(c: dict[str, Any]) -> dict[str, Any]:
    """Return what the other designs change: less noise, a second period, a place's own history as baseline."""
    t, slope2 = pw.spread(c), c["slope"] ** 2
    g = np.random.default_rng(3).standard_normal(1_000_000)
    listing = float(np.var(np.log(expit(np.log((1 - LISTED) / LISTED) / 1.6448536 * g))))

    def error(s: float) -> float:
        eta = c["mu"] + np.sqrt(slope2 + t * (1 - s * s)) * pw.DRAWS[0]
        return 100 * float(np.abs(expit(eta + s * np.sqrt(t) * pw.DRAWS[1]) - expit(eta)).mean())

    s = brentq(lambda q: error(q) - error(1) * HISTORY, 0.2, 1)
    new = {k: c[k] * s for k in ("sd_dep", "sd_muni", "size_slope")}
    return {
        "persistence": persistence(c),
        "listing_noise": listing,
        "half_noise": 0.35,  # half of the municipality variance; the most that leaves the signal room
        "history": new | {"slope": float(np.sqrt(slope2 + t * (1 - s * s)))},
        "history_within": 1 - (slope2 + c["sd_dep"] ** 2) / (slope2 + t),
    }


def table(c: dict[str, Any]) -> pd.DataFrame:
    """Compare the published figures, most of them not fitted, with 300 simulated datasets."""
    rows = []
    for i in range(300):
        g = np.random.default_rng([pw.SEED, 1, i])
        d = pw.make(g, c, 0.0)
        p, y, n = pm.predict(d, d["dep"], ["a", "b"], g), d["y"] / d["n"], d["n"]
        a, b = pm.errors(d, p["a"]), pm.errors(d, p["b"])
        shares = np.bincount(d["dep"], d["y"]) / np.bincount(d["dep"], n)
        z = [d["z"][d["dep"] == j][0] for j in range(d["D"])]
        rows.append(
            [
                a.mean(),
                b.mean(),
                np.average(a, weights=n),
                np.average(b, weights=n),
                100 * np.median(y),
                100 * y.mean(),
                100 * d["y"].sum() / n.sum(),
                np.corrcoef(shares, z)[0, 1],
                pm.logits(d)[0].std(),
                (b - a).mean(),
            ]
        )
    r = np.array(rows)
    out = pd.DataFrame({"figure": list(PUBLISHED), "published": list(PUBLISHED.values()), "simulated_mean": r.mean(0)})
    out["simulated_p5"], out["simulated_p95"] = np.quantile(r, [0.05, 0.95], axis=0)
    return out


def main() -> None:
    """Write the settings, then the table that compares the simulated world with the published figures."""
    published = {"slope": 0.717, "sd_dep": 0.688, "sd_muni": 0.845}  # reports/part2_models.csv, row Earlier
    c = published | inputs()
    c["mu"], c["size_slope"] = level(c)
    ready = c | {k: np.array(c[k]) for k in ("between", "within", "with_earlier")}
    c |= {"other": other_worlds(ready)}
    (pw.HERE / "settings.json").write_text(json.dumps(c, indent=1) + "\n", encoding="utf-8")
    t = table(ready)
    t.round(3).to_csv(pw.HERE / "calibration.csv", index=False)
    sys.stdout.write(t.round(2).to_string(index=False) + "\n")


if __name__ == "__main__":
    main()
