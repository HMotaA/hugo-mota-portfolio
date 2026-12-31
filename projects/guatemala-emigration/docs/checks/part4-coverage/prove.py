"""Is the fast fitter right? Compare it with the exact fits of docs/checks/fit-audit/part4.py.

Usage, from the project root: .venv/bin/python docs/checks/part4-coverage/prove.py <scratch> <exact fits> <simulated>
<exact fits>: the folder with P4-full.json, P4-fold-*.json and P4-slope-*.json (real data, exact Laplace REML).
<simulated>: how many datasets of arms a and c_two to fit again with the exact program. Writes proof.csv.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402 - fitter sets the thread limits before numpy is imported

import json

sys.path[:0] = [str(Path(__file__).parent)]
from fitter import Array, Cells  # noqa: I001 - fitter sets the thread limits before numpy is imported
from run import ARMS, COLUMNS, CONDITIONS, NT, SHOWN, analyse, simulate

import numpy as np
import pandas as pd

sys.path[:0] = [".", "docs/checks/fit-audit"]
from part4 import Part4

HERE = Path(__file__).parent
NAMED = {"mujer": "sex2"}


def line(what: str, term: str, fast: tuple[float, float], exact: tuple[float, float]) -> dict[str, object]:
    """Return one comparison: the gap in standard errors and the ratio of the errors."""
    return {
        "what": what, "term": term, "fast": round(fast[0], 5), "exact": round(exact[0], 5),
        "gap_in_se": round(abs(fast[0] - exact[0]) / exact[1], 4), "se_ratio": round(fast[1] / exact[1], 4),
    }  # fmt: skip


def real(cells: Cells, names: list[str], folder: Path) -> list[dict[str, object]]:
    """Compare on the real data: the model, the jackknife errors and the four slopes."""

    def exact(name: str) -> tuple[Array, Array]:
        return tuple(map(np.array, json.loads((folder / f"P4-{name}.json").read_text(encoding="utf-8"))["best"]))

    base = np.full(len(cells.dep), np.log(cells.ev.sum() / cells.py.sum()))
    got = analyse(cells, cells.ev, (np.zeros(NT), base, np.zeros(len(cells.labels))))
    b, se = exact("full")
    rest = np.stack([exact(f"fold-{d:02d}")[0] for d in cells.labels])
    k = len(rest)
    jack = np.sqrt((k - 1) / k * ((rest - b) ** 2).sum(axis=0))
    out = []
    for j in SHOWN:
        out.append(line("real data, model", names[j], (got["beta"][j], got["se"][j]), (b[j], se[j])))
        out.append(line("real data, departments left out", names[j], (got["beta"][j], got["jack"][j]), (b[j], jack[j])))
    for s in ("mujer", "Education", "Farm", "Urban__urbana"):
        j = names.index(NAMED.get(s, s))
        i = list(SHOWN).index(j)
        eb, es = exact(f"slope-{s}")
        out.append(line("real data, slope may differ", names[j], tuple(got["slope"][i, :2]), (eb[j], es[j])))
    return out


def made_up(cells: Cells, names: list[str], scratch: Path, number: int) -> list[dict[str, object]]:
    """Compare on simulated datasets, outside the numbers that the arms use."""
    out = []
    for arm in ("a", "c_two"):
        for i in range(90000, 90000 + number):
            ev, at = simulate(cells, names, ARMS[arm], i)
            got = analyse(cells, ev, at)
            for slope in ("none", "Education", "mujer"):
                m = Part4(scratch, (), slope)
                m.ev = ev
                _, best, _ = m.best([np.log(np.array([0.6, 0.8, 0.3][: 2 if slope == "none" else 3]))])
                eb, es = m.table(m.at(best)["chol"])
                tag = f"simulated, arm {arm}, dataset {i}"
                if slope == "none":
                    pairs = [(j, (got["beta"][j], got["se"][j])) for j in SHOWN]
                else:
                    j = names.index(NAMED.get(slope, slope))
                    pairs = [(j, tuple(got["slope"][list(SHOWN).index(j), :2]))]
                    tag += ", slope may differ"
                out += [line(tag, names[j], f, (eb[j], es[j])) for j, f in pairs]
    return out


if __name__ == "__main__":
    where = Path(sys.argv[1])
    design = Cells(where / "cells.npz")
    labels = ["(Intercept)", *design.names, *COLUMNS]
    if len(CONDITIONS) != len(COLUMNS):
        raise ValueError("columns out of order")
    table = pd.DataFrame(real(design, labels, Path(sys.argv[2])) + made_up(design, labels, where, int(sys.argv[3])))
    table.to_csv(HERE / "proof.csv", index=False)
    group = table["what"].str.replace(r", dataset \d+", "", regex=True)
    sys.stdout.write(table.groupby(group).agg({"gap_in_se": "max", "se_ratio": ["min", "max"]}).to_string() + "\n")
