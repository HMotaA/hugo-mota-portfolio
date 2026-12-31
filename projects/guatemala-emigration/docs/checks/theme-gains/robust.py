"""Whether the gains hang on single departments (computed after the gains, not in RULE.md).

Run from the project root: .venv/bin/python docs/checks/theme-gains/robust.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import numpy as np
import pandas as pd

sys.path.insert(0, "docs/checks/theme-gains")
import gains as g


def main() -> None:
    """Write robust.csv: each gain when a department's errors are left out, and the share of departments that gain."""
    x, shares, config = g.load()
    models, pairs = g.model_sets()
    pred = g.predict(x, shares, config, models)
    err = pred.assign(e=(100 * (pred["pred"] - pred["y"] / pred["n"])).abs())
    wide = err.pivot_table(index=["departamento", "muni_2002"], columns="modelo", values="e").reset_index()
    dept = wide["departamento"].to_numpy()
    rows = []
    for table, base, model in pairs:
        diff = (wide[base] - wide[model]).to_numpy()
        by = pd.Series(diff).groupby(dept).agg(["sum", "mean", "size"])
        without = (diff.sum() - by["sum"]) / (len(diff) - by["size"])
        top = by["sum"].nlargest(2).index
        rows.append({"table": table, "base": base, "model": model, "gain": diff.mean(),
                     "without_one_min": without.min(), "without_one_max": without.max(),
                     "without_top_two": diff[~np.isin(dept, top)].mean(),
                     "departments_that_gain": int((by["mean"] > 0).sum())})
    out = pd.DataFrame(rows).round(2)
    out.to_csv(g.HERE / "robust.csv", index=False)
    print(out.to_string())


if __name__ == "__main__":
    main()
