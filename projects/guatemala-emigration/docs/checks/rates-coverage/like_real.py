"""Exploratory, added after the coverage was read: the real intervals' widths beside the made-up ones.

Usage, from the project root: .venv/bin/python docs/checks/rates-coverage/like_real.py <cells.npz> <scratch>
The width that swings most between datasets is the model's with departments left out. For each deciding arm: how often it is
as narrow as in the real data, and the coverage in the fifth of the datasets whose width is closest to the real one.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

sys.path[:0] = [str(Path(__file__).parent)]
import numpy as np
import pandas as pd
import read as rd
from cover import DECIDE, HERE, effective, load, real_ends, simulator

T4 = "model, departments left out, t"
SEEN = "observed rate, departments left out, t"
BEST = "model, departments left out, few t"


def main(cells: str, folder: Path) -> None:
    """Write like_real.csv."""
    design, _, real = real_ends(cells)
    use = design.rows["crossing"].to_numpy() < 8  # noqa: PLR2004 - 8 is by department
    want = {n: float(np.median(np.log(real[n][1] / real[n][0])[0, use])) for n in (rd.PUBLISHED, T4, SEEN)}
    out = []
    for name in DECIDE:
        d = simulator(cells, name).design
        got, at = load(folder, name, "data"), d.rows["crossing"].to_numpy() < 8  # noqa: PLR2004 - 8 is by department
        like = np.broadcast_to(load(folder, name, "truth")["here"].mean(axis=0), got["here"].shape)
        ends = rd.intervals(got, d.py_g, d.nd, effective(d))
        wide = {n: np.nanmedian(np.log(ends[n][1] / ends[n][0])[:, at], axis=1) for n in want}
        near = np.argsort(np.abs(wide[T4] - want[T4]))[: len(wide[T4]) // 5]
        row: dict[str, object] = {"arm": name}
        row |= {f"as narrow as real: {n}": round(100 * float((wide[n] <= want[n]).mean()), 1) for n in want}
        for what, truth in (("these 18 departments", got["here"]), ("departments like them", like)):
            for n in (rd.PUBLISHED, BEST, SEEN):
                hit = rd.covers(ends[n], truth)[:, at]
                row |= {
                    f"{what}, {n}": round(100 * hit.mean(), 1),
                    f"{what}, {n}, nearest fifth": round(100 * hit[near].mean(), 1),
                }
        out.append(row)
    pd.DataFrame(out).to_csv(HERE / "like_real.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
