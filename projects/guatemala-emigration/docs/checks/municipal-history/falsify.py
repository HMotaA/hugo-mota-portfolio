"""Proof that the check can fail (RULE.md section 5): shuffled history, and a false link made by shared errors.

Run from the project root: .venv/bin/python docs/checks/municipal-history/falsify.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json
import os
from concurrent.futures import ProcessPoolExecutor

os.environ.update(dict.fromkeys(["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                                 "VECLIB_MAXIMUM_THREADS"], "1"))
import numpy as np
import pandas as pd
from scipy.special import expit

sys.path.insert(0, "docs/checks/municipal-history")
import common as c

from src.part2 import fit
from src.predict_base import EARLIER, emp_logit

SETTINGS = {  # name: (SD of logit reporting, share misdated, true link, runs)
    "none": (0.0, 0.0, 0.0, 100),
    "plausible": (0.5, 0.10, 0.0, 100),
    "harsh": (1.0, 0.25, 0.0, 100),
    "planted": (0.0, 0.0, 0.5, 50),
}
SHUFFLES = 100


def slope(x: pd.DataFrame) -> float:
    """Return the history-alone slope within departments, log-odds per log-odds."""
    f = x[["muni_2002", "departamento", "y", "n", c.HIST]].copy()
    f["m_" + c.HIST] = f.groupby("departamento")[c.HIST].transform("mean")
    t = fit(f, [("s", [c.HIST, "m_" + c.HIST])], Path("src/glmm.R"), "bam")
    return float(t.loc[t["termino"] == c.HIST, "estimado"].iloc[0])


def measure(x: pd.DataFrame) -> dict[str, float]:
    """Return the slope and the gain of (h) over (b), with the rule's verdict."""
    g = c.gains(c.fold_glms(x, {"b": [EARLIER], "h": [c.HIST]}), "b", power=False).iloc[0]
    return {"slope": slope(x), "gain": float(g["gain"]), "beats": bool(g["beats"])}


def spread(k: pd.Series, n: pd.Series, dept: pd.Series) -> tuple[np.ndarray, float]:
    """Return the department means of a logit and its variance within departments, sampling noise removed."""
    z = emp_logit(k, n)
    mean = z.groupby(dept).transform("mean")
    total = float(((z - mean) ** 2).sum() / (len(z) - dept.nunique()))
    return mean.to_numpy(), max(total - float((1 / (k + 0.5) + 1 / (n - k + 0.5)).mean()), 0.0)


def simulate(x: pd.DataFrame, setting: str, rng: np.random.Generator) -> pd.DataFrame:
    """Return municipalities whose two periods share only what the setting allows."""
    s, moved, link, _ = SETTINGS[setting]
    (mh, vh), (my, vy) = spread(x["k"], x["n"], x["departamento"]), spread(x["y"], x["n"], x["departamento"])
    log_r = np.log(expit(rng.normal(0, s, len(x))))
    u = log_r - np.log(expit(s * np.random.default_rng(0).normal(size=100_000))).mean()
    vu = float(np.var(np.log(expit(s * np.random.default_rng(0).normal(size=100_000)))))
    th = rng.normal(0, np.sqrt(max(vh - vu, 0)), len(x))
    ty = link * th + rng.normal(0, np.sqrt(max(vy - vu - link**2 * vh, 0)), len(x))
    n = x["n"].to_numpy()
    k = rng.binomial(n, expit(mh + th + u))
    y = rng.binomial(n, expit(my + ty + u))
    late = rng.binomial(k, moved)
    out = x[["muni_2002", "departamento", EARLIER]].assign(k=k - late, y=np.minimum(y + late, n), n=n)
    return c.with_history(out)


def job(args: tuple[str, int]) -> dict:
    """Run one shuffle or one simulated data set, on its own seed."""
    kind, i = args
    c.use_private_temp()
    x = c.with_history(c.counts("any")).merge(c.inputs()[0][["muni_2002", EARLIER]], on="muni_2002")
    place = ["shuffle", *SETTINGS].index(kind)
    rng = np.random.default_rng(np.random.SeedSequence([*c.SEED, place, i]))
    return {"kind": kind, **measure(c.shuffle(x, rng) if kind == "shuffle" else simulate(x, kind, rng))}


def main() -> None:
    """Run every shuffle and simulation on 3 processes; write their summary."""
    jobs = [("shuffle", i) for i in range(SHUFFLES)] + [(s, i) for s, v in SETTINGS.items() for i in range(v[3])]
    with ProcessPoolExecutor(max_workers=3) as pool:
        t = pd.DataFrame(list(pool.map(job, jobs, chunksize=5)))
    t.to_csv(c.WORK / "falsify_runs.csv", index=False)
    rows = []
    for kind, g in t.groupby("kind", sort=False):
        q = {f"{a}_{b}": float(g[a].quantile(p)) for a in ("slope", "gain") for b, p in
             (("p2_5", 0.025), ("median", 0.5), ("p97_5", 0.975))}
        rows.append({"kind": kind, "runs": len(g), "slope_mean": g["slope"].mean(), **q, "beats_b": g["beats"].mean()})
    out = pd.DataFrame(rows)
    out.round(3).to_csv(c.HERE / "falsify.csv", index=False)
    x = c.with_history(c.counts("any"))
    vh, vy = spread(x["k"], x["n"], x["departamento"])[1], spread(x["y"], x["n"], x["departamento"])[1]
    real = pd.read_csv(c.HERE / "associations.csv").query("version == 'any' and modelo == 'history_alone'").iloc[0]
    need = {name: float(np.exp(2 * 1.6448536 * np.sqrt(real[col] * vh)))
            for name, col in (("estimate", "estimate_per_logit"), ("lower_end", "lo_per_logit"))}
    (c.HERE / "falsify.json").write_text(json.dumps({
        "history_sd_within_departments": round(vh**0.5, 2), "outcome_sd_within_departments": round(vy**0.5, 2),
        "best_to_worst_reporting_needed": {k: round(v, 1) for k, v in need.items()}}, indent=1) + "\n", encoding="utf-8")
    print(out.round(3).to_string(), (c.HERE / "falsify.json").read_text(), sep="\n")


if __name__ == "__main__":
    main()
