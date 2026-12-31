"""Associations with municipal history (RULE.md section 4), leaving out one department at a time.

Run from the project root: .venv/bin/python docs/checks/municipal-history/associate.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import os
from concurrent.futures import ThreadPoolExecutor

os.environ.update(dict.fromkeys(["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                                 "VECLIB_MAXIMUM_THREADS"], "1"))
import numpy as np
import pandas as pd

sys.path.insert(0, "docs/checks/municipal-history")
sys.path.insert(0, "docs/checks/cluster-intervals")
import common as c
from part2_departments import estimates, holm

from src.inference import jackknife as delete_one
from src.part2 import EARLIER, NODES, fit, model_frame, model_specs

FOUR = {"Urban": "Urban__urbana", "Education": "Education", "Geography": "dist_frontera_mx_km", "Earlier": EARLIER}
BASE = [*NODES["Geography"], *NODES["Identity"], *NODES["Urban"]]
OWN = [c.HIST, "m_" + c.HIST]
SPECS = [
    *((t + "+h", terms + OWN) for t, terms in model_specs() if t in FOUR),
    ("history_alone", OWN),
    ("history_adjusted", [*OWN, *BASE, *("m_" + x for x in BASE), EARLIER]),
]
KEYS = [*((t + "+h", v) for t, v in FOUR.items()), ("history_alone", c.HIST), ("history_adjusted", c.HIST)]


def add_history(frame: pd.DataFrame, x: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    """Return the frame with this version's outcome and history (in SDs, with its department mean), and the SD."""
    f = frame.drop(columns=["y", "n"]).merge(x[["muni_2002", c.HIST, "y", "n"]], on="muni_2002", validate="one_to_one")
    sd = float(f[c.HIST].std(ddof=0))
    f[c.HIST] = (f[c.HIST] - f[c.HIST].mean()) / sd
    f["m_" + c.HIST] = f.groupby("departamento")[c.HIST].transform("mean")
    return f, sd


def jackknife(frame: pd.DataFrame, specs: list, keys: list) -> pd.DataFrame:
    """Return each coefficient with its leave-one-department-out interval, t with 17 degrees of freedom."""
    departments = sorted(frame["departamento"].unique())
    parts = [(frame, "gam"), *((frame[frame["departamento"] != g], "bam") for g in departments)]
    with ThreadPoolExecutor(max_workers=3) as pool:
        fits = list(pool.map(lambda p: estimates(fit(p[0], specs, Path("src/glmm.R"), p[1]))[keys], parts))
    full, rest = fits[0], pd.concat(fits[1:], axis=1)
    j = delete_one(full.to_numpy(), rest.loc[full.index].to_numpy().T)
    return pd.DataFrame({"estimate": full, "se": j.se, "lo": j.low, "hi": j.high, "p": j.p,
                         "min_without_one": rest.min(axis=1), "max_without_one": rest.max(axis=1)})


def main() -> None:
    """Give the four published estimates back, then fit the six models for the three versions."""
    c.use_private_temp()
    frame = model_frame(*c.inputs())
    published = estimates(pd.read_csv("reports/part2_models.csv"))
    plain = [s for s in model_specs() if s[0] in FOUR]
    mine = estimates(fit(frame, plain, Path("src/glmm.R"), "gam"))
    worst = max(abs(mine[k] - published[k]) for k in FOUR.items())
    print(f"published estimates: largest difference {worst:.1e}")
    if not worst <= 1e-6:
        raise ValueError("the published estimates do not come back")
    out = []
    for v in c.VERSIONS:
        f, sd = add_history(frame, c.with_history(c.counts(v)))
        t = jackknife(f, SPECS, KEYS)
        t["holm"] = holm(t["p"])
        t["history_sd"] = sd
        own = t.index.get_level_values(1) == c.HIST
        for col in ["estimate", "lo", "hi"]:
            t[col + "_per_logit"] = np.where(own, t[col] / sd, np.nan)
        if v != "any":  # the published models on this version's outcome, for a like-for-like comparison
            p = jackknife(f, plain, list(FOUR.items()))[["estimate", "lo", "hi"]]
        else:
            p = pd.read_csv("docs/checks/cluster-intervals/part2_departments.csv").set_index(["modelo", "termino"])
            p = p.loc[list(FOUR.items()), ["estimado", "ic_inf_jack", "ic_sup_jack"]]
        p.index = pd.MultiIndex.from_tuples([(m + "+h", x) for m, x in p.index], names=t.index.names)
        t[["without_history", "without_lo", "without_hi"]] = p.set_axis(["a", "b", "c"], axis=1).reindex(t.index)
        out.append(t.reset_index().assign(version=v))
        print(out[-1].round(3).to_string(), flush=True)
    pd.concat(out, ignore_index=True).round(4).to_csv(c.HERE / "associations.csv", index=False)


if __name__ == "__main__":
    main()
