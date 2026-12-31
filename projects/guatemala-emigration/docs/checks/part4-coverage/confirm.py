"""Confirm the real-data fits behind the recommended intervals with the exact program, and give the fit gate its rows.

Usage, from the project root: .venv/bin/python docs/checks/part4-coverage/confirm.py <scratch> <processes>
Fits the Part 4 model and each of its 13 slope models by exact Laplace REML over all cells
(docs/checks/fit-audit/part4.py).
Writes confirmed.csv and replaces this folder's rows in docs/checks/fit-audit/fits.csv.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402 - fitter sets the thread limits before numpy is imported

from concurrent.futures import ProcessPoolExecutor

sys.path[:0] = [str(Path(__file__).parent)]
from fitter import Cells  # noqa: I001 - fitter sets the thread limits before numpy is imported
from run import COLUMNS, NT

import numpy as np
import pandas as pd

sys.path[:0] = [".", "docs/checks/fit-audit"]
from part4 import METHOD, Part4

HERE = Path(__file__).parent
FITS = Path("docs/checks/fit-audit/fits.csv")
SCRIPT = "docs/checks/part4-coverage/fitter.py"
LIMIT = 0.1


def one(job: tuple[str, str]) -> dict[str, object]:
    """Fit one model both ways on the real data."""
    folder, slope = job
    cells = Cells(Path(folder) / "cells.npz")
    names = ["(Intercept)", *cells.names, *COLUMNS]
    base, none = np.full(len(cells.dep), np.log(cells.ev.sum() / cells.py.sum())), np.zeros(len(cells.labels))
    work, fit, _ = cells.fit_pql(cells.ev, np.zeros(NT), base, none, np.array([0.6, 0.8, 0.0]))
    j = names.index("sex2" if slope in ("none", "mujer") else slope)
    start = np.r_[fit.sds[:2], 0.3]
    if slope == "mujer":
        _, fit, _ = cells.fit_pql(cells.ev, np.zeros(NT), base, none, start, slope=1)
    elif slope != "none":
        fit = work.search(start, slope=j)
    exact = Part4(Path(folder), (), slope)
    mine = np.log(fit.sds[: 2 if slope == "none" else 3])
    here = exact.at(mine)["crit"]
    top, at, _ = exact.best([np.log(np.array([0.6, 0.8, 0.3][: len(mine)]))])
    beta, se = exact.table(exact.at(at)["chol"])
    return {
        "slope": slope, "term": names[j], "sds": fit.sds[: len(mine)].tolist(), "exact_sds": np.exp(at).tolist(),
        "score": -here, "exact_score": -max(top, here), "estimate": fit.beta[j], "se": fit.se[j],
        "exact_estimate": beta[j], "exact_se": se[j],
    }  # fmt: skip


def gate_rows(r: dict[str, object], columns: list[str]) -> list[dict[str, str]]:
    """Return one row per variance of a fit, in the columns of fits.csv; stop when either program lacks one."""
    name = f"P4C-{'full' if r['slope'] == 'none' else 'slope-' + str(r['slope'])}"
    parts = ("dep", "muni") if r["slope"] == "none" else ("dep", "muni", "slope")
    mine, exact = np.array(r["sds"], float), np.array(r["exact_sds"], float)
    if not len(mine) == len(exact) == len(parts) or not np.isfinite([*mine, *exact]).all():
        raise ValueError(f"{name}: the model has {len(parts)} variances; the programs give {mine} and {exact}")
    far = float(r["score"]) - float(r["exact_score"])  # type: ignore[arg-type]
    return [
        dict.fromkeys(columns, "")
        | {
            "fit_id": name,
            "doc": "docs/checks/part4-coverage/README.md",
            "script": SCRIPT,
            "tool": "PQL-REML from totals (numpy, numba)",
            "criterion_published": f"{r['score']:.3f}",
            "criterion_best": f"{r['exact_score']:.3f}",
            "variances": str(len(parts)),
            "component": part,
            "sd_published": f"{a:.4f}",
            "sd_checked": f"{b:.4f}",
            "second_method": METHOD,
            "verdict": "ok" if far <= LIMIT else "wrong",
            "note": "the real-data fits behind recommended_intervals.csv; scores by the exact criterion",
        }
        for part, a, b in zip(parts, mine, exact, strict=True)
    ]


def main(folder: str, processes: int) -> None:
    """Fit all, then write both tables."""
    with ProcessPoolExecutor(processes) as pool:
        got = list(pool.map(one, [(folder, s) for s in ("none", "mujer", *COLUMNS)]))
    table = pd.DataFrame(got)
    table["gap_in_se"] = (table["estimate"] - table["exact_estimate"]).abs() / table["exact_se"]
    table.round(5).to_csv(HERE / "confirmed.csv", index=False)
    old = pd.read_csv(FITS, dtype=str, keep_default_na=False)
    rows = [row for r in got for row in gate_rows(r, list(old.columns))]
    kept = old[~old["script"].eq(SCRIPT)]
    pd.concat([kept, pd.DataFrame(rows)]).to_csv(FITS, index=False)
    sys.stdout.write(table.drop(columns=["score", "exact_score"]).round(4).to_string() + "\n")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
