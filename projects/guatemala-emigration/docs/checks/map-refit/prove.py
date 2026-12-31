"""Compare the shortcut with fits linearised again until they settle, in the resamples and their held-out fits.

Usage, from the project root:
  .venv/bin/python docs/checks/map-refit/prove.py <cells.npz> <scratch> <processes> made|real
`made`: 3 made-up datasets of `closest` and 3 of `heavy`. `real`: the real cells, only after the simulation (RULE.md).
Resumable: one file per 10 resamples, with rates by group only. Writes proof.csv.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402 - the engine sets the thread limits before numpy is imported

import warnings
from concurrent.futures import ProcessPoolExecutor

sys.path[:0] = [str(Path(__file__).parent)]
from nested import HERE, NT, Array, Design, Inner  # noqa: I001 - thread limits first
from engine import draws

import numpy as np
import pandas as pd

import importlib.util

from cover import ARMS
from simulate import Arm, Simulator

STEP = 10
MADE = (("closest", 900_000), ("closest", 900_001), ("closest", 900_002),
        ("heavy", 900_000), ("heavy", 900_001), ("heavy", 900_002))  # fmt: skip


def settle() -> object:
    """Return the earlier check's `again` (full PQL refit). Loaded by path: its file has this one's name."""
    spec = importlib.util.spec_from_file_location("earlier_prove", HERE.parent / "rates-coverage/prove.py")
    if spec is None or spec.loader is None:
        raise ImportError("rates-coverage/prove.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.again


def start(cells: str, name: str, number: int) -> tuple:  # type: ignore[type-arg]
    """Return the design, departures, linearised model, full fit and full map of one dataset."""
    d = Design(Path(cells))
    sim = Simulator(d, Arm(0) if name == "real" else ARMS[name])
    ev = d.cells.ev if name == "real" else sim.dataset(number)[0]
    work, full, _ = d.fit(ev, (sim.beta[1 : 1 + NT], sim.beta[0] + d.cells.x @ sim.beta[1 + NT :]))
    point = d.publish(ev, work, full.beta, (float(full.sds[1]), None), np.ones((1, d.nd)))
    return d, ev, work, float(full.sds[1]), point


def job(args: tuple[str, str, str, int, int]) -> None:
    """Refit one block of resamples both ways."""
    cells, folder, name, number, first = args
    path = Path(folder) / f"{name}_{number}_{first:03d}.npz"
    if path.exists():
        return
    again = settle()
    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter("always")
        d, ev, work, sd, point = start(cells, name, number)
        inner = Inner(d, draws(d.nd)[first : first + STEP])
        quick = inner.run(ev, work, sd, point.ab)
        held = (sd, None)
        beta = np.array([again(d, ev, work, k, held) for k in inner.counts.astype(float)])  # type: ignore[operator]
        out = np.array([again(d, ev, work, k, held) for k in inner.without])  # type: ignore[operator]
        a, b = inner.maps(ev, out)
        slow = d.rates(beta, a, b)
    for w in seen:
        sys.stdout.write(f"{name} {number} {first}: {w.category.__name__}: {w.message}\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(path.with_suffix(".tmp.npz"), quick=quick.moved, slow=slow, warnings=len(seen))
    path.with_suffix(".tmp.npz").rename(path)


def compare(quick: Array, slow: Array) -> dict[str, float]:
    """Return the ratios of ends and log widths, shortcut over full refits, over the groups."""
    lo, hi = np.percentile(quick, [2.5, 97.5], axis=1)
    low, high = np.percentile(slow, [2.5, 97.5], axis=1)
    out: dict[str, float] = {}
    width = np.log(hi / lo) / np.log(high / low)
    for what, v in (("lower end", lo / low), ("upper end", hi / high), ("log width", width)):
        for k, f in (("lowest", np.min), ("median", np.median), ("highest", np.max)):
            out[f"{what}, ratio, {k}"] = round(float(f(v)), 3)
    return out


def table(folder: Path) -> pd.DataFrame:
    """Read every dataset that is whole; crossings 1 to 8, as in the earlier proof."""
    rows, widths = [], []
    for name, number in (*MADE, ("real", 0)):
        files = [np.load(p) for p in sorted(folder.glob(f"{name}_{number}_???.npz"))]
        if len(files) * STEP != 200:  # noqa: PLR2004 - the published number of resamples
            continue
        quick, slow = (np.concatenate([f[k] for f in files], axis=1) for k in ("quick", "slow"))
        rows.append({"setting": name, "dataset": number, "groups": len(quick), "failed": int(np.isnan(slow[0]).sum()),
                     "warnings": sum(int(f["warnings"]) for f in files), **compare(quick, slow)})  # fmt: skip
        if name != "real":
            ends = [np.percentile(v, [2.5, 97.5], axis=1) for v in (quick, slow)]
            widths.append(np.log(ends[0][1] / ends[0][0]) / np.log(ends[1][1] / ends[1][0]))
    if len(widths) == len(MADE):
        rows.append({"setting": "six made-up datasets together", "groups": sum(map(len, widths)),
                     "log width, ratio, median": round(float(np.median(np.concatenate(widths))), 3)})  # fmt: skip
    return pd.DataFrame(rows)


if __name__ == "__main__":
    where, scratch, processes, what = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    sets = MADE if what == "made" else (("real", 0),)
    jobs = [(where, scratch, n, i, f) for n, i in sets for f in range(0, 200, STEP)]
    with ProcessPoolExecutor(processes) as pool:
        list(pool.map(job, jobs))
    table(Path(scratch)).to_csv(HERE / "proof.csv", index=False)
