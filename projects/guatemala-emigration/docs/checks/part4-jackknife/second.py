"""Some fits of run.py again with the other program, docs/checks/part4-replication/fitter.py.

Run from the project root: python docs/checks/part4-jackknife/second.py SCRATCH PROCESSES
- One leave-one-out fit of each run: the one with the smallest department SD, where a lost variance is likeliest.
- The nine slopes by department that docs/checks/part4-variance did not fit.
Writes SCRATCH/second/<fit>.json, skips a fit that has one, then writes second.csv. No department is named.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402

import json
import os
from concurrent.futures import ProcessPoolExecutor

for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[_name] = "1"

import numpy as np
import pandas as pd
from scipy import optimize

sys.path[:0] = [".", "docs/checks/part4-replication"]
from fitter import Fit, Model

from src.predict_base import INPUTS

HERE = Path("docs/checks/part4-jackknife")
RUNS = ["main", "sin", "sens", "ext", *(f"b_{i:02d}" for i in range(5))]
SLOPES = [i for i in INPUTS if i not in ("Education", "Farm", "Urban__urbana")]
START = (1.0, 1.0, 0.5)
GAIN = 1e-3


class SlopeModel(Model):
    """The same model with one more block: a slope on a municipal input that differs by department."""

    def add_slope(self, column: int) -> None:
        """Add one coefficient per department on the input of that column."""
        base = self.offsets[-2]
        by_dep = np.eye(self.n_dep)[self.dep_of_muni] * self.muni_inputs[:, [column]]
        self.to_levels = np.hstack([self.to_levels, np.vstack([np.zeros((base, self.n_dep)), by_dep])])

    def penalty(self, sds: tuple[float, ...]) -> np.ndarray:
        """Return the penalty with a third block for the slopes."""
        return np.r_[super().penalty(sds[:2]), np.full(self.n_dep, sds[2] ** -2.0)]

    def search(self, start: tuple[float, ...]) -> Fit:
        """Nelder-Mead over the three log SDs, coefficients carried over."""
        last: list[Fit] = []

        def loss(log_sds: np.ndarray) -> float:
            sds = tuple(np.exp(np.clip(log_sds, np.log(1e-3), np.log(20))).tolist())
            last[:] = [self.fit(sds, last[0].coef if last else None)]
            return -round(last[0].criterion, 5)  # ties where an SD of 0 makes the score flat; noise would never settle

        at, before = np.log(np.array(start)), np.inf
        for _ in range(5):  # where an SD is 0 the score is flat and the simplex may not close: restart until no gain
            simplex = np.vstack([at, at - 0.5 * np.eye(len(at))])
            options = {"initial_simplex": simplex, "xatol": 2e-3, "fatol": 1e-5, "maxfev": 200}
            found = optimize.minimize(loss, at, method="Nelder-Mead", options=options)
            at = np.clip(found.x, np.log(1e-3), np.log(20))
            if found.success or before - found.fun < GAIN:
                break
            before = found.fun
        else:
            raise RuntimeError(found.message)
        loss(at)
        return last[0]


def build(folder: Path, left: int, kind: type[Model]) -> Model:
    """Return the model of one run's cells, without one department when `left` is not 0."""
    z = np.load(folder / "cells.npz")
    keep = z["dep"][z["muni"]] != left
    names = [str(n) for n in z["names"]]
    codes = []
    for column in z["codes"].T:
        first = column[column >= 0].min()  # -1 is the reference level
        codes.append(np.where(column >= 0, column - first + 1, 0)[keep].astype(np.int32))
    if sum(int(c.max()) for c in codes) != len(names):
        raise ValueError("a level is missing")
    towns = np.flatnonzero(z["dep"] != left)
    muni = np.searchsorted(towns, z["muni"][keep]).astype(np.int32)
    _, dep = np.unique(z["dep"][towns], return_inverse=True)
    return kind(codes, muni, dep.astype(np.int64), z["x"][towns], z["ev"][keep], z["py"][keep])


def again(folder: str, name: str, first: str) -> str:
    """Repeat one fit and write its file."""
    scratch, path = Path(folder), Path(folder) / "second" / f"{name}.json"
    if path.exists():
        return f"{name} kept"
    r = json.loads((scratch / "fits" / f"{first}.json").read_text(encoding="utf-8"))
    cells = scratch / "cells" / first.split("__", maxsplit=1)[0]
    if r["slope"] == "none":
        model = build(cells, r["left_out"], Model)
        found, _ = model.optimise(START[:2])
    else:
        model = build(cells, 0, SlopeModel)
        model.add_slope(INPUTS.index(r["slope"]))
        found = model.search(START)
    far = np.abs(found.coef[: model.n_fixed] - np.array(r["coef"])) / np.array(r["se"])
    out = {"fit": name, "sds": r["sds"], "sds_other": list(found.sds), "far": float(far.max())}
    # the two criteria differ by a constant of the fixed terms, the same for every SD
    out["short"] = float(found.criterion - model.fit(tuple(r["sds"]), found.coef).criterion)
    path.with_suffix(".part").write_text(json.dumps(out) + "\n", encoding="utf-8")
    os.replace(path.with_suffix(".part"), path)
    return f"{name} {np.round(r['sds'], 4).tolist()} {np.round(found.sds, 4).tolist()} {out['far']:.4f}"


def lowest(scratch: Path, run: str) -> str:
    """Return the leave-one-out fit of a run with the smallest department SD."""
    fits = [json.loads(p.read_text(encoding="utf-8")) for p in plain_errors.files(scratch / "fits", f"{run}__[0-9][0-9].json")]
    return str(min((r for r in fits if r["left_out"]), key=lambda r: r["sds"][0])["fit"])


def main(argv: list[str]) -> None:
    """Fit what is missing, then write the table."""
    scratch = Path(argv[0])
    (scratch / "second").mkdir(exist_ok=True)
    jobs = [(f"slope-{s}", f"main__slope-{s}") for s in SLOPES] + [(run, lowest(scratch, run)) for run in RUNS]
    with ProcessPoolExecutor(int(argv[1])) as pool:
        for line in pool.map(again, [argv[0]] * len(jobs), *zip(*jobs, strict=True)):
            sys.stdout.write(line + "\n")
            sys.stdout.flush()
    rows = []
    for name, _ in jobs:
        r = json.loads((scratch / "second" / f"{name}.json").read_text(encoding="utf-8"))
        sds = [[round(v, 4) for v in [*r[k], ""][:3] if v != ""] for k in ("sds", "sds_other")]
        a, b = ([*s, ""][:3] for s in sds)
        rows.append([name, *a, *b, round(r["far"], 4), round(r["short"], 4)])
    cols = ["ajuste", "sd_dep", "sd_muni", "sd_pendiente", "sd_dep_otro", "sd_muni_otro", "sd_pendiente_otro"]
    pd.DataFrame(rows, columns=[*cols, "mayor_diferencia_en_ee", "criterio_que_faltaba"]).to_csv(
        HERE / "second.csv", index=False
    )


if __name__ == "__main__":
    main(sys.argv[1:])
