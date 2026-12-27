"""Each theme's own prediction gain (RULE.md): added to a base, or dropped from all themes together.

Run from the project root, in this order:
  .venv/bin/python docs/checks/theme-gains/gains.py plant      (invented outcomes only)
  .venv/bin/python docs/checks/theme-gains/gains.py real       (gives the published (b) back first, or stops)
  .venv/bin/python docs/checks/theme-gains/gains.py shuffle    (themes shuffled among municipalities)
Only scores and gains are written: never a municipality's or a department's value.
"""

import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.update(dict.fromkeys(["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                                 "VECLIB_MAXIMUM_THREADS"], "1"))
import numpy as np
import pandas as pd
import statsmodels.api as sm

sys.path.insert(0, ".")
from src import compare as cp
from src import mde
from src import predict_base as pb
from src.themes import apply_pc1, fit_pc1, load_config, theme_shares

HERE = Path("docs/checks/theme-gains")
B_ERROR = 3.447077  # docs/results-prediction.md, Checks
HIST = "hist"
BASE = {"b": [pb.EARLIER], "h": [HIST]}
THEMES = {"Services": ["Services"], "Housing": ["Housing"], "Education": ["Education"], "Farm": ["Farm"],
          "Labour": ["Labour"], "Age": ["Age"], "Urban": ["Urban__urbana"],
          "Identity": ["Identity__maya", "Identity__idioma_maya"],
          "Geography": ["dist_frontera_mx_km", "dist_capital_km"]}
EARLIER = {"Earlier": [pb.EARLIER]}
SEED = [20261208, 2606]  # apart from the study's streams
N_SHUFFLE, N_PLANT, WORKERS = 100, 20, 2


def load() -> tuple[pd.DataFrame, dict[str, pd.DataFrame], dict]:
    """Return ids, counts and plain inputs; the shares of each PC1 theme; and the theme configuration."""
    data = pd.read_csv("data/derived/dataset_dev.csv")
    geo = pd.read_csv("data/derived/geo_2002.csv").set_index("muni_2002")
    config = load_config(Path("config/themes.json"))
    x = data[["muni_2002", "departamento", pb.EARLIER]].copy()
    x["y"], x["n"] = data["hogares_emig_2008_2018"], data["hogares"]
    for col in THEMES["Geography"]:
        x[col] = data["muni_2002"].map(geo[col])
    for theme in ("Urban", "Identity"):
        for name, s in theme_shares(data, config[theme]).items():
            x[f"{theme}__{name}"] = s
    # households whose every listed departure is dated 2002-2007: "someone left" minus the study's upper bound
    x[HIST] = pb.emp_logit(data["hogares_pei1"] - data["hogares_emig_cota_sup"], data["hogares"])
    shares = {t: theme_shares(data, s) for t, s in config.items() if s["method"] == "pc1"}
    return x, shares, config


def fold_inputs(x: pd.DataFrame, shares: dict[str, pd.DataFrame], config: dict, dept: int) -> pd.DataFrame:
    """Return x with the six indices fitted on the training departments only."""
    train = x["departamento"] != dept
    new = {t: apply_pc1(s, fit_pc1(s[train], config[t]["anchor"])) for t, s in shares.items()}
    return x.assign(**new)


def glm(tr: pd.DataFrame, te: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Return (b)'s binomial GLM and interval (`src/predict_base.py`) with other inputs, z-scored on training rows."""
    a, b = pb.standardise(tr, te, cols)
    a, b = sm.add_constant(a, has_constant="add"), sm.add_constant(b, has_constant="add")
    fit = sm.GLM(np.column_stack([tr["y"], tr["n"] - tr["y"]]), a, family=sm.families.Binomial()).fit()
    if not fit.converged:
        raise ValueError("a fit did not converge")
    sd = float(np.std(pb.emp_logit(tr["y"], tr["n"]) - a @ fit.params, ddof=1))
    return pb.interval(b @ fit.params, sd)


def predict(x: pd.DataFrame, shares: dict, config: dict, models: dict[str, list[str]]) -> pd.DataFrame:
    """Return the held-out predictions of each model over the 18 departments, in the study's long form."""
    rows = []
    for d in sorted(x["departamento"].unique()):
        f = fold_inputs(x, shares, config, d)
        tr, te = f[f["departamento"] != d], f[f["departamento"] == d]
        rows += [glm(tr, te, cols).assign(modelo=m, departamento=d, muni_2002=te["muni_2002"].to_numpy(),
                                          y=te["y"].to_numpy(), n=te["n"].to_numpy()) for m, cols in models.items()]
    return pd.concat(rows, ignore_index=True)


def draws(dept: np.ndarray) -> list[np.ndarray]:
    """Return the study's own 2,000 resamples of whole departments (`src/compare.py`, same seed stream)."""
    names = np.array(sorted(set(dept)))
    groups = {d: np.flatnonzero(dept == d) for d in names}
    rng = np.random.default_rng(np.random.SeedSequence(pb.SEED).spawn(2)[1])
    return [np.concatenate([groups[d] for d in rng.choice(names, len(names), replace=True)])
            for _ in range(cp.N_BOOT)]


def paired(pred: pd.DataFrame, pairs: list[tuple[str, str]]) -> pd.DataFrame:
    """For each (base, model): the error of base minus that of model, the paired interval and a two-sided p."""
    err = pred.assign(e=(100 * (pred["pred"] - pred["y"] / pred["n"])).abs())
    wide = err.pivot_table(index=["departamento", "muni_2002"], columns="modelo", values="e").reset_index()
    picks = draws(wide["departamento"].to_numpy())
    rows = []
    for base, model in pairs:
        diff = (wide[base] - wide[model]).to_numpy()
        boot = np.array([diff[i].mean() for i in picks])
        lo, hi = np.quantile(boot, [0.025, 0.975])
        p = min(1.0, 2 * (1 + min((boot <= 0).sum(), (boot >= 0).sum())) / (len(boot) + 1))
        rows.append({"base": base, "model": model, "gain": diff.mean(), "lo": lo, "hi": hi, "p": p,
                     "rule": bool(diff.mean() >= cp.THRESHOLD and lo > 0)})
    return pd.DataFrame(rows)


def holm(p: pd.Series) -> pd.Series:
    """Return Holm-adjusted p-values."""
    order = p.sort_values().index
    steps = p[order] * np.arange(len(p), 0, -1)
    return steps.cummax().clip(upper=1.0).reindex(p.index)


def detectable(pred: pd.DataFrame, pairs: list[tuple[str, str]]) -> list[float]:
    """Return the gain the rule finds 4 times in 5 (`src/mde.py`), per pair."""
    parts = {}
    for i, (base, model) in enumerate(pairs):
        two = pred[pred["modelo"].isin([base, model])]
        parts[str(i)] = mde.dept_sums(two.assign(modelo=np.where(two["modelo"] == base, "b", "m")), "m")[:2]
    res = mde.thresholds(parts, pb.SEED, mde.N_SIM)
    return [mde.mde(res[str(i)][0]) for i in range(len(pairs))]


def model_sets() -> tuple[dict[str, list[str]], list[tuple[str, str, str]]]:
    """Return every model's inputs and the comparisons (table, base, model)."""
    every = [c for cols in THEMES.values() for c in cols]
    models = {"b": BASE["b"], "h": BASE["h"], "b+all": BASE["b"] + every, "h+all": BASE["h"] + BASE["b"] + every}
    pairs = []
    for t, cols in THEMES.items():
        models[f"b+{t}"] = BASE["b"] + cols
        pairs.append(("add", "b", f"b+{t}"))
    pairs.append(("add", "b", "b+all"))
    for t, cols in {**THEMES, **EARLIER}.items():
        models[f"all-{t}"] = [c for c in models["b+all"] if c not in cols]
        pairs.append(("drop", f"all-{t}", "b+all"))
    for t, cols in {**THEMES, **EARLIER}.items():
        models[f"h+{t}"] = BASE["h"] + cols
        pairs.append(("history", "h", f"h+{t}"))
    pairs.append(("history", "h", "h+all"))
    return models, pairs


def score(pred: pd.DataFrame) -> pd.DataFrame:
    """Return the study's own scores for the models in the table."""
    old, cp.MODELS = cp.MODELS, list(dict.fromkeys(pred["modelo"]))
    try:
        return cp.scores(pred)
    finally:
        cp.MODELS = old


def check(x: pd.DataFrame, shares: dict, config: dict, pred: pd.DataFrame) -> None:
    """Stop unless (b), its error, the fold inputs and the interval code are the study's own, and folds do not leak."""
    pub = pd.read_csv("reports/prediccion/predicciones.csv")
    pub = pub[pub["modelo"] == "b"].set_index("muni_2002")["pred"]
    b = pred[pred["modelo"] == "b"]
    worst = float((b.set_index("muni_2002")["pred"] - pub).abs().max())
    err = float((100 * (b["pred"] - b["y"] / b["n"])).abs().mean())
    print(f"published (b): largest difference {worst:.1e} over {len(pub)} rows, error {err:.6f}")
    if len(pub) != len(b) or not worst <= 1e-9 or round(err, 6) != B_ERROR:
        raise ValueError("the published (b) does not come back")
    data, geo = pd.read_csv("data/derived/dataset_dev.csv"), pd.read_csv("data/derived/geo_2002.csv")
    gap = 0.0
    for d in sorted(x["departamento"].unique()):
        mine = fold_inputs(x, shares, config, d).set_index("muni_2002")
        for part in pb.fold_frames(data, geo, config, d):
            part = part.set_index("muni_2002")
            gap = max(gap, float((mine.loc[part.index, pb.INPUTS] - part[pb.INPUTS]).abs().max().max()))
    print(f"inputs in the 18 folds: largest difference from src/predict_base.py {gap:.1e}")
    if not gap <= 1e-9:
        raise ValueError("the fold inputs differ")
    two = pred[pred["modelo"].isin(["b", "b+all"])]
    old, cp.MODELS = cp.MODELS, ["b", "b+all"]
    own = cp.compare(two, pb.SEED).iloc[0]
    cp.MODELS = old
    mine = paired(two, [("b", "b+all")]).iloc[0]
    if not np.allclose([own["mejora_vs_b"], own["ic_inf"], own["ic_sup"]], [mine["gain"], mine["lo"], mine["hi"]]):
        raise ValueError("the paired interval is not the study's")
    d = x["departamento"].iloc[0]
    broken = x.assign(y=x["y"].where(x["departamento"] != d, x["n"] // 2))
    name = {"b+all": model_sets()[0]["b+all"]}
    again = predict(broken, shares, config, name)
    same = np.allclose(again.loc[again["departamento"] == d, "pred"],
                       pred.loc[(pred["modelo"] == "b+all") & (pred["departamento"] == d), "pred"], atol=1e-12)
    print(f"a held-out department's outcome does not reach its own prediction: {same}")
    if not same:
        raise ValueError("leak")


def real() -> None:
    """Write scores.csv and gains.csv."""
    x, shares, config = load()
    models, pairs = model_sets()
    pred = predict(x, shares, config, models)
    check(x, shares, config, pred)
    two = [(b, m) for _, b, m in pairs]
    out = paired(pred, two)
    out.insert(0, "table", [t for t, _, _ in pairs])
    out["holm_table"] = out.groupby("table")["p"].transform(holm)
    out["holm_all"] = holm(out["p"])
    out["mde"] = detectable(pred, two)
    out["detected"] = out["rule"] & (out["holm_table"] < 0.05)
    s = score(pred).round({"mae_municipio": 2, "mae_hogar": 2, "pendiente": 2, "cobertura_90": 3})
    s.to_csv(HERE / "scores.csv", index=False)
    out.round({"gain": 2, "lo": 2, "hi": 2, "mde": 2, "p": 4, "holm_table": 4, "holm_all": 4}).to_csv(
        HERE / "gains.csv", index=False)
    print(s.to_string(), out.round(3).to_string(), sep="\n")


def shuffle_job(i: int) -> pd.DataFrame:
    """Shuffle every theme among the 266 municipalities (its own order each) and score it on both bases."""
    x, shares, config = load()
    rng = np.random.default_rng(np.random.SeedSequence([*SEED, 1, i]))
    moved = {t: s.iloc[rng.permutation(len(s))].set_axis(s.index) for t, s in shares.items()}
    for cols in list(THEMES.values())[6:]:
        x[cols] = x[cols].to_numpy()[rng.permutation(len(x))]
    models, pairs = model_sets()
    pairs = [(b, m) for t, b, m in pairs if t != "drop" and not m.endswith(("all", "Earlier"))]
    keep = {m: models[m] for pair in pairs for m in pair}
    return paired(predict(x, moved, config, keep), pairs).assign(run=i)


def shuffle() -> None:
    """Write shuffle.csv: how often a shuffled theme passes the rule, and what it gains."""
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        out = pd.concat(pool.map(shuffle_job, range(N_SHUFFLE)), ignore_index=True)
    s = out.groupby(["base", "model"], sort=False).agg(
        runs=("gain", "size"), mean_gain=("gain", "mean"), p97_5=("gain", lambda g: g.quantile(0.975)),
        passes_rule=("rule", "mean")).reset_index()
    s.round(3).to_csv(HERE / "shuffle.csv", index=False)
    print(s.round(3).to_string())
    print("pass:", bool((s["passes_rule"] <= 0.05).all() and (s["mean_gain"] <= 0.05).all()))


def plant_job(job: tuple[str, float, int]) -> pd.DataFrame:
    """Invent an outcome from the 2002 inputs with a planted effect of one theme; score adding and dropping it."""
    theme, beta, i = job
    x, shares, config = load()
    rng = np.random.default_rng(np.random.SeedSequence([*SEED, 2, list(THEMES).index(theme), int(10 * beta), i]))
    full = fold_inputs(x, shares, config, -1)
    z = full[[pb.EARLIER, THEMES[theme][0]]].apply(lambda c: (c - c.mean()) / c.std(ddof=0))
    dept = x["departamento"].map({d: rng.normal(0, 0.3) for d in sorted(x["departamento"].unique())})
    eta = -3.4 + 0.5 * z.iloc[:, 0] + beta * z.iloc[:, 1] + dept + rng.normal(0, 0.4, len(x))
    x["y"] = rng.binomial(x["n"], 1 / (1 + np.exp(-eta)))
    models, _ = model_sets()
    pairs = [("b", f"b+{theme}"), (f"all-{theme}", "b+all")]
    keep = {m: models[m] for pair in pairs for m in pair}
    return paired(predict(x, shares, config, keep), pairs).assign(theme=theme, beta=beta, run=i, how=["add", "drop"])


def plant() -> None:
    """Write plant.csv: how often a planted theme, and a theme with no effect, passes the rule."""
    jobs = [(t, beta, i) for t in THEMES for beta in (0.0, 0.5, 1.0) for i in range(N_PLANT)]
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        out = pd.concat(pool.map(plant_job, jobs, chunksize=4), ignore_index=True)
    s = out.groupby(["how", "beta", "theme"], sort=False).agg(
        runs=("gain", "size"), mean_gain=("gain", "mean"), passes_rule=("rule", "mean")).reset_index()
    s.round(3).to_csv(HERE / "plant.csv", index=False)
    print(s.round(3).to_string())
    add, none = s[(s["how"] == "add") & (s["beta"] == 1)], out[out["beta"] == 0]
    print("found when planted:", bool((add["passes_rule"] >= 0.8).all()), "| share of no-effect themes that pass:",
          round(float(none["rule"].mean()), 3))


if __name__ == "__main__":
    {"plant": plant, "real": real, "shuffle": shuffle}[sys.argv[1]]()
