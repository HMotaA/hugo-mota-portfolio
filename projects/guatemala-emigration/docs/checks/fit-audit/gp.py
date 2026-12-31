"""Check D of RULE.md for the Gaussian processes: the study's fits against this file's own likelihood and more starts.

Usage, from the project root (resumable, one file per fold in <scratch>/gp; fitted settings and error sums only):
  .venv/bin/python docs/checks/fit-audit/gp.py run  <scratch> <processes> [set-version, e.g. PRED-e_lineal]
  .venv/bin/python docs/checks/fit-audit/gp.py more <scratch> <processes> [the same]   100 more starts (clarification 3)
  .venv/bin/python docs/checks/fit-audit/gp.py rows <scratch>
The likelihood is written here from its formula; the study uses scikit-learn's.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402

import json
import os
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor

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
from src import predict_ml, step9
from src.sensitivity import variants

STARTS, LIMIT = 40, 0.1
MORE = 100  # half of them random over the whole range the study allows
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
    out = {
        ("PRED" if k == "base" else f"SENS-{k}"): {"data": v, "hist": None} for k, v in variants(data, parents).items()
    }
    if jb.has_history():
        sys.path.insert(0, "docs/checks/municipal-history")
        import common as c  # noqa: PLC0415 - a check's own module, found only after the line above

        out["MH"] = {"data": data, "hist": c.with_history(c.counts("any"))[["muni_2002", c.HIST]]}
    out["STEP9"] = {"data": data, "hist": None}  # its training side only: every development department
    return {k: v | {"geo": geo, "config": config} for k, v in out.items()}


def study(name: str, spec: dict, version: str, dept: int, seed: int, search: bool = True) -> dict:  # noqa: PLR0913
    """Run the study's code for one fold and keep its regressor, its data and its predictions.

    Without `search` the regressor is not optimised: only the data it was given are wanted.
    """
    tr, te = pb.fold_frames(spec["data"], spec["geo"], spec["config"], dept)
    te = tr.copy() if te.empty else te  # step 9: the 4 scored departments stay closed, so there is nothing to predict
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
            self.optimizer = self.optimizer if search else None
            box["gp"], box["x"], box["r"] = super().fit(x, y), x, y
            return self

    if name == "MH" and linear:
        import predict as mh  # noqa: PLC0415 - a check's own module

        mh.GaussianProcessRegressor = Spy
        shown = mh.gp(tr, te, seed, linear, cols)
    else:
        predict_ml.GaussianProcessRegressor, predict_ml.INPUTS = Spy, cols
        shown, _ = predict_ml.model_e(tr, te, seed, bool(linear))
    return {
        "gp": box["gp"],
        "x": box["x"],
        "r": box["r"],
        "shown": shown,
        "tr": tr,
        "te": te,
        "cols": cols,
        "lin": linear,
    }


def predictions(like: Likelihood, theta: np.ndarray, d: dict) -> pd.DataFrame:
    """Return this file's predictions for the held-out rows at some settings, with 90% intervals."""
    tr, te, linear = d["tr"], d["te"], d["lin"]
    mean, sd = like.predict(theta, pb.standardise(tr, te, [c for c in d["cols"] if c not in linear])[1])
    base = np.zeros(len(te))
    if linear:
        y = pb.emp_logit(tr["y"].to_numpy(), tr["n"].to_numpy())
        a, b = (np.column_stack([np.ones(len(f)), f[linear].to_numpy()]) for f in (tr, te))
        base = b @ np.linalg.lstsq(a, y, rcond=None)[0]
    out: pd.DataFrame = pb.interval(base + mean, sd)
    return out


def climb(like: Likelihood, start: np.ndarray) -> tuple[float, np.ndarray]:
    """Maximise the likelihood from one start."""
    options = {"maxiter": 2000, "ftol": 1e-12, "gtol": 1e-6}
    o = minimize(like.value, start, jac=True, method="L-BFGS-B", bounds=like.bounds, options=options)
    return -float(o.fun), o.x


def fold(name: str, spec: dict, version: str, dept: int, seed: int) -> dict:
    """Repeat the study's fit for one fold, then search from many starts with this file's likelihood."""
    d = study(name, spec, version, dept, seed)
    box, shown, te, cols, linear = d, d["shown"], d["te"], d["cols"], d["lin"]
    gp, inner = box["gp"], [c for c in cols if c not in linear]
    like = Likelihood(box["x"], box["r"], np.asarray(gp.alpha))
    old = -like.value(gp.kernel_.theta)[0]
    if abs(old - gp.log_marginal_likelihood_value_) > 1e-6:  # noqa: PLR2004 - rounding
        raise ValueError("this file's likelihood is not scikit-learn's")
    rng = np.random.default_rng([20261226, dept, len(cols), len(linear)])
    low, high = np.log([0.05, *[0.2] * len(inner), 0.001]), np.log([20, *[300.0] * len(inner), 2])
    best, theta, finals = old, gp.kernel_.theta, []
    for s in [gp.kernel_.theta, *rng.uniform(low, high, (STARTS, len(low)))]:
        top, at = climb(like, s)
        finals.append(top)
        if top > best + 1e-9:
            best, theta = top, at
    new = predictions(like, theta, d)
    keep = te[["muni_2002", "y", "n"]].reset_index(drop=True).assign(departamento=dept)
    parts = [t.reset_index(drop=True).join(keep).assign(modelo=m) for t, m in ((shown, "old"), (new, "new"))]
    return {
        "lml": [old, best],
        "starts_within_limit": int(sum(f > best - LIMIT for f in finals)),
        "lengths": [np.exp(gp.kernel_.theta[1:-1]).round(3).tolist(), np.exp(theta[1:-1]).round(3).tolist()],
        "inputs": inner,
        "_pred": pd.concat(parts),
    }


def again(args: tuple) -> str:
    """Search one fold from 100 more starts; where a better answer turns up, keep it and its predictions."""
    name, spec, version, dept, seed, folder = args
    path = Path(folder) / f"{name}-{version}-{dept:02d}.json"
    r = json.loads(path.read_text(encoding="utf-8"))
    if "more" in r:
        return "kept"
    d = study(name, spec, version, dept, seed, search=False)
    like = Likelihood(d["x"], d["r"], np.asarray(d["gp"].alpha))
    low, high = np.array(like.bounds).T
    near = np.log([[0.05, *[0.2] * (len(low) - 2), 0.001], [20, *[300.0] * (len(low) - 2), 2]])
    rng = np.random.default_rng([20261226, 3, dept, len(d["cols"]), len(d["lin"])])
    starts = [*rng.uniform(*near, (MORE // 2, len(low))), *rng.uniform(low, high, (MORE // 2, len(low)))]
    found = [climb(like, s) for s in starts]
    top, theta = max(found, key=lambda f: f[0])
    first = r["lml"][1]
    best = max(top, first)
    if top > first + 1e-4:
        r["lml"][1], r["lengths"][1] = top, np.exp(theta[1:-1]).round(3).tolist()
        table = path.with_suffix(".csv")
        if table.exists():
            t = pd.read_csv(table)
            t.loc[t["modelo"] == "new", ["pred", "lo", "hi"]] = predictions(like, theta, d)[
                ["pred", "lo", "hi"]
            ].to_numpy()
            t.to_csv(table, index=False)
    reach = [sum(f[0] > best - LIMIT for f in part) for part in (found[: MORE // 2], found[MORE // 2 :])]
    r["more"] = {"first_search": first, "near_reach": reach[0], "wide_reach": reach[1]}
    path.with_suffix(".part").write_text(json.dumps(r) + "\n", encoding="utf-8")
    path.with_suffix(".part").rename(path)
    return f"{path.stem} published {r['lml'][0]:.3f}, 41 starts {first:.3f}, 100 more {top:.3f}; reach {reach}"


def one(args: tuple) -> str:
    """Do one fold unless its file exists; predictions stay in the private scratch folder."""
    name, spec, version, dept, seed, folder = args
    path = Path(folder) / f"{name}-{version}-{dept:02d}.json"
    if path.exists():
        return "kept"
    r = fold(name, spec, version, dept, seed)
    pred = r.pop("_pred")
    if name != "STEP9":
        pred.to_csv(path.with_suffix(".csv"), index=False)
    path.with_suffix(".part").write_text(json.dumps(r) + "\n", encoding="utf-8")
    path.with_suffix(".part").rename(path)
    return f"{path.stem} {r['lml'][0]:.3f} -> {r['lml'][1]:.3f}"


def run(scratch: Path, processes: int, text: str, job: Callable[[tuple], str] = one) -> None:
    """Run every fold that is not done."""
    folder = scratch / "gp"
    folder.mkdir(parents=True, exist_ok=True)
    jobs = []
    for name, spec in frames().items():
        depts = sorted(int(d) for d in spec["data"]["departamento"].unique())
        seeds = [int(s.generate_state(1)[0]) for s in np.random.SeedSequence(pb.SEED).spawn(4)[3].spawn(len(depts))]
        if name == "STEP9":
            depts, seeds = [step9.HELD], [step9.gp_seed()]
        jobs += [
            (name, spec, v, d, s, str(folder))
            for v in VERSIONS
            for d, s in zip(depts, seeds, strict=True)
            if text in f"{name}-{v}"
        ]
    with ProcessPoolExecutor(processes) as pool:
        for i, line in enumerate(pool.map(job, jobs), 1):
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


def reached(g: dict) -> str:
    """Say how many starts of the second search come within the limit of the best answer found, and what it added."""
    m = g["more"]
    text = f"best of {STARTS + 1 + MORE} starts; of the last {MORE}, {m['near_reach']} of {MORE // 2} near and "
    text += f"{m['wide_reach']} of {MORE // 2} wide reach it"
    late = g["lml"][1] - m["first_search"]
    return text + (f"; the first {STARTS + 1} had missed it by {late:.3f}" if late > 0.01 else "")  # noqa: PLR2004


def training_row(version: str, g: dict) -> dict:
    """Return the row of step 9's fit on the 18 development departments."""
    gap = g["lml"][1] - g["lml"][0]
    note = f"training side only, fitted again on the 18 development departments; {reached(g)}"
    if gap > LIMIT:
        note += "; the effect on the 4 scored departments is unknown: their file stays closed"
    return {
        "fit_id": f"STEP9-{version}",
        "doc": "docs/results-prediction.md",
        "script": "src/step9.py",
        "tool": "scikit-learn GaussianProcessRegressor, 10 restarts",
        "criterion_published": round(g["lml"][0], 4),
        "criterion_best": round(g["lml"][1], 4),
        "component": "",
        "sd_published": "",
        "sd_checked": "",
        "second_method": f"gp.py: own likelihood, L-BFGS-B, {STARTS + 1 + MORE} starts",
        "verdict": "wrong" if gap > LIMIT else "ok",
        "note": note,
    }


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
            if name == "STEP9" and files:
                out.append(training_row(v, json.loads(files[0].read_text(encoding="utf-8"))))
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
                note = reached(g)
                if gap > LIMIT:
                    note += f"; all 18 folds at the best found: {text}"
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
                        "second_method": f"gp.py: own likelihood, L-BFGS-B, {STARTS + 1 + MORE} starts",
                        "verdict": "wrong" if gap > LIMIT else "ok",
                        "note": note,
                    }
                )
    (scratch / "rows").mkdir(exist_ok=True)
    pd.DataFrame(out).to_csv(scratch / "rows" / "gp.csv", index=False)


if __name__ == "__main__":
    if sys.argv[1] in {"run", "more"}:
        run(Path(sys.argv[2]), int(sys.argv[3]), "".join(sys.argv[4:]), one if sys.argv[1] == "run" else again)
    else:
        rows(Path(sys.argv[2]))
