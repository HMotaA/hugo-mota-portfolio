"""Checks of the refits by other routes (run from the project root: .venv/bin/python docs/checks/finding3/verify.py).

1. H's held-out shares from the solution of Henderson's equations equal the ones used. 2. A held-out department's
outcome does not reach its own prediction. 3. A pair fit equals the study's own fold on a table without the other
department (boosting, which has no random start).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

sys.path.insert(0, "docs/checks/finding3")
import common as c
import hier
import numpy as np
import pandas as pd
from scipy.special import expit

import fits
from src import predict_base as pb
from src.predict_ml import model_d


def main() -> None:
    """Print the largest difference of each check; each must be about 0."""
    data, geo, config = fits.tables()
    depts = sorted(int(d) for d in data["departamento"].unique())
    sds = pd.read_csv(c.WORK / "h_sds.csv").query("model == 'H'").set_index("dept")[hier.PARTS]
    worst = leak = 0.0
    for g in depts:
        tr, te = fits.frames("main", (g,))
        d, log_sd = hier.design(tr, te, True), sds.loc[g].to_numpy()
        s, m, k = np.exp(log_sd), len(tr), d["x"].shape[1]
        w = np.column_stack([d["f"], d["x"], d["z"], np.eye(m)])
        ridge = np.r_[0, 0, np.full(k, s[0] ** -2), np.full(d["z"].shape[1], s[1] ** -2), np.full(m, s[2] ** -2)]
        sol = np.linalg.solve((w.T / d["v"]) @ w + np.diag(ridge), (w.T / d["v"]) @ d["y"])
        mine = hier.predict(d, log_sd)
        worst = max(worst, np.abs(expit(np.column_stack([d["ft"], d["xt"]]) @ sol[: 2 + k]) - mine).max())
        moved = data.assign(**{fits.TARGET: data[fits.TARGET].where(data["departamento"] != g, 1)})
        tr2, te2 = pb.fold_frames(moved, geo, config, g)
        leak = max(leak, np.abs(hier.predict(hier.design(tr2, te2, True), log_sd) - mine).max())
    print(f"H by Henderson's equations: {worst:.1e}; H after changing the held-out outcome: {leak:.1e}")
    i, j = depts[3], depts[5]
    tr, te = pb.fold_frames(data[data["departamento"] != i].reset_index(drop=True), geo, config, j)
    own = pd.Series(model_d(tr, te)[0]["pred"].to_numpy(), te["muni_2002"])
    pair = pd.read_csv(c.WORK / "folds" / f"main_d_{i:02d}_{j:02d}.csv").set_index("muni_2002")["pred"]
    print(f"boosting, pair fit against the study's fold: {(own - pair[own.index]).abs().max():.1e}")


if __name__ == "__main__":
    main()
