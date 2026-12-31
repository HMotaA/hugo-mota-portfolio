"""Choose how much departments' own trait slopes differ, to look like the real data. Reads no interval.

Usage, from the project root: .venv/bin/python docs/checks/rates-coverage/calibrate.py <cells.npz> [processes]
Step 1: the jackknife error of each of the 29 trait coefficients, with no trait slopes and with an SD of 0.3 for all,
gives how much each error grows with the slopes' SD. Step 2: the SD that gives the real error. Step 3: made-up data with
those SDs, compared with the real data. Writes slopes.json and calibration.csv.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402 - engine sets the thread limits before numpy is imported

import json
from concurrent.futures import ProcessPoolExecutor

sys.path[:0] = [str(Path(__file__).parent)]
from engine import HERE, NT, Array, Design, refit  # noqa: I001 - thread limits first

import numpy as np
import pandas as pd

import simulate as sm

PLACES = (("Education", 0.45), ("Identity__maya", 0.60))  # `../part4-coverage`, arm c_match
WOMEN = (
    0.56  # the exact estimate of `../part4-variance`; step 2 alone gives 0.305, because departments count by size there
)
COUNT = 48


def measure(design: Design, ev: Array, sim: sm.Simulator) -> dict[str, float]:
    """Return what is compared: SDs, map, jackknife errors, size correlations and the level of the whole."""
    c, at = design.cells, (sim.beta[1 : 1 + NT], sim.beta[0] + design.cells.x @ sim.beta[1 + NT :])
    work, full, _ = design.fit(ev, at)
    left = refit(work, 1 - np.eye(design.nd), float(full.sds[1]), None)[1]
    a, b = design.maps(ev, left)
    jack = np.sqrt((design.nd - 1) / design.nd * ((left - full.beta) ** 2).sum(axis=0))
    effect, _ = work.effects(full)
    mean = np.bincount(c.dep, weights=effect) / np.bincount(c.dep)
    plain = design.rates(full.beta[None], np.zeros(1), np.ones(1))[:20, 0]
    seen = design.collect(ev)[:20]
    gaps = np.log(np.maximum(seen, 0.5) / design.py_g[:20] / plain)
    out = {
        "department SD": full.sds[0],
        "municipality SD": full.sds[1],
        "map, a": a[0],
        "map, b": b[0],
        "observed over unmapped model, all ages": seen.sum() / (plain * design.py_g[:20]).sum(),
        "observed over unmapped model by sex and age, SD of logs": np.std(gaps),
        "department level and size, correlation": np.corrcoef(mean, sim.z_dep)[0, 1],
        "municipality level and size, correlation": np.corrcoef(effect - mean[c.dep], sim.z_muni)[0, 1],
    }  # fmt: skip
    out |= {f"jackknife error, {n}": jack[i] for i, n in enumerate(design.names)}
    return {k: float(v) for k, v in out.items()}


def job(args: tuple[str, sm.Arm, int]) -> dict[str, float]:
    """Measure one made-up dataset."""
    path, arm, number = args
    global _DESIGN  # noqa: PLW0603 - one copy of the design per process
    if "_DESIGN" not in globals():
        _DESIGN = Design(Path(path))
    sim = sm.Simulator(_DESIGN, arm)
    return measure(_DESIGN, sim.dataset(number)[0], sim)


def many(pool: ProcessPoolExecutor, path: str, arm: sm.Arm) -> pd.DataFrame:
    """Measure COUNT datasets of an arm, from number 900000 on (never used in the main run)."""
    return pd.DataFrame(pool.map(job, [(path, arm, 900_000 + i) for i in range(COUNT)]))


def main(path: str, processes: int) -> None:
    """Run the three steps."""
    design = Design(Path(path))
    traits = design.names[1 : 1 + NT]
    real = measure(design, design.cells.ev, sm.Simulator(design, sm.Arm(0)))
    with ProcessPoolExecutor(processes) as pool:
        base = many(pool, path, sm.Arm(90, dep=0.45, muni=0.65, slopes=PLACES))
        same = many(pool, path, sm.Arm(91, dep=0.45, muni=0.65, slopes=(*PLACES, *((n, 0.3) for n in traits))))
        sds = {}
        for n in traits:
            k = f"jackknife error, {n}"
            none, some = (base[k] ** 2).mean(), (same[k] ** 2).mean()
            sds[n] = round(float(np.sqrt(max(0.0, real[k] ** 2 - none) * 0.3**2 / (some - none))), 3)
        sds["sex2"] = WOMEN
        (HERE / "slopes.json").write_text(json.dumps({"alike": sds}, indent=1) + "\n", encoding="utf-8")
        alike = many(pool, path, sm.Arm(92, dep=0.45, muni=0.65, slopes=PLACES, traits="alike"))
        rough = many(pool, path, sm.Arm(93, dep=0.45, muni=0.65, slopes=PLACES, traits="alike", misfit=True))
    rows = []
    for k, v in real.items():
        row = {"what": k, "real": v}
        for name, t in (("no trait slopes", base), ("alike", alike), ("alike and misfit", rough)):
            row |= {f"{name}, median": t[k].median(), f"{name}, share at or above real": (t[k] >= v).mean()}
        rows.append(row)
    pd.DataFrame(rows).round(4).to_csv(HERE / "calibration.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 7)  # noqa: PLR2004 - one optional argument
