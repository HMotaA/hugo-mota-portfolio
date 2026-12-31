"""Give the real data's estimate with each interval that RULE.md compares, and Holm over the 12 conditions.

Usage, from the project root: .venv/bin/python docs/checks/part4-coverage/apply.py <scratch>. Writes real_intervals.csv.
`between_departments` is the share of a condition's variance over the municipalities that lies between departments.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402 - fitter sets the thread limits before numpy is imported


sys.path[:0] = [str(Path(__file__).parent)]
from fitter import Cells  # noqa: I001 - fitter sets the thread limits before numpy is imported
from run import COLUMNS, NT, SHOWN, analyse, holm, intervals

import numpy as np
import pandas as pd

HERE = Path(__file__).parent


def main(folder: Path) -> None:
    """Fit the real departures as the simulated ones are fitted, and write one row per term and interval."""
    cells = Cells(folder / "cells.npz")
    names = ["(Intercept)", *cells.names, *COLUMNS]
    start = np.full(len(cells.dep), np.log(cells.ev.sum() / cells.py.sum()))
    got = analyse(cells, cells.ev, (np.zeros(NT), start, np.zeros(len(cells.labels))))
    inside = cells.x - np.stack([cells.x[cells.dep == d].mean(axis=0) for d in range(len(cells.labels))])[cells.dep]
    between = np.r_[np.nan, 1 - inside.var(axis=0) / cells.x.var(axis=0)]
    rows = []
    for kind, (b, se, p_of, times) in intervals({k: v[None] for k, v in got.items()}).items():
        p = p_of(b / se)[0]
        adjusted = np.r_[np.nan, holm(p[None, 1:])[0]]
        for i, j in enumerate(SHOWN):
            low, mid, high = np.exp(b[0, i] + np.array([-1, 0, 1]) * times * se[0, i])
            rows.append(
                {
                    "term": names[j],
                    "between_departments": round(between[i], 3),
                    "slope_sd": round(got["slope"][i, 2], 3),
                    "interval": kind,
                    "estimate": round(b[0, i], 4),
                    "se": round(se[0, i], 4),
                    "odds_ratio": round(mid, 3),
                    "low": round(low, 3),
                    "high": round(high, 3),
                    "p": round(p[i], 5),
                    "holm": round(adjusted[i], 5),
                }
            )
    pd.DataFrame(rows).to_csv(HERE / "real_intervals.csv", index=False)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
