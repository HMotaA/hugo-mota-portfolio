"""First-component loadings of the six theme indices, on all development municipalities and in the 18 folds.

Uses 2002 inputs only: no outcome is read. Run from the project root:
  .venv/bin/python docs/checks/theme-gains/loadings.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import numpy as np
import pandas as pd

sys.path.insert(0, ".")
from src.themes import apply_pc1, fit_pc1, load_config, theme_shares

HERE = Path("docs/checks/theme-gains")


def theme_tables(theme: str, spec: dict, data: pd.DataFrame) -> tuple[list[dict], dict]:
    """Return one theme's row per variable and its row of explained variance."""
    shares = theme_shares(data, spec)
    full = fit_pc1(shares, spec["anchor"])
    score = apply_pc1(shares, full)
    depts = sorted(data["departamento"].unique())
    folds = [fit_pc1(shares[data["departamento"] != d], spec["anchor"]) for d in depts]
    load = pd.DataFrame([f["loadings"] for f in folds])
    # the index of each fold, on all municipalities, against the full index
    same = [np.corrcoef(apply_pc1(shares, f), score)[0, 1] for f in folds]
    # the same component by another path: eigenvectors of the correlation matrix
    values, vectors = np.linalg.eigh(np.corrcoef(shares.to_numpy().T))
    other = vectors[:, -1] * np.sign(vectors[list(shares.columns).index(spec["anchor"]), -1])
    if not (np.allclose(other, full["loadings"]) and np.isclose(values[-1] / len(values), full["explained"])):
        raise ValueError(f"{theme}: the two computations of the component differ")
    rows = [{"theme": theme, "variable": v, "anchor": v == spec["anchor"], "loading": full["loadings"][v],
             "weight_pct": 100 * full["loadings"][v] ** 2,
             "corr_with_index": np.corrcoef(shares[v], score)[0, 1],
             "fold_min": load[v].min(), "fold_max": load[v].max(),
             "sign_changes": int((np.sign(load[v]) != np.sign(full["loadings"][v])).sum())} for v in shares.columns]
    return rows, {"theme": theme, "variables": shares.shape[1], "explained_pct": 100 * full["explained"],
                  "explained_fold_min": 100 * min(f["explained"] for f in folds),
                  "explained_fold_max": 100 * max(f["explained"] for f in folds),
                  "second_component_pct": 100 * values[-2] / len(values),
                  "lowest_corr_fold_index": min(same)}


def main() -> None:
    """Write loadings.csv (one row per variable) and explained.csv (one row per index)."""
    config = {t: s for t, s in load_config(Path("config/themes.json")).items() if s["method"] == "pc1"}
    need = {c for s in config.values() for v in s["shares"].values() for c in [*v["num"], v["den"]]}
    data = pd.read_csv("data/derived/dataset_dev.csv", usecols=["departamento", *sorted(need)])
    tables = [theme_tables(theme, spec, data) for theme, spec in config.items()]
    rows, tops = [r for own, _ in tables for r in own], [top for _, top in tables]
    out, top = pd.DataFrame(rows).round(3), pd.DataFrame(tops).round(3)
    out["weight_pct"] = out["weight_pct"].round(1)
    out.to_csv(HERE / "loadings.csv", index=False)
    top.to_csv(HERE / "explained.csv", index=False)
    print(out.to_string(), top.to_string(), sep="\n\n")


if __name__ == "__main__":
    main()
