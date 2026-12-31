"""Look closer at the deletions that change a verdict, without naming a department (computed after refits.py).

Run from the project root: .venv/bin/python docs/checks/finding3/lone.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

sys.path.insert(0, "docs/checks/finding3")
import common as c
import fixed
import pandas as pd
import refits

from src import compare
from src.predict_base import SEED


def main() -> None:
    """Write the deletions that create a verdict and score two of them again with the study's own code."""
    out = pd.read_csv(c.WORK / "whole.csv")
    x = c.wide(pd.read_csv(fixed.PUBLISHED + "predicciones.csv"))
    depts = sorted(int(d) for d in x["departamento"].unique())
    out["beats"] = (out["gain"] >= c.BAR) & (out["lo"] > 0)
    out["quartile_1"], out["middle"], out["quartile_3"] = (
        out.groupby("model")["gain"].transform("quantile", q) for q in (0.25, 0.5, 0.75)
    )
    hit = out[out["beats"]].copy()
    names = {d: f"department {i + 1}" for i, d in enumerate(hit["dept"].unique())}  # an order of appearance, not a code
    shown = hit.assign(without=hit["dept"].map(names)).drop(columns=["dept", "beats", "p"]).round(1)
    boosting = hit["model"] == "d"  # the pages quote this gain with two decimals
    shown.loc[boosting, "gain"] = hit.loc[boosting, "gain"].round(2)
    c.write(shown, "lone_department.csv", 2)
    worlds = refits.pair_table(x, depts, ["b", "d", "e"])
    for m in ("d", "e"):
        gone = depts[int(hit.loc[hit["model"] == m, "dept"].iloc[0])]
        w = worlds[gone]
        long = pd.concat([w[["departamento", "muni_2002", "y", "n"]].assign(modelo=k, pred=w[k]) for k in ("b", m)])
        compare.MODELS = ["b", m]
        print(m, "by src/compare.py:", compare.compare(long, SEED).round(3).to_dict("records"), flush=True)


if __name__ == "__main__":
    main()
