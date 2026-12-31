"""Rebuild the two intervals that decide the reading (urban share, earlier emigration) with gam in all 18 refits.

Run from the project root: .venv/bin/python docs/checks/people-target/gam_jackknife.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import os

import numpy as np
import pandas as pd
from scipy import stats

sys.path[:0] = [".", "docs/checks/people-target"]
from people_target import COUNT, DATA, HERE, PEOPLE, parallel, run  # noqa: E402

from src.part2 import model_frame, model_specs  # noqa: E402
from src.themes import load_config  # noqa: E402

os.environ.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
frame = model_frame(pd.read_csv(DATA), pd.read_csv("data/derived/geo_2002.csv"),
                    load_config(Path("config/themes.json"))).drop(columns=["y", "n"])
specs = [s for s in model_specs() if s[0] in ("Urban", "Earlier")]
keys = [(name, terms[0]) for name, terms in specs]
parts = [frame[frame["departamento"] != g] for g in sorted(frame["departamento"].unique())]
tables = parallel([lambda p=p: run("fit", p, specs, COUNT, PEOPLE, "gam") for p in parts])
rest = pd.concat([t.set_index(["modelo", "termino"]).loc[keys, "estimado"] for t in tables], axis=1)
full = pd.read_csv(HERE / "people_target.csv").set_index(["modelo", "termino"]).loc[keys, "estimado"]
ee = np.sqrt(17 / 18 * rest.sub(full, axis=0).pow(2).sum(axis=1))
half = stats.t.ppf(0.975, 17) * ee
out = pd.DataFrame({"estimado": full, "ee": ee, "ic_inf": full - half, "ic_sup": full + half})
print(out.round(4))  # noqa: T201
# the same refits by addendum.py; bar set on 2026-12-26, after the results
other = pd.read_csv(HERE / "addendum_jackknife.csv").set_index(["modelo", "termino"]).loc[keys, list(out)]
if not ((out - other).abs() <= 1e-4).all().all():  # noqa: PLR2004
    raise SystemExit("these intervals are not the ones in addendum_jackknife.csv")
