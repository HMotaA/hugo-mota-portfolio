"""Prove the fitter on made-up data with known SDs. Writes proof.json. Usage: python prove.py."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json
import time

import numpy as np
from fitter import Array, Model, holm
from scipy import special, stats

HERE = Path(__file__).parent
LEVELS = (2, 10, 3)
N_DEP, PER_DEP = 18, 14
DROP = 1.92


def simulate(seed: int, dep_sd: float, muni_sd: float, trials: int, chunk: int | None = None) -> tuple[Model, Model]:
    """Made-up cells at a rate near 0.2%, whole and (if `chunk`) split into rows of at most `chunk` trials."""
    rng = np.random.default_rng(seed)
    n_muni = N_DEP * PER_DEP
    dep_of_muni = np.repeat(np.arange(N_DEP), PER_DEP)
    grid = np.meshgrid(*[np.arange(s) for s in LEVELS], np.arange(n_muni), indexing="ij")
    codes = [g.ravel() for g in grid]
    inputs = rng.normal(size=(n_muni, 3)) + rng.normal(size=(N_DEP, 3))[dep_of_muni]
    eta = -6.5 + inputs @ np.array([0.3, 0.0, -0.2]) + rng.normal(0, 1, N_DEP)[dep_of_muni] * dep_sd
    eta = (eta + rng.normal(0, 1, n_muni) * muni_sd)[codes[-1]]
    for code, size in zip(codes, LEVELS, strict=False):
        eta = eta + rng.normal(0, 0.5, size)[code]
    n = np.full(len(eta), trials) if chunk is None else np.full(len(eta), trials // chunk * chunk)
    if chunk is None:
        ev = rng.binomial(n, special.expit(eta)).astype(float)
        whole = Model(codes[:-1], codes[-1], dep_of_muni, inputs, ev, n.astype(float))
        return whole, whole
    row = np.repeat(np.arange(len(eta)), trials // chunk)
    small = rng.binomial(chunk, special.expit(eta)[row]).astype(float)
    ev = np.bincount(row, small)
    split_codes = [c[row] for c in codes]
    whole = Model(codes[:-1], codes[-1], dep_of_muni, inputs, ev, n.astype(float))
    split = Model(split_codes[:-1], split_codes[-1], dep_of_muni, inputs, small, np.full(len(row), float(chunk)))
    return whole, split


def dense_gap(model: Model) -> dict[str, float]:
    """Largest differences from a direct computation with the full design matrix."""
    fit = model.fit((0.7, 0.4))
    columns = [np.eye(s)[c] for c, s in zip(model.codes, model.sizes, strict=True)]
    design = np.hstack(columns) @ model.to_levels
    mu = special.expit(design @ fit.coef)
    pen = model.penalty((0.7, 0.4))
    hess = design.T @ (design * (model.trials * mu * (1 - mu))[:, None]) + np.diag(pen)
    grad = design.T @ (model.events - model.trials * mu) - pen * fit.coef
    random = fit.coef[model.n_fixed :]
    prior = float(stats.norm.logpdf(random, scale=pen[model.n_fixed :] ** -0.5).sum())
    loglik = float((model.events * np.log(mu) + (model.trials - model.events) * np.log1p(-mu)).sum())
    direct = loglik + prior + 0.5 * len(pen) * np.log(2 * np.pi) - 0.5 * np.linalg.slogdet(hess)[1]
    gap = float(np.abs(hess - fit.hessian).max() / np.abs(hess).max())
    return {"gradient": float(np.abs(grad).max()), "hessian_rel": gap, "criterion": float(abs(direct - fit.criterion))}


def recovery(dep_sd: float, muni_sd: float, runs: int) -> dict[str, float]:
    """Mean estimates over made-up data sets, coverage of the 1.92 interval test at the truth and z of a null input."""
    dep, muni, drop, null_z = [], [], [], []
    for seed in range(runs):
        model, _ = simulate(1000 + seed, dep_sd, muni_sd, 4000)
        best, _ = model.optimise((0.5, 0.5))
        dep.append(best.sds[0])
        muni.append(best.sds[1])
        drop.append(best.criterion - model.profile(max(dep_sd, 1e-3), best).criterion)
        place = model.n_fixed - 2
        null_z.append(float(best.coef[place] / np.sqrt(np.linalg.inv(best.hessian)[place, place])))
    result: Array = np.array(drop)
    return {"true_dep": dep_sd, "true_muni": muni_sd, "runs": runs, "mean_dep": float(np.mean(dep)),
            "rms_dep": float(np.sqrt(np.mean(np.square(dep)))), "min_dep": min(dep), "max_dep": max(dep),
            "mean_muni": float(np.mean(muni)), "share_truth_inside_1_92": float(np.mean(result < DROP)),
            "sd_null_z": float(np.std(null_z))}


def main() -> None:
    """Run every proof and write proof.json."""
    began = time.time()
    out: dict[str, object] = {"dense": dense_gap(simulate(1, 0.8, 0.4, 2000)[0])}
    whole, split = simulate(2, 0.8, 0.4, 4000, 40)
    answers = {}
    for name, model in (("whole", whole), ("split", split)):
        for start in ((0.02, 0.3), (1.5, 1.5)):
            best, evals = model.optimise(start)
            answers[f"{name}_{start[0]}"] = {"rows": len(model.events), "dep": best.sds[0], "muni": best.sds[1],
                                            "criterion": best.criterion, "evaluations": evals}
    out["split"] = answers
    out["pql_whole"] = whole.pql(whole.optimise((0.5, 0.5))[0])
    out["recovery"] = [recovery(0.8, 0.4, 40), recovery(0.0, 0.4, 20)]
    out["holm_example"] = holm(np.array([0.01, 0.04, 0.03])).tolist()  # by hand: 0.03, 0.06, 0.06
    out["seconds"] = time.time() - began
    (HERE / "proof.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
