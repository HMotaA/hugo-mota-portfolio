"""Can the checks fail? Planted faults that must be called wrong, each beside a clean look-alike that must be ok.

Usage, from the project root: .venv/bin/python docs/checks/fit-audit/plant.py <scratch>   (writes plant.csv here)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402, S603, S607

import os
import subprocess

for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ[_name] = "1"

import numpy as np
import pandas as pd

sys.path[:0] = [".", "docs/checks/fit-audit"]
import jobs as jb
import mixed
import mixtures as mx
from gp import Likelihood
from scipy.optimize import minimize

from src import household_types as ht
from src import part2
from src import predict_base as pb

HERE = Path("docs/checks/fit-audit")
SPARSE = """
suppressMessages(library(mgcv)); a <- commandArgs(TRUE); d <- read.csv(a[1])
d$departamento <- factor(d$departamento); d$muni <- factor(d$muni_2002)
f <- cbind(y, n - y) ~ x1 + s(departamento, bs = 're') + s(muni, bs = 're')
b <- bam(f, family = binomial, data = d, method = "fREML", discrete = TRUE)
sd <- sqrt(b$sig2 * sapply(b$smooth, `[[`, "S.scale") / b$sp)
write.csv(data.frame(dep = sd[[1]], muni = sd[[2]], converged = b$converged), a[2], row.names = FALSE)
"""


def simulated(seed: int) -> pd.DataFrame:
    """Return 252 made-up municipalities in 18 departments: SDs 0.6 and 0.8, rate near 0.4%, one input."""
    rng = np.random.default_rng(seed)
    dep = np.repeat(np.arange(1, 19), 14)
    x = rng.normal(size=252)
    eta = -5.5 + 0.3 * x + rng.normal(0, 0.6, 18)[dep - 1] + rng.normal(0, 0.8, 252)
    n = np.full(252, 60_000)
    return pd.DataFrame(
        {
            "muni_2002": np.arange(252) + 1,
            "departamento": dep,
            "x1": x,
            "n": n,
            "y": rng.binomial(n, 1 / (1 + np.exp(-eta))),
        }
    )


def split(d: pd.DataFrame, parts: int, rng: np.random.Generator) -> pd.DataFrame:
    """Split each municipality into rows of equal size; the counts, and so the likelihood, stay the same."""
    out = d.loc[d.index.repeat(parts)].reset_index(drop=True)
    size = int(d["n"].iloc[0] // parts)
    out["n"] = size
    out["y"] = np.concatenate([rng.multivariate_hypergeometric(np.full(parts, size), int(y)) for y in d["y"]])
    return out


def judge(d: pd.DataFrame, terms: list[str], sds: list[float]) -> tuple[float, list[float]]:
    """Return the criterion gap of a pair of SDs under check A, and the best SDs."""
    m, _ = mixed.model(jb.Job("plant", "", "", d, terms))
    best = m.best(np.log(np.maximum(sds, 1e-3)))
    return best["crit"] - m.crit(np.log(np.maximum(sds, 1e-3))), np.exp(best["log_sd"]).tolist()


def sparse_rows(scratch: Path) -> list[list]:
    """Fault 1: the usual discrete bam on few rows and on many sparse rows of the same data."""
    out, rng = [], np.random.default_rng(1)
    d = simulated(20261226)
    code = scratch / "sparse.R"
    code.write_text(SPARSE, encoding="utf-8")
    for name, parts, fault in (
        ("bam discrete, 252 rows", 1, False),
        ("bam discrete, 1,512,000 sparse rows", 6000, True),
    ):
        src, dst = scratch / "plant.csv", scratch / "plant_out.csv"
        split(d, parts, rng).to_csv(src, index=False)
        subprocess.run(["Rscript", str(code), str(src), str(dst)], check=True, capture_output=True)
        r = pd.read_csv(dst).iloc[0]
        gap, best = judge(d, ["x1"], [r["dep"], r["muni"]])
        out.append(
            [
                name,
                fault,
                gap,
                lp_limit(),
                f"reported convergence {bool(r['converged'])}; department SD "
                f"{r['dep']:.4f}, best {best[0]:.4f}; municipality SD {r['muni']:.4f}, best {best[1]:.4f}",
            ]
        )
        src.unlink()
    return out


def lp_limit() -> float:
    """Return RULE.md's limit for mixed models."""
    return 0.1


def lost_sd() -> list[list]:
    """Fault 2: a published theme model with its department SD set to 0.02."""
    frame = part2.model_frame(*jb.tables())
    t = pd.read_csv("reports/part2_models.csv").set_index("modelo").loc["Urban"]
    out = []
    for name, sd, fault in (
        ("Urban theme model as published", t["sd_dep"], False),
        ("the same, department SD 0.02", 0.02, True),
    ):
        gap, best = judge(frame, jb.theme_specs()["Urban"], [sd, t["sd_muni"]])
        out.append([name, fault, gap, lp_limit(), f"best department SD {best[0]:.4f}"])
    return out


def poor_starts() -> list[list]:
    """Fault 3: a mixture, a latent class model and a Gaussian process stopped at one poor start."""
    rng, out = np.random.default_rng(3), []
    # Made-up municipalities, three known types. The first version used the study's own inputs and failed twice, see
    # README.md: with 4 types the best answer is degenerate, and the published two types were no clean look-alike.
    draw = np.random.default_rng(4)
    x = draw.normal(size=(266, 11)) + 1.5 * draw.normal(size=(3, 11))[np.repeat([0, 1, 2], [120, 90, 56])]
    real, mx.inputs = mx.inputs, lambda: x
    one = [
        mx.GaussianMixture(
            3, covariance_type="diag", max_iter=3, tol=1e-8, init_params="random_from_data", random_state=0
        ).fit(x),
        mx.gt.fit_gmm(x, 3, 1, 20),
    ]
    names = ("mixture, 3 known types, 3 steps from one start", "mixture, 3 known types, 20 starts")
    for m, name, fault in zip(one, names, (True, False), strict=True):
        top = max(g[0] for g in mx.search(("diag", 3, 0, 40)) if g[1] >= mx.SMALLEST)
        out.append([name, fault, max(top - m.score(x) * len(x), 0), mx.LIMIT, ""])
    mx.inputs = real
    counts = made_up_homes(rng)
    top = max(mx.em(counts, 3, np.random.default_rng(s))[0] for s in range(30))
    early = mx.lca.fit(ht.X, counts, ht.LEVELS, 3, np.random.default_rng(0), 1)
    good = mx.em(counts, 3, np.random.default_rng(99))[0]
    for s in range(100, 110):
        good = max(good, mx.em(counts, 3, np.random.default_rng(s))[0])
    mx.lca.MAX_ITER, keep = 5, mx.lca.MAX_ITER
    short = mx.lca.fit(ht.X, counts, ht.LEVELS, 3, np.random.default_rng(0), 1)
    mx.lca.MAX_ITER = keep
    out += [
        ["latent classes, 5 steps from one start", True, top - short["ll"], mx.LIMIT, ""],
        [
            "latent classes, 11 long runs",
            False,
            max(top - good, 0),
            mx.LIMIT,
            f"one start of the study's own rule is {top - early['ll']:.2f} short",
        ],
    ]
    data, geo, config = jb.tables()
    tr, te = pb.fold_frames(data, geo, config, 1)
    z = pb.standardise(tr, te, pb.INPUTS)[0]
    k, n = tr["y"].to_numpy(), tr["n"].to_numpy()
    r = pb.emp_logit(k, n)
    like = Likelihood(z, r, (1 / (k + 0.5) + 1 / (n - k + 0.5)) / np.var(r))
    ends = []
    for s in [np.log(np.r_[1, np.ones(12), 0.1]), *rng.uniform(-1, 3, (12, 14))]:
        o = minimize(like.value, s, jac=True, method="L-BFGS-B", bounds=like.bounds, options={"maxiter": 2000})
        ends.append(-o.fun)
    bad = -minimize(
        like.value,
        np.r_[0, np.full(12, 6.0), 0],
        jac=True,
        method="L-BFGS-B",
        bounds=like.bounds,
        options={"maxiter": 2},
    ).fun
    out += [["Gaussian process, 2 steps from one start", True, max(ends) - bad, 0.1, ""]]
    return out


def made_up_homes(rng: np.random.Generator) -> np.ndarray:
    """Return simulated pattern counts of 1,000,000 households from three known classes."""
    theta = [np.vstack([rng.dirichlet(np.ones(n) * 0.7) for _ in range(3)]) for n in ht.LEVELS]
    p = sum(w * np.prod([t[c][ht.X[:, j]] for j, t in enumerate(theta)], axis=0) for c, w in enumerate((0.5, 0.3, 0.2)))
    return rng.multinomial(1_000_000, p / p.sum()).astype(float)


def main() -> None:
    """Run every plant; stop with an error if one is judged the wrong way."""
    rows = sparse_rows(Path(sys.argv[1])) + lost_sd() + poor_starts()
    t = pd.DataFrame(rows, columns=["case", "fault_planted", "criterion_gap", "limit", "detail"])
    t["called"] = np.where(t["criterion_gap"] > t["limit"], "wrong", "ok")
    t["right"] = (t["called"] == "wrong") == t["fault_planted"]
    t["criterion_gap"] = t["criterion_gap"].abs().round(4)
    t.to_csv(HERE / "plant.csv", index=False)
    sys.stdout.write(t.to_string() + "\n")
    if not t["right"].all():
        raise SystemExit("a plant was judged the wrong way")


if __name__ == "__main__":
    main()
