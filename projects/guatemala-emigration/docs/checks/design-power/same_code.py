"""Compare this check's models with the study's own code and mgcv, on simulated data (R needed, about half an hour).

Run from the project folder: .venv/bin/python docs/checks/design-power/same_code.py. Writes same_code.csv.
"""

import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: F401 - a missing file or argument is told in one line

sys.path[:0] = [str(Path(__file__).resolve().parent), "."]
import numpy as np
import pandas as pd
import power_models as pm
import power_world as pw
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, ConstantKernel, WhiteKernel

from src import predict_base as pb
from src.predict_ml import model_d

FOLD = 3
MGCV = """library(mgcv); a <- commandArgs(TRUE); x <- read.csv(a[1]); x$g <- factor(x$g); x$m <- factor(x$m)
tr <- droplevels(x[x$te == 0, ]); v <- paste0("x", 0:11)
f <- as.formula(paste("cbind(y, n - y) ~", paste(v, collapse = "+"), "+ s(g, bs = 're') + s(m, bs = 're')"))
b <- coef(gam(f, family = binomial, data = tr, method = "REML"))[c("(Intercept)", v)]
write.csv(data.frame(p = plogis(drop(cbind(1, as.matrix(x[x$te == 1, v])) %*% b))), a[2], row.names = FALSE)"""
Row = dict[str, Any]


def dataset(stream: int, i: int, gain: float) -> dict[str, Any]:
    """Return one simulated dataset of today's world."""
    c = pw.settings()
    return pw.make(np.random.default_rng([pw.SEED, stream, i]), c, pw.signal_for(c, gain))


def frame(d: dict[str, Any]) -> pd.DataFrame:
    """Return the dataset with the study's own column names."""
    names = [c for c in pb.INPUTS if c != pb.EARLIER]
    more = {pb.EARLIER: d["z"], "departamento": d["dep"], "muni_2002": range(len(d["n"])), "y": d["y"], "n": d["n"]}
    return pd.DataFrame(d["X"], columns=names).assign(**more)


def largest(a: np.ndarray, b: np.ndarray) -> float:
    """Return the largest difference between two sets of shares, in points."""
    return 100 * float(np.abs(a - b).max())


def simple(i: int) -> list[Row]:
    """Compare (a) and (b) in every fold with the study's functions, and (c) in one fold with mgcv."""
    d = dataset(9, i, 1.0)
    f, te = frame(d), d["dep"] == FOLD
    mine = pm.predict(d, d["dep"], ["a", "b", "c"], np.random.default_rng(0))
    out: list[Row] = []
    for m, theirs in (("a", pb.model_a), ("b", pb.model_b)):
        gaps = [
            largest(mine[m][d["dep"] == j], theirs(f[d["dep"] != j], f[d["dep"] == j])["pred"].to_numpy())
            for j in range(18)
        ]
        out.append({"model": m, "against": "the study's code, 18 folds", "largest_difference_points": max(gaps)})
    with tempfile.TemporaryDirectory() as tmp:
        x = pd.DataFrame(np.c_[d["z"], d["X"]], columns=[f"x{j}" for j in range(12)])
        x.assign(g=d["dep"], m=range(len(x)), y=d["y"], n=d["n"], te=te.astype(int)).to_csv(f"{tmp}/x.csv", index=False)
        subprocess.run(["Rscript", "-e", MGCV, f"{tmp}/x.csv", f"{tmp}/o.csv"], check=True, capture_output=True)  # noqa: S603, S607
        gap = largest(mine["c"][te], pd.read_csv(f"{tmp}/o.csv")["p"].to_numpy())
    return [*out, {"model": "c", "against": "mgcv, one fold", "largest_difference_points": gap}]


def boosting(i: int) -> list[Row]:
    """Compare (d), tuned as in the study, with the study's function in one fold."""
    d = dataset(9, i, 1.0)
    f, te = frame(d), d["dep"] == FOLD
    theirs = model_d(f[~te].reset_index(drop=True), f[te].reset_index(drop=True))[0]["pred"].to_numpy()
    x = np.c_[d["X"][:, :9], d["z"], d["X"][:, 9:]]  # the study's order of columns
    mine = pm.boosting(x, d["y"].astype(float), d["n"].astype(float), ~te, d["dep"], None)[0][te]
    return [{"model": "d", "against": "the study's code, one fold", "largest_difference_points": largest(mine, theirs)}]


def tuning(job: tuple[str, float, int]) -> tuple[str, float, list[float], list[float]]:
    """Return a dataset's gain as run and with the study's full search: 17 inner folds for (d), 11 starts for (e, el)."""
    m, gain, i = job
    d, got = dataset(1, i, gain), []
    for full in (False, True):
        g = np.random.default_rng([pw.SEED, 78, i])
        p = pm.predict(d, d["dep"], ["b", m], g, groups=None if full else 6, many=full)
        got.append(pm.compare(d, p, np.random.default_rng([pw.SEED, 79, i]))[m])
    return m, gain, got[0], got[1]


def likelihoods() -> Row:
    """Count for (e) in how many folds of one dataset the study's search finds the better likelihood."""
    d, warm, better = dataset(9, 1, 1.0), None, 0
    k, n, g = d["y"].astype(float), d["n"].astype(float), np.random.default_rng(0)
    y, noise = pm.logits(d)
    for j in range(18):
        tr = d["dep"] != j
        _, warm, mine = pm.gaussian(d, k, n, tr, False, warm, g)
        x = np.c_[d["X"], d["z"]]
        x = ((x - x[tr].mean(0)) / x[tr].std(0))[tr]
        kernel = ConstantKernel(1.0) * RBF(np.ones(12), (0.01, 1000.0)) + WhiteKernel(0.1, (1e-6, 10.0))
        gp = GaussianProcessRegressor(
            kernel, alpha=noise[tr] / y[tr].var(), normalize_y=True, n_restarts_optimizer=10, random_state=j
        )
        better += -gp.fit(x, y[tr]).log_marginal_likelihood_value_ < mine - 0.01
    return {"model": "e", "against": "scikit-learn, 11 starts, 18 folds", "folds_where_the_other_is_better": better}


def main() -> None:
    """Write same_code.csv."""
    rows = [r for i in range(2) for r in simple(i)]
    jobs = [("d", g, i) for g in (1.0, 2.0) for i in range(80)] + [(m, 1.0, i) for m in ("e", "el") for i in range(24)]
    with ProcessPoolExecutor(4) as pool:
        last = pool.submit(likelihoods)
        rows += [r for q in pool.map(boosting, range(2)) for r in q]
        got = list(pool.map(tuning, jobs))
        rows.append(last.result())
    for key in dict.fromkeys((m, g) for m, g, _, _ in got):
        a, b = (np.array([q[j] for q in got if q[:2] == key]) for j in (2, 3))
        diff = b[:, 0] - a[:, 0]
        p = [[pm.passes(r) for r in s] for s in (a.tolist(), b.tolist())]
        rows.append(
            {
                "model": key[0],
                "against": f"the study's full search, true gain {key[1]:g}",
                "datasets": len(a),
                "gain_as_run": a[:, 0].mean(),
                "gain_full_search": b[:, 0].mean(),
                "difference": diff.mean(),
                "difference_se": diff.std(ddof=1) / np.sqrt(len(a)),
                "passes_as_run": sum(p[0]),
                "passes_full_search": sum(p[1]),
                "verdicts_that_differ": sum(x != y for x, y in zip(*p, strict=True)),
            }
        )
    t = pd.DataFrame(rows)
    t.round(4).to_csv(pw.HERE / "same_code.csv", index=False)
    sys.stdout.write(t.round(3).to_string(index=False) + "\n")


if __name__ == "__main__":
    main()
