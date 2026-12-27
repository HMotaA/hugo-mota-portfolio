"""Check D of RULE.md for the Gaussian processes: the study's fits against this file's own likelihood and more starts.

Usage, from the project root (resumable, one file per fold in <scratch>/gp; fitted settings and error sums only):
  .venv/bin/python docs/checks/fit-audit/gp.py run  <scratch> <processes> [text the id must contain]
  .venv/bin/python docs/checks/fit-audit/gp.py rows <scratch>
The likelihood is written here from its formula; the study uses scikit-learn's.
"""
# ruff: noqa: E402

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_name] = "1"

import numpy as np
import pandas as pd
from scipy.linalg import cho_factor, cho_solve
from scipy.optimize import minimize

sys.path[:0] = [".", "docs/checks/fit-audit"]
import jobs as jb
from sklearn.gaussian_process import GaussianProcessRegressor

from src import compare as cp
from src import predict_base as pb
from src import predict_ml
from src.sensitivity import variants

STARTS, LIMIT = 40, 0.1
VERSIONS = ("e", "e_lineal")


class Likelihood:
    """Log marginal likelihood of constant * RBF (one length per input) + white noise + known noise, with gradient."""

    def __init__(self, x: np.ndarray, r: np.ndarray, alpha: np.ndarray) -> None:
        """Keep the squared distances of each input and the target in standard deviations."""
        self.x, self.alpha, self.mean, self.sd = x, alpha, r.mean(), r.std()
        self.t = (r - self.mean) / self.sd
        self.d2 = (x[:, None, :] - x[None, :, :]) ** 2
        big = np.log([1e5, *[1000.0] * x.shape[1], 10.0])
        self.bounds = list(zip(np.log([1e-5, *[0.01] * x.shape[1], 1e-6]), big, strict=True))

    def value(self, theta: np.ndarray) -> tuple[float, np.ndarray]:
        """Return minus the log-likelihood and its gradient at the log settings."""
        inv = np.exp(-2 * theta[1:-1])
        k = np.exp(theta[0] - 0.5 * self.d2 @ inv)
        try:
            c = cho_factor(k + np.diag(np.exp(theta[-1]) + self.alpha), lower=True, check_finite=False)
        except np.linalg.LinAlgError:
            return 1e10, np.zeros(len(theta))
        a = cho_solve(c, self.t, check_finite=False)
        m = np.outer(a, a) - cho_solve(c, np.eye(len(a)), check_finite=False)
        lml = -0.5 * self.t @ a - np.log(np.diag(c[0])).sum() - 0.5 * len(a) * np.log(2 * np.pi)
        mk = m * k
        grad = np.r_[mk.sum(), np.tensordot(mk, self.d2, axes=2) * inv, np.exp(theta[-1]) * np.trace(m)] / 2
        return -float(lml), -grad

    def predict(self, theta: np.ndarray, new: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Return the mean and standard deviation (white noise included) of new rows, on the target's scale."""
        inv = np.exp(-2 * theta[1:-1])
        k = np.exp(theta[0] - 0.5 * self.d2 @ inv) + np.diag(np.exp(theta[-1]) + self.alpha)
        s = np.exp(theta[0] - 0.5 * ((new[:, None, :] - self.x[None, :, :]) ** 2) @ inv)
        c = cho_factor(k, lower=True)
        var = np.exp(theta[0]) + np.exp(theta[-1]) - (s * cho_solve(c, s.T).T).sum(axis=1)
        return self.mean + self.sd * (s @ cho_solve(c, self.t)), self.sd * np.sqrt(var)


def frames() -> dict[str, dict]:
    """Return each published set of folds: its data, the extra history column if any, and the fold seeds."""
    data, geo, config = jb.tables()
    parents = set(pd.read_csv("data/crosswalk/crosswalk_2018_to_2002.csv")["cod_padre_2018"])
    sys.path.insert(0, "docs/checks/municipal-history")
    import common as c  # noqa: PLC0415 - a check's own module, found only after the line above

    hist = c.with_history(c.counts("any"))[["muni_2002", c.HIST]]
    out = {
        ("PRED" if k == "base" else f"SENS-{k}"): {"data": v, "hist": None} for k, v in variants(data, parents).items()
    }
    out["MH"] = {"data": data, "hist": hist}
    return {k: v | {"geo": geo, "config": config} for k, v in out.items()}


def fold(name: str, spec: dict, version: str, dept: int, seed: int) -> dict:
    """Repeat the study's fit for one fold, then search from many starts with this file's likelihood."""
    tr, te = pb.fold_frames(spec["data"], spec["geo"], spec["config"], dept)
    cols, linear = list(pb.INPUTS), [pb.EARLIER] if version == "e_lineal" else []
    if spec["hist"] is not None:
        tr, te = (f.merge(spec["hist"], on="muni_2002", how="left", validate="one_to_one") for f in (tr, te))
        cols.append("hist")
        linear = [*linear, "hist"] if linear else []
    box: dict[str, GaussianProcessRegressor] = {}

    class Spy(GaussianProcessRegressor):  # type: ignore[misc]
        """The study's regressor, kept after its fit."""

        def fit(self, x: np.ndarray, y: np.ndarray) -> "Spy":
            """Fit and keep."""
            box["gp"], box["x"], box["r"] = super().fit(x, y), x, y
            return self

    if name == "MH" and linear:
        import predict as mh  # noqa: PLC0415 - a check's own module

        mh.GaussianProcessRegressor = Spy
        shown = mh.gp(tr, te, seed, linear, cols)
    else:
        predict_ml.GaussianProcessRegressor, predict_ml.INPUTS = Spy, cols
        shown, _ = predict_ml.model_e(tr, te, seed, bool(linear))
    gp, inner = box["gp"], [c for c in cols if c not in linear]
    like = Likelihood(box["x"], box["r"], np.asarray(gp.alpha))
    old = -like.value(gp.kernel_.theta)[0]
    if abs(old - gp.log_marginal_likelihood_value_) > 1e-6:  # noqa: PLR2004 - rounding
        raise ValueError("this file's likelihood is not scikit-learn's")
    rng = np.random.default_rng([20261226, dept, len(cols), len(linear)])
    low, high = np.log([0.05, *[0.2] * len(inner), 0.001]), np.log([20, *[300.0] * len(inner), 2])
    best, theta, finals = old, gp.kernel_.theta, []
    for s in [gp.kernel_.theta, *rng.uniform(low, high, (STARTS, len(low)))]:
        o = minimize(
            like.value,
            s,
            jac=True,
            method="L-BFGS-B",
            bounds=like.bounds,
            options={"maxiter": 2000, "ftol": 1e-12, "gtol": 1e-6},
        )
        finals.append(-float(o.fun))
        if -o.fun > best + 1e-9:
            best, theta = -float(o.fun), o.x
    mean, sd = like.predict(theta, pb.standardise(tr, te, inner)[1])
    base = np.zeros(len(te))
    if linear:
        y = pb.emp_logit(tr["y"].to_numpy(), tr["n"].to_numpy())
        a, b = (np.column_stack([np.ones(len(f)), f[linear].to_numpy()]) for f in (tr, te))
        base = b @ np.linalg.lstsq(a, y, rcond=None)[0]
    new = pb.interval(base + mean, sd)
    keep = te[["muni_2002", "y", "n"]].reset_index(drop=True).assign(departamento=dept)
    parts = [t.reset_index(drop=True).join(keep).assign(modelo=m) for t, m in ((shown, "old"), (new, "new"))]
    return {
        "lml": [old, best],
        "starts_within_limit": int(sum(f > best - LIMIT for f in finals)),
        "lengths": [np.exp(gp.kernel_.theta[1:-1]).round(3).tolist(), np.exp(theta[1:-1]).round(3).tolist()],
        "inputs": inner,
        "_pred": pd.concat(parts),
    }


def one(args: tuple) -> str:
    """Do one fold unless its file exists; predictions stay in the private scratch folder."""
    name, spec, version, dept, seed, folder = args
    path = Path(folder) / f"{name}-{version}-{dept:02d}.json"
    if path.exists():
        return "kept"
    r = fold(name, spec, version, dept, seed)
    r.pop("_pred").to_csv(path.with_suffix(".csv"), index=False)
    path.with_suffix(".part").write_text(json.dumps(r) + "\n", encoding="utf-8")
    path.with_suffix(".part").rename(path)
    return f"{path.stem} {r['lml'][0]:.3f} -> {r['lml'][1]:.3f}"


def run(scratch: Path, processes: int, text: str) -> None:
    """Run every fold that is not done."""
    folder = scratch / "gp"
    folder.mkdir(parents=True, exist_ok=True)
    jobs = []
    for name, spec in frames().items():
        depts = sorted(int(d) for d in spec["data"]["departamento"].unique())
        seeds = [int(s.generate_state(1)[0]) for s in np.random.SeedSequence(pb.SEED).spawn(4)[3].spawn(len(depts))]
        jobs += [
            (name, spec, v, d, s, str(folder))
            for v in VERSIONS
            for d, s in zip(depts, seeds, strict=True)
            if text in f"{name}-{v}"
        ]
    with ProcessPoolExecutor(processes) as pool:
        for i, line in enumerate(pool.map(one, jobs), 1):
            sys.stdout.write(f"{i}/{len(jobs)} {line}\n")
            sys.stdout.flush()


def scores(files: list[Path], base: pd.DataFrame) -> pd.DataFrame:
    """Return the study's own scores and gains over (b) for the published fits and the best ones."""
    pred = pd.concat([pd.read_csv(p.with_suffix(".csv")) for p in files] + [base], ignore_index=True)
    models, cp.MODELS = cp.MODELS, ["b", "old", "new"]
    try:
        s = cp.scores(pred).set_index("modelo")
        g = cp.compare(pred, pb.SEED).set_index("modelo")
    finally:
        cp.MODELS = models
    return s.join(g, how="left")


def rows(scratch: Path) -> None:
    """Write one row per fold and one per published set into <scratch>/rows/gp.csv."""
    out = []
    sets = {
        "PRED": ("docs/results-prediction.md", "src/predict_ml.py"),
        "MH": ("docs/checks/municipal-history/README.md", "docs/checks/municipal-history/predict.py"),
    }
    for name, spec in frames().items():
        doc, script = sets.get(name, ("docs/results-prediction.md", "src/predict_ml.py (src/sensitivity.py)"))
        for v in VERSIONS:
            files = sorted((scratch / "gp").glob(f"{name}-{v}-??.json"))
            if len(files) != 18:  # noqa: PLR2004 - development departments
                continue
            got = [json.loads(p.read_text(encoding="utf-8")) for p in files]
            b = pd.concat(
                [
                    pb.model_b(*(x := pb.fold_frames(spec["data"], spec["geo"], spec["config"], d))).join(
                        x[1][["muni_2002", "departamento", "y", "n"]]
                    )
                    for d in sorted(spec["data"]["departamento"].unique())
                ]
            )
            s = scores(files, b.assign(modelo="b"))
            text = "; ".join(
                f"{k} {float(s.loc['old', c]):.{n}f} -> {float(s.loc['new', c]):.{n}f}"
                for k, c, n in (
                    ("error", "mae_municipio", 2),
                    ("slope", "pendiente", 2),
                    ("coverage", "cobertura_90", 3),
                    ("gain", "mejora_vs_b", 2),
                    ("low", "ic_inf", 2),
                    ("high", "ic_sup", 2),
                )
            )
            sys.stdout.write(f"{name} {v}: {sum(g['lml'][1] - g['lml'][0] > LIMIT for g in got)} of 18 folds; {text}\n")
            for p, g in zip(files, got, strict=True):
                gap = g["lml"][1] - g["lml"][0]
                note = f"{g['starts_within_limit']} of {STARTS + 1} starts reach the best"
                if gap > LIMIT:
                    note += f"; all 18 folds at their best: {text}"
                out.append(
                    {
                        "fit_id": f"GP-{p.stem}",
                        "doc": doc,
                        "script": script,
                        "tool": "scikit-learn GaussianProcessRegressor, 10 restarts",
                        "criterion_published": round(g["lml"][0], 4),
                        "criterion_best": round(g["lml"][1], 4),
                        "component": "",
                        "sd_published": "",
                        "sd_checked": "",
                        "second_method": f"gp.py: own likelihood, L-BFGS-B, {STARTS + 1} starts",
                        "verdict": "wrong" if gap > LIMIT else "ok",
                        "note": note,
                    }
                )
    (scratch / "rows").mkdir(exist_ok=True)
    pd.DataFrame(out).to_csv(scratch / "rows" / "gp.csv", index=False)


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(Path(sys.argv[2]), int(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else "")  # noqa: PLR2004
    else:
        rows(Path(sys.argv[2]))
