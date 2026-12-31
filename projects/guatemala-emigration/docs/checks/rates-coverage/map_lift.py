"""Exploratory, added after an independent review: how far the map moves the real rates away from a typical place's.

Usage, from the project root: .venv/bin/python docs/checks/rates-coverage/map_lift.py <cells.npz>
Writes map_lift.csv: the corrected model's rate with the map over the same rate without it, crossings 1 to 7.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402 - engine sets the thread limits before numpy is imported


sys.path[:0] = [str(Path(__file__).parent)]
from cover import HERE  # noqa: I001 - thread limits first
from engine import NT, Array, Design, refit

import numpy as np
import pandas as pd

from simulate import Arm, Simulator


def line(what: str, ratio: Array) -> dict[str, object]:
    """Return the lowest, median and highest ratio of some groups."""
    low, middle, high = np.quantile(ratio, (0, 0.5, 1))
    return {"what": what, "groups": len(ratio), "lowest": low, "median": middle, "highest": high}


def main(cells: str) -> None:
    """Fit the real data once, with the map and without it."""
    d = Design(Path(cells))
    sim, ev = Simulator(d, Arm(0)), d.cells.ev
    work, full, _ = d.fit(ev, (sim.beta[1 : 1 + NT], sim.beta[0] + d.cells.x @ sim.beta[1 + NT :]))
    a, b = d.maps(ev, refit(work, 1 - np.eye(d.nd), float(full.sds[1]), None)[1])
    r = d.rates(np.repeat(full.beta[None], 2, axis=0), np.array([a[0], 0.0]), np.array([b[0], 1.0]))
    ratio, n = r[:, 0] / r[:, 1], d.rows["crossing"].to_numpy()
    one = n == 1
    total = (r[one] * d.py_g[one, None]).sum(axis=0)
    young = one & (d.labels["sex"] == "1").to_numpy() & d.labels["age_b"].isin(["15", "20", "25"]).to_numpy()
    rows = [
        line("all departures, 2008-2017", np.array([total[0] / total[1]])),
        line("crossings 1 to 7", ratio[n != 8]),  # noqa: PLR2004 - 8 is by department
        line("men aged 15 to 29", ratio[young]),
    ]
    pd.DataFrame(rows).round(3).to_csv(HERE / "map_lift.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1])
