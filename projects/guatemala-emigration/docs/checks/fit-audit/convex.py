"""Check C of RULE.md: plain binomial GLMs. One optimum exists, so the score must be 0 at the published answer.

Usage, from the project root: .venv/bin/python docs/checks/fit-audit/convex.py <scratch>
The studies' own code is run; every GLM that it fits is watched. The gap is half the Newton decrement: how much
log-likelihood is still to gain. It is computed from the counts and inputs, not read from statsmodels.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402


import numpy as np
import pandas as pd
import statsmodels.api as sm
from families import row, save

sys.path[:0] = [".", "docs/checks/fit-audit", "docs/checks/theme-gains", "docs/checks/municipal-history"]
import common as history
import gains
import jobs as jb

from src import predict_base as pb
from src.sensitivity import variants

METHOD = "convex.py: score and Newton decrement at the published answer"
SEEN: list[tuple[float, float]] = []
published_fit = sm.GLM.fit


def watched(self: sm.GLM, *args: object, **kwargs: object) -> object:
    """Fit as published, then record the log-likelihood and what is left to gain."""
    fit = published_fit(self, *args, **kwargs)
    k, n = self.endog * self.n_trials, self.n_trials
    eta = self.exog @ fit.params
    p = 1 / (1 + np.exp(-eta))
    g = self.exog.T @ (k - n * p)
    h = self.exog.T @ (self.exog * (n * p * (1 - p))[:, None])
    SEEN.append((float((k * eta - n * np.log1p(np.exp(eta))).sum()), float(0.5 * g @ np.linalg.solve(h, g))))
    return fit


def line(fit_id: str, doc: str, script: str) -> dict:
    """Return one row for the fits seen since the last call: the worst of them."""
    level, gap = max(SEEN, key=lambda s: s[1])
    out = row(
        fit_id,
        doc,
        script,
        "statsmodels GLM (IRLS), binomial",
        METHOD,
        gap <= 0.1,  # noqa: PLR2004 - RULE.md
        f"the worst of {len(SEEN)} fits: {gap:.1e} units left to gain",
    )
    SEEN.clear()
    return out | {"criterion_published": round(level, 4), "criterion_best": round(level + gap, 4)}


def main() -> None:
    """Run the published GLMs again and write their rows."""
    sm.GLM.fit = watched
    data, geo, config = jb.tables()
    parents, rows = set(pd.read_csv("data/crosswalk/crosswalk_2018_to_2002.csv")["cod_padre_2018"]), []
    for run, d in variants(data, parents).items():
        for g in sorted(d["departamento"].unique()):
            pb.model_b(*pb.fold_frames(d, geo, config, g))
        name = "PRED-b" if run == "base" else f"SENS-{run}-b"
        rows.append(line(name, "docs/results-prediction.md", "src/predict_base.py"))
    x, shares, cfg = gains.load()
    gains.predict(x, shares, cfg, gains.model_sets()[0])
    rows.append(line("TG-glm", "docs/checks/theme-gains/README.md", "docs/checks/theme-gains/gains.py"))
    for v in history.VERSIONS if jb.has_history() else ():
        h = history.with_history(history.counts(v)).merge(data[["muni_2002", pb.EARLIER]], on="muni_2002")
        models = {
            "b": [pb.EARLIER],
            "h": [history.HIST],
            "hd": [history.DEPT],
            "b+h": [pb.EARLIER, history.HIST],
            "h_pct": [history.PCT],
        }
        history.fold_glms(h, models)
        rows.append(
            line(f"MH-glm-{v}", "docs/checks/municipal-history/README.md", "docs/checks/municipal-history/common.py")
        )
    save(Path(sys.argv[1]), "convex", rows)


if __name__ == "__main__":
    main()
