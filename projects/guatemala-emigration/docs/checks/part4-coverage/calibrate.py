"""Find simulation settings whose fits look like the real fit. It looks at estimated SDs only, never at an interval.

Usage, from the project root: .venv/bin/python docs/checks/part4-coverage/calibrate.py <scratch> <datasets> <processes>
Writes calibration.csv: for each setting, the median estimate of each SD, beside the real one, and how often a simulated
estimate is at least as large as the real one (near 0 or 1 means that the setting does not look like the data).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402 - fitter sets the thread limits before numpy is imported

from concurrent.futures import ProcessPoolExecutor

sys.path[:0] = [str(Path(__file__).parent)]
from fitter import Array, Cells  # noqa: I001 - fitter sets the thread limits before numpy is imported
from run import ARMS, COLUMNS, NT, Arm, analyse, simulate

import numpy as np
import pandas as pd

HERE = Path(__file__).parent


def setting(code: int, dep: float, muni: float, **slopes: float) -> Arm:
    """Return an arm with these slope SDs."""
    return Arm(code, dep=dep, muni=muni, slopes=tuple(slopes.items()))


TRIED = {
    "a": ARMS["a"],
    "c": ARMS["c"],
    "1": setting(101, 0.50, 0.65, sex2=0.56, Education=0.45, Farm=0.15, Urban__urbana=0.15, Identity__maya=0.45),
    "2": setting(102, 0.45, 0.70, sex2=0.56, Education=0.35, Identity__maya=0.50),
    "3": setting(103, 0.45, 0.65, sex2=0.56, Education=0.45, Identity__maya=0.60),
    "4": setting(104, 0.45, 0.68, sex2=0.56, Education=0.35, Farm=0.10, Urban__urbana=0.10, Identity__idioma_maya=0.60),
}


def spreads(job: tuple[str, str, int, int]) -> Array:
    """Return the estimated SDs (department, municipality, 13 slopes) of some datasets of one setting."""
    folder, name, first, count = job
    cells = Cells(Path(folder) / "cells.npz")
    names = ["(Intercept)", *cells.names, *COLUMNS]
    out = []
    for i in range(first, first + count):
        r = analyse(cells, *simulate(cells, names, TRIED[name], i))
        out.append(np.r_[r["sds"], r["slope"][:, 2]])
    return np.array(out)


def main(folder: str, datasets: int, processes: int) -> None:
    """Fit the settings, on dataset numbers that no arm uses, and write the comparison."""
    cells = Cells(Path(folder) / "cells.npz")
    start = np.full(len(cells.dep), np.log(cells.ev.sum() / cells.py.sum()))
    r = analyse(cells, cells.ev, (np.zeros(NT), start, np.zeros(len(cells.labels))))
    real = np.r_[r["sds"], r["slope"][:, 2]]
    terms = ["department", "municipality", "slope of sex2", *(f"slope of {c}" for c in COLUMNS)]
    table = pd.DataFrame({"sd": terms, "real": real.round(3)})
    size = max(1, datasets // processes)
    with ProcessPoolExecutor(processes) as pool:
        for name in TRIED:
            jobs = [(folder, name, 80000 + i, size) for i in range(0, size * processes, size)]
            got = np.concatenate(list(pool.map(spreads, jobs)))
            table[f"median_{name}"] = np.median(got, axis=0).round(3)
            table[f"share_as_large_{name}"] = (got >= real).mean(axis=0).round(3)
    table.to_csv(HERE / "calibration.csv", index=False)
    sys.stdout.write(table.to_string(index=False) + "\n")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
