"""Count the refits with R's "NaNs produced", check they are finite and match gam, and rebuild the jackknife errors.

Run from the project root after `people_target.py real`: .venv/bin/python docs/checks/people-target/warning_check.py
"""

import os
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [".", "docs/checks/people-target"]
from people_target import COUNT, DATA, HERE, KEYS, PEOPLE, parallel, run  # noqa: E402

from src.part2 import model_frame, model_specs  # noqa: E402
from src.themes import load_config  # noqa: E402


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
    print("all estimates and errors finite:", all(np.isfinite(t.iloc[:, 2:]).all().all() for t in tables))  # noqa: T201
    print("largest gap from the reported jackknife error:", f"{(ee - out['ee']).abs().max():.1e}")  # noqa: T201
    both = parallel([lambda p=p: run("fit", p, specs, COUNT, PEOPLE, "gam") for p in parts.values()])
    gap = max(float((a["estimado"] - b["estimado"]).abs().max()) for a, b in zip(tables, both, strict=True))
    print("largest gap between bam and gam in the 18 refits:", f"{gap:.1e}")  # noqa: T201


if __name__ == "__main__":
    main()
