"""Prediction comparison with municipal history (RULE.md section 3).

Run from the project root:
  .venv/bin/python docs/checks/municipal-history/predict.py fast     (reproduce (b), then the quick models)
  .venv/bin/python docs/checks/municipal-history/predict.py slow     (the four richer models, 3 processes, resumable)
  .venv/bin/python docs/checks/municipal-history/predict.py tables   (scores and gains)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import os
from concurrent.futures import ProcessPoolExecutor

os.environ.update(dict.fromkeys(["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                                 "VECLIB_MAXIMUM_THREADS"], "1"))
import numpy as np
import pandas as pd
import statsmodels.api as sm

sys.path.insert(0, "docs/checks/municipal-history")
import common as c
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, ConstantKernel, WhiteKernel

from src import predict_base as pb
from src import predict_glmm, predict_ml

PUBLISHED = "reports/prediccion/predicciones.csv"
B_ERROR = 3.447077  # docs/results-prediction.md, Checks
KEEP = ["modelo", "departamento", "muni_2002", "pred", "lo", "hi", "y", "n"]


def gp(tr: pd.DataFrame, te: pd.DataFrame, seed: int, linear: list[str], cols: list[str]) -> pd.DataFrame:
    """Return `src/predict_ml.py` model (e) with any set of inputs in the linear mean instead of the kernel."""
    inner = [x for x in cols if x not in linear]
    xtr, xte = pb.standardise(tr, te, inner)
    k, n = tr["y"].to_numpy(), tr["n"].to_numpy()
    y = pb.emp_logit(k, n)
    alpha = 1 / (k + 0.5) + 1 / (n - k + 0.5)
    a = sm.add_constant(tr[linear].to_numpy(), has_constant="add")
    b = sm.add_constant(te[linear].to_numpy(), has_constant="add")
    coef = np.linalg.lstsq(a, y, rcond=None)[0]
    r = y - a @ coef
    kernel = ConstantKernel(1.0) * RBF(np.ones(len(inner)), (0.01, 1000.0)) + WhiteKernel(0.1, (1e-6, 10.0))
    fit = GaussianProcessRegressor(kernel, alpha=alpha / np.var(r), normalize_y=True, n_restarts_optimizer=10,
                                   random_state=seed).fit(xtr, r)
    mean, sd = fit.predict(xte, return_std=True)
    return pb.interval(b @ coef + mean, sd)


def slow_job(job: tuple[str, int, int, str]) -> str:
    """Fit one richer model for one held-out department, with history, shuffled history or none; save its predictions."""
    model, dept, seed, history = job
    path = c.WORK / "folds" / f"{model}_{dept:02d}_{history}.csv"
    if path.exists():
        return path.name
    c.use_private_temp()
    data, geo, config = c.inputs()
    tr, te = pb.fold_frames(data, geo, config, dept)
    cols = list(pb.INPUTS)
    if history != "published":
        h = c.with_history(c.counts("any"))
        if history == "shuffled":
            h = c.shuffle(h, np.random.default_rng(np.random.SeedSequence([*c.SEED, 99])))
        h = h[["muni_2002", c.HIST]]
        tr, te = (f.merge(h, on="muni_2002", how="left", validate="one_to_one") for f in (tr, te))
        cols.append(c.HIST)
    predict_glmm.INPUTS = predict_ml.INPUTS = cols
    if model == "c":
        out = predict_glmm.model_c(tr, te, Path("src/glmm_pred.R"), Path("data/derived/vecinos_2002.csv"))
    elif model == "d":
        out = predict_ml.model_d(tr, te)[0]
    elif model == "e":
        out = predict_ml.model_e(tr, te, seed, False)[0]
    else:
        out = gp(tr, te, seed, [pb.EARLIER, *cols[len(pb.INPUTS):]], cols)
    out = out.assign(modelo=model + {"h": "+h", "shuffled": "+shuffled", "published": ""}[history], departamento=dept, muni_2002=te["muni_2002"].to_numpy(),
                     y=te["y"].to_numpy(), n=te["n"].to_numpy())
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path.with_suffix(".part"), index=False)
    path.with_suffix(".part").rename(path)
    return path.name


def fast() -> None:
    """Give the published (b) back exactly, then run the quick models for the three versions."""
    pub = pd.read_csv(PUBLISHED)
    pub_b = pub[pub["modelo"] == "b"].set_index("muni_2002")["pred"]
    data = c.inputs()[0][["muni_2002", pb.EARLIER]]
    parts = []
    for v in c.VERSIONS:
        x = c.with_history(c.counts(v)).merge(data, on="muni_2002", validate="one_to_one")
        if v == "any":
            b = c.fold_glms(x, {"b": [pb.EARLIER]})
            worst = float((b.set_index("muni_2002")["pred"] - pub_b).abs().max(skipna=False))
            err = float((100 * (b["pred"] - b["y"] / b["n"])).abs().mean())
            print(f"published (b): largest difference {worst:.1e}, error {err:.6f}")
            if not worst <= 1e-9 or round(err, 6) != B_ERROR:
                raise ValueError("the published (b) does not come back")
        models = {"b": [pb.EARLIER], "h": [c.HIST], "hd": [c.DEPT], "b+h": [pb.EARLIER, c.HIST], "h_pct": [c.PCT]}
        parts.append(c.fold_glms(x, models).assign(version=v))
    pd.concat(parts, ignore_index=True).to_csv(c.WORK / "fast.csv", index=False)


def slow() -> None:
    """Give fold 1 of the published models back, then run the four models with history on the 18 folds."""
    depts = sorted(int(d) for d in c.inputs()[0]["departamento"].unique())
    seeds = [int(s.generate_state(1)[0]) for s in np.random.SeedSequence(pb.SEED).spawn(4)[3].spawn(len(depts))]
    names = ["e_lineal", "e", "d", "c"]
    jobs = [(m, depts[0], seeds[0], "published") for m in names]
    jobs += [(m, d, s, "h") for m in names for d, s in zip(depts, seeds, strict=True)]
    jobs[4:4] = [("d", d, s, "shuffled") for d, s in zip(depts, seeds, strict=True)]
    with ProcessPoolExecutor(max_workers=3) as pool:
        for i, name in enumerate(pool.map(slow_job, jobs)):
            print(i + 1, "of", len(jobs), name, flush=True)


def check_published(pub: pd.DataFrame) -> None:
    """Stop unless each published model that `slow` refitted gives its fold 1 predictions back."""
    paths = sorted((c.WORK / "folds").glob("*_published.csv"))
    if not paths:
        raise ValueError("no refitted published model to check: run `slow` first")
    for path in paths:
        t = pd.read_csv(path)
        p = pub[(pub["modelo"] == t["modelo"].iloc[0]) & (pub["departamento"] == t["departamento"].iloc[0])]
        gaps = (t.set_index("muni_2002")["pred"] - p.set_index("muni_2002")["pred"]).abs()
        worst = float(gaps.max(skipna=False))  # a municipality in only one of the two is a failure
        print(f"fold 1, {t['modelo'].iloc[0]}: largest difference from the published predictions {worst:.1e}")
        if not worst <= 1e-6:
            raise ValueError("a published model does not come back on fold 1")


def finished(quick: pd.DataFrame, pub: pd.DataFrame) -> pd.DataFrame:
    """Return the published richer models and those with history that have all 18 folds, for the main version."""
    truth = quick[(quick["version"] == "any") & (quick["modelo"] == "b")].set_index("muni_2002")
    rich = pub[pub["modelo"] != "b"].copy()
    rich["y"], rich["n"] = (rich["muni_2002"].map(truth[x]) for x in ("y", "n"))
    folds = [pd.read_csv(p) for p in sorted((c.WORK / "folds").glob("*.csv")) if "published" not in p.name]
    done = pd.concat(folds, ignore_index=True) if folds else rich.iloc[:0]
    full = done.groupby("modelo")["muni_2002"].transform("size") == len(truth) if len(done) else []
    left = sorted(set(done["modelo"]) - set(done[full]["modelo"]))
    if left:
        print("left out, folds missing:", left)
    return pd.concat([quick[quick["version"] == "any"], rich, done[full]], ignore_index=True)


def own_gains(pred: pd.DataFrame) -> list[pd.DataFrame]:
    """Return the gain of history over each richer model without it."""
    out = []
    for m in ["c", "d", "e", "e_lineal"]:
        own = pred[pred["modelo"].isin([m, m + "+h", m + "+shuffled"])]
        if own["modelo"].nunique() > 1:
            out.append(c.gains(own, m).assign(version="any"))
    return out


def tables() -> None:
    """Check fold 1 against the published predictions; write scores and gains over (b) and over (h)."""
    pub = pd.read_csv(PUBLISHED)
    plain_errors.files(c.WORK / "folds", "*_published.csv")
    check_published(pub)
    quick = pd.read_csv(c.WORK / "fast.csv")
    scores, gains = [], []
    for v in c.VERSIONS:
        pred = (finished(quick, pub) if v == "any" else quick[quick["version"] == v])[KEEP]
        scores.append(c.score(pred).assign(version=v))
        gains += [c.gains(pred, base).assign(version=v) for base in ("b", "h")]
        if v == "any":
            gains += own_gains(pred)
    s = pd.concat(scores, ignore_index=True).round({"mae_municipio": 2, "mae_hogar": 2, "pendiente": 2, "cobertura_90": 3})
    g = pd.concat(gains, ignore_index=True).round(2)
    s.to_csv(c.HERE / "scores.csv", index=False)
    g.to_csv(c.HERE / "gains.csv", index=False)
    print(s.to_string(), g.to_string(), sep="\n")


if __name__ == "__main__":
    {"fast": fast, "slow": slow, "tables": tables}[sys.argv[1]]()
