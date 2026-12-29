"""Shared pieces of the municipal-history check: the three versions, the fold frames and the comparison."""

import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

sys.path.insert(0, ".")
from src import compare as cp
from src import mde
from src import predict_base as pb
from src.themes import load_config

HERE = Path("docs/checks/municipal-history")
WORK = Path.home() / "gtm-work" / "municipal-history"
HIST, PCT, DEPT = "hist", "hist_pct", "hist_dept"
VERSIONS = ["any", "one", "w09"]
SEED = [20261208, 2002]  # apart from the study's streams


def use_private_temp() -> None:
    """Send every temporary file (they hold municipal values) to the private folder."""
    (WORK / "tmp").mkdir(parents=True, exist_ok=True)
    tempfile.tempdir = str(WORK / "tmp")


def inputs() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Return the study's development table, the distances and the theme configuration."""
    return (pd.read_csv("data/derived/dataset_dev.csv"), pd.read_csv("data/derived/geo_2002.csv"),
            load_config(Path("config/themes.json")))


def counts(version: str) -> pd.DataFrame:
    """Return muni_2002, departamento, k (history), y (outcome) and n (base) for one version."""
    t = pd.read_csv(WORK / "municipal_history.csv")
    both = t["both_periods"] if version == "one" else 0
    late = t["late09"] if version == "w09" else t["late"]
    return pd.DataFrame({"muni_2002": t["muni_2002"], "departamento": t["departamento"], "k": t["early"] - both,
                         "y": late - both, "n": t["n"] - both})


def with_history(c: pd.DataFrame) -> pd.DataFrame:
    """Add the history as a logit, as a percentage, and as the department's pooled logit."""
    d = c.groupby("departamento")[["k", "n"]].transform("sum")
    return c.assign(**{HIST: pb.emp_logit(c["k"], c["n"]), PCT: 100 * c["k"] / c["n"],
                       DEPT: pb.emp_logit(d["k"], d["n"])})


def shuffle(x: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Return the data with history shuffled among each department's municipalities."""
    out = x.copy()
    out[HIST] = x.groupby("departamento")[HIST].transform(lambda s: rng.permutation(s.to_numpy()))
    return out


def glm(tr: pd.DataFrame, te: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Return (b)'s binomial GLM and interval with other inputs."""
    xtr = sm.add_constant(tr[cols].to_numpy(), has_constant="add")
    xte = sm.add_constant(te[cols].to_numpy(), has_constant="add")
    fit = sm.GLM(np.column_stack([tr["y"], tr["n"] - tr["y"]]), xtr, family=sm.families.Binomial()).fit()
    sd = float(np.std(pb.emp_logit(tr["y"], tr["n"]) - xtr @ fit.params, ddof=1))
    return pb.interval(xte @ fit.params, sd)


def fold_glms(x: pd.DataFrame, models: dict[str, list[str]]) -> pd.DataFrame:
    """Return the held-out predictions of each GLM over the 18 departments, in the study's long form."""
    rows = []
    for g in sorted(x["departamento"].unique()):
        tr, te = x[x["departamento"] != g], x[x["departamento"] == g]
        rows += [glm(tr, te, cols).assign(modelo=m, departamento=g, muni_2002=te["muni_2002"].to_numpy(),
                                          y=te["y"].to_numpy(), n=te["n"].to_numpy()) for m, cols in models.items()]
    return pd.concat(rows, ignore_index=True)


def score(pred: pd.DataFrame) -> pd.DataFrame:
    """Return the study's own scores for whatever models are in the table."""
    old, cp.MODELS = cp.MODELS, list(dict.fromkeys(pred["modelo"]))
    try:
        return cp.scores(pred)
    finally:
        cp.MODELS = old


def gains(pred: pd.DataFrame, base: str, power: bool = True) -> pd.DataFrame:
    """Return the study's own comparison with `base` in the place of (b)."""
    names = {m: ("b" if m == base else "_b" if m == "b" else m) for m in dict.fromkeys(pred["modelo"])}
    p = pred.assign(modelo=pred["modelo"].map(names))
    old, cp.MODELS = cp.MODELS, list(names.values())
    try:
        out = cp.compare(p, pb.SEED).rename(columns={"mejora_vs_b": "gain", "ic_inf": "lo", "ic_sup": "hi",
                                                     "supera_b": "beats"})
    finally:
        cp.MODELS = old
    if power:
        parts = {m: mde.dept_sums(p, m)[:2] for m in out["modelo"]}
        res = mde.thresholds(parts, pb.SEED, mde.N_SIM)
        out["mde"] = [mde.mde(res[m][0]) for m in out["modelo"]]
    back = {v: k for k, v in names.items()}
    return out.assign(modelo=out["modelo"].map(back)).assign(base=base)
