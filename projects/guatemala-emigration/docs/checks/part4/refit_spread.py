"""C3 and C5 for Part 4 (descriptive, computed after): refit predictions in (0, 1); spread of expected departures."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line


import numpy as np

sys.path.insert(0, ".")
from src import part4_data as p4
from src import part4_outputs as po

f = po.dev_frame("sealed/person_years/cells_a.parquet", "data/derived/dataset_dev.csv", "data/derived/geo_2002.csv",
                 "config/themes.json", "config/test_departments.json", p4.CORE, False)
w = (f["t"] <= 2017).to_numpy()
py = f["py"].to_numpy(float)[w]
files = plain_errors.files("sealed/part4/final_a1/refits", "refit_*.npy")
ok = all(bool(np.isfinite(a).all() and (a > 0).all() and (a < 1).all()) for a in (np.load(x) for x in files))
m = np.array([(np.load(x)[w] * py).sum() for x in files])
print(f"refits {len(files)}; all predictions finite and in (0, 1): {ok}")
print(f"expected departures 2008-2017: median {np.median(m):,.0f}; 2.5th {np.percentile(m, 2.5):,.0f}; "
      f"97.5th {np.percentile(m, 97.5):,.0f}; above twice the median {(m > 2 * np.median(m)).sum()}")
print(f"refits 84 and 151 rank (1 = lowest): {(m < m[84]).sum() + 1}, {(m < m[151]).sum() + 1}")
