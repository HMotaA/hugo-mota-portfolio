"""Count the refits with R's "NaNs produced", check they are finite and match gam, and rebuild the jackknife errors.

Run from the project root after `people_target.py real`: .venv/bin/python docs/checks/people-target/warning_check.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import os
import warnings

import numpy as np
import pandas as pd

sys.path[:0] = [".", "docs/checks/people-target"]
from people_target import COUNT, DATA, HERE, KEYS, PEOPLE, parallel, run  # noqa: E402

from src.part2 import model_frame, model_specs  # noqa: E402
from src.themes import load_config  # noqa: E402

# Bars set on 2026-12-26 after the results, from what README.md reports: they say if a rerun differs, not if it is good.
SAME_ERROR = 1e-6
ENGINES = 0.002  # reported gap 0.0018; over the 0.001 of the simulated data, as README.md says


def largest_gap(some: list[pd.DataFrame], others: list[pd.DataFrame]) -> float:
    """Return the largest difference between two lists of estimates; NaN if one is missing."""
    return max(float((a["estimado"] - b["estimado"]).abs().max(skipna=False)) for a, b in zip(some, others, strict=True))


def main() -> None:
    """Refit each of the 18 parts, one log each; print which warned and how far the results are from the published."""
    os.environ.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    os.environ.pop("R_STDERR_LOG", None)
    frame = model_frame(pd.read_csv(DATA), pd.read_csv("data/derived/geo_2002.csv"),
                        load_config(Path("config/themes.json"))).drop(columns=["y", "n"])
    specs = [s for s in model_specs() if "_directo" not in s[0]]
    departments = sorted(frame["departamento"].unique())
    parts = {g: frame[frame["departamento"] != g] for g in departments}
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        tables = parallel([lambda p=p: run("fit", p, specs, COUNT, PEOPLE, "bam") for p in parts.values()])
    rest = pd.concat([t.set_index(["modelo", "termino"]).loc[KEYS, "estimado"] for t in tables], axis=1)
    out = pd.read_csv(HERE / "people_target.csv").set_index(["modelo", "termino"]).loc[KEYS]
    ee = np.sqrt(17 / 18 * rest.sub(out["estimado"], axis=0).pow(2).sum(axis=1))
    print("warnings in the 18 refits:", len(caught))  # noqa: T201
    finite = bool(np.isfinite(pd.concat(tables).iloc[:, 2:]).all(axis=None))
    print("all estimates and errors finite:", finite)  # noqa: T201
    error_gap = float((ee - out["ee"]).abs().max(skipna=False))
    print("largest gap from the reported jackknife error:", f"{error_gap:.1e}")  # noqa: T201
    both = parallel([lambda p=p: run("fit", p, specs, COUNT, PEOPLE, "gam") for p in parts.values()])
    gap = largest_gap(tables, both)
    print("largest gap between bam and gam in the 18 refits:", f"{gap:.1e}")  # noqa: T201
    if not (finite and error_gap <= SAME_ERROR and gap <= ENGINES):
        raise SystemExit("the refits are not finite, or not the ones README.md reports")


if __name__ == "__main__":
    main()
