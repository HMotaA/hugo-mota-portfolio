"""Read the refits: whole-comparison deletions, new targets, challengers (RULE.md, tests 1, 3 and 5).

Run from the project root after hier.py and fits.py: .venv/bin/python docs/checks/finding3/refits.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

sys.path.insert(0, "docs/checks/finding3")
import common as c
import fixed
import numpy as np
import pandas as pd
from scipy.optimize import linprog
from scipy.special import expit, logit

import fits
from src import predict_base as pb

LIBRARY = ["a", "b", "d", "e", "e_lineal", "H"]


def quick(target: str, held: tuple[int, ...]) -> dict[str, pd.Series]:
    """Return the predictions of (a) and (b) for the held-out departments."""
    tr, te = fits.frames(target, held)
    return {
        m: pd.Series(f(tr, te)["pred"].to_numpy(), te["muni_2002"]) for m, f in (("a", pb.model_a), ("b", pb.model_b))
    }


def inputs(depts: list[int]) -> list[Path]:
    """Return the files of hier.py, fits.py and fixed.py that this script needs; (c) without two departments is optional."""
    folds = [("main", m, (g,)) for m in ("H", "H0") for g in depts]
    folds += [("main", m, (g, h)) for m in ("d", "e", "e_lineal", "H") for g in depts for h in depts if g < h]
    folds += [(t, m, (g,)) for t in list(fits.TARGETS)[1:] for m in [*c.RICH, "H"] for g in depts]
    return [c.WORK / "measures_full.csv", *(saved(*fold) for fold in folds)]


def saved(target: str, model: str, held: tuple[int, ...]) -> Path:
    """Return where one saved fold is."""
    return c.WORK / "folds" / f"{target}_{model}_{'_'.join(f'{h:02d}' for h in held)}.csv"


def read(target: str, model: str, held: tuple[int, ...]) -> pd.Series | None:
    """Return one saved fold as shares by municipality, or None when it was not run."""
    path = saved(target, model, held)
    return pd.read_csv(path).set_index("muni_2002")["pred"] if path.exists() else None


def pair_table(x: pd.DataFrame, depts: list[int], models: list[str]) -> dict[int, pd.DataFrame]:
    """Return, for each deleted department, the comparison in a world without it (models with every fold only)."""
    base = x[["muni_2002", "departamento", "n", "y", "obs"]]
    worlds = {}
    for gone in depts:
        cols: dict[str, list[pd.Series]] = {m: [] for m in models}
        for other in (d for d in depts if d != gone):
            held = (min(gone, other), max(gone, other))
            plain = quick("main", held)
            for m in models:
                got = plain[m] if m in plain else read("main", m, held)
                if got is not None:
                    cols[m].append(got[got.index.isin(base.loc[base["departamento"] == other, "muni_2002"])])
        w = base[base["departamento"] != gone].set_index("muni_2002")
        for m, parts in cols.items():
            if len(parts) == len(depts) - 1:
                w[m] = pd.concat(parts)
        worlds[gone] = w.reset_index()
    return worlds


def influence(x: pd.DataFrame, worlds: dict[int, pd.DataFrame], w17: np.ndarray, w18: np.ndarray) -> None:
    """Summarise the gains over (b) when a department leaves the training sets as well."""
    models = ["a", "d", "e", "e_lineal", "H"]  # (c) was refitted for two deletions only
    full = {m: c.gain(*c.sums(x, m), w18) for m in models}
    rows = []
    for i, w in enumerate(worlds.values()):
        for m in (m for m in models if m in w):
            s, k = c.sums(w, m)
            rows.append({"model": m, "dept": i, **c.gain(s, k, w17), "smallest": c.smallest_gain(s, k)})
    table = pd.DataFrame(rows)
    table.to_csv(c.WORK / "whole.csv", index=False)
    print(table.groupby("model").size())
    fixed.summary(table, full, "influence_whole.csv")


def target_table(target: str, column: str, depts: list[int]) -> pd.DataFrame:
    """Return the comparison on a new target, for the models with every fold."""
    parts = []
    for g in depts:
        got = quick(target, (g,)) | {m: read(target, m, (g,)) for m in [*c.RICH, "H"]}
        parts += [
            pd.DataFrame({"muni_2002": v.index, "pred": v.to_numpy(), "modelo": m})
            for m, v in got.items()
            if v is not None
        ]
    return c.wide(pd.concat(parts).groupby("modelo").filter(lambda t: len(t) == 266), column)


def targets(w18: np.ndarray, depts: list[int]) -> pd.DataFrame:
    """Compare the five models with (b) on the two new targets, Holm over the ten."""
    rows = []
    for target, column in list(fits.TARGETS.items())[1:]:
        x = target_table(target, column, depts)
        for m in (m for m in [*c.OTHERS, "H"] if m in x):
            s, w = c.sums(x, m)
            rows.append(
                {
                    "target": target,
                    "model": m,
                    "mean_share": 100 * x["obs"].mean(),
                    "error_b": 100 * (x["b"] - x["obs"]).abs().mean(),
                    "error": 100 * (x[m] - x["obs"]).abs().mean(),
                    **c.gain(s, w, w18),
                    "smallest": c.smallest_gain(s, w),
                }
            )
    out = pd.DataFrame(rows)
    main = out["model"] != "H"
    out.loc[main, "holm_10"] = c.holm(out.loc[main, "p"].to_numpy())
    out["stricter_above_0"] = out["jack_lo"] > 0
    shown = out.assign(**{"holm_under_0.05": out["holm_10"] < 0.05})
    shown = shown.drop(columns=["p", "holm_10", "jack_lo", "jack_hi"])
    c.write(shown, "targets.csv", 1)
    return out


def blend(p: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Return the weights (at least 0, adding to 1) of least absolute error: a linear programme."""
    m, k = p.shape
    cost = np.r_[np.zeros(k), np.ones(m)]
    upper = np.block([[p, -np.eye(m)], [-p, -np.eye(m)]])
    fit = linprog(
        cost, A_ub=upper, b_ub=np.r_[y, -y], A_eq=np.r_[np.ones(k), np.zeros(m)][None], b_eq=[1.0], method="highs"
    )
    if not fit.success:
        raise ValueError(f"the blend was not solved: {fit.message}")
    return fit.x[:k]


def super_learner(x: pd.DataFrame, worlds: dict[int, pd.DataFrame]) -> tuple[pd.Series, pd.DataFrame]:
    """Return S's prediction of each department, its weights chosen on the 17 others."""
    out, rows = pd.Series(np.nan, index=x.index), []
    for g, w in worlds.items():
        b = blend(100 * w[LIBRARY].to_numpy(), 100 * w["obs"].to_numpy())
        here = x["departamento"] == g
        out[here] = x.loc[here, LIBRARY].to_numpy() @ b
        rows.append(dict(zip(LIBRARY, b, strict=True)))
    return out, pd.DataFrame(rows)


def challengers(x: pd.DataFrame, worlds: dict[int, pd.DataFrame], w18: np.ndarray) -> pd.DataFrame:
    """Score H, M and S against (b), and H against its control H0."""
    x["M"] = expit(0.5 * logit(x["b"]) + 0.5 * logit(x[c.RICH]).mean(axis=1))
    x["S"], blends = super_learner(x, worlds)
    c.write(blends.agg(["mean", "min", "max"]).T.reset_index(names="model"), "blend_weights.csv", 1)
    rows = []
    for m, base in (("H", "b"), ("M", "b"), ("S", "b"), ("H", "H0"), ("H0", "b")):
        s, w = c.sums(x, m, base)
        g = c.gain(s, w, w18)
        s2, n2 = c.sums(x, m, base, by="n")
        h = c.gain(s2, n2, w18)
        rows.append(
            {
                "model": m,
                "against": base,
                "error": 100 * (x[m] - x["obs"]).abs().mean(),
                **g,
                "smallest": c.smallest_gain(s, w),
                "beats": c.beats(g),
                "households_gain": h["gain"],
                "households_lo": h["jack_lo"],
                "households_hi": h["jack_hi"],
                "bias": 100 * (x[m] - x["obs"]).mean(),
            }
        )
    out = pd.DataFrame(rows)
    out.loc[:2, "holm_3"] = c.holm(out.loc[:2, "p"].to_numpy())
    shown = out.assign(**{"holm_under_0.05": out["holm_3"] < 0.05}).drop(columns=["p", "holm_3"])
    gains = out["gain"].round(2)
    shown = shown.round(1)
    shown.loc[:2, "gain"] = gains[:3]  # the pages quote these with two decimals
    c.write(shown, "challengers.csv", 2)
    return out


def main() -> None:
    """Read every refit and write the tables; add Holm over all 48 tests."""
    w17, w18 = c.weights(17), c.weights(18)
    x = c.wide(pd.read_csv(fixed.PUBLISHED + "predicciones.csv"))
    depts = sorted(int(d) for d in x["departamento"].unique())
    plain_errors.need(*inputs(depts))  # before any table is written
    for m in ("H", "H0"):
        x[m] = x["muni_2002"].map(pd.concat([read("main", m, (g,)) for g in depts]))
    worlds = pair_table(x, depts, ["a", "b", *c.RICH, "H"])
    tried = [c.gain(*c.sums(w, "c"), w17) for w in worlds.values() if "c" in w]
    print("(c) passes in", sum(map(c.beats, tried)), "of", len(tried), "deletions tried")
    influence(x, worlds, w17, w18)
    t = targets(w18, depts)
    ch = challengers(x, worlds, w18)
    me = pd.read_csv(c.WORK / "measures_full.csv")  # p-values as computed, not as printed
    every = pd.concat(
        [
            me[["measure", "model", "p"]].rename(columns={"measure": "test"}),
            t.loc[t["model"] != "H", ["target", "model", "p"]].rename(columns={"target": "test"}),
            ch.loc[:2, ["model", "p"]].assign(test="challenger"),
        ],
        ignore_index=True,
    )
    every["holm_all"] = c.holm(every["p"].to_numpy())
    every["holm_under_0.05"] = every.pop("holm_all") < 0.05
    c.write(every.sort_values("p").head(8).drop(columns="p"), "holm_all.csv")
    print(len(every), "tests")


if __name__ == "__main__":
    main()
