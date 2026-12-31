"""Second path for results.csv: the five tests again with the fast Python engine instead of R's mgcv.

Usage: .venv/bin/python docs/checks/urban-shape/recompute.py   (prints the largest differences; writes nothing)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

sys.path.insert(0, "docs/checks/urban-shape")
import numpy as np
import pandas as pd
import shape_lib as sl

f, tests, _ = sl.new_tests(sl.load_inputs())
table, gaps = pd.read_csv(sl.HERE / "results.csv").set_index("test"), []
for t in tests:
    sub, terms = sl.test_frame(f, t)
    x, dep = sl.design(sub, terms), sub["departamento"].to_numpy()
    y, n = sub["y"].to_numpy(), sub["n"].to_numpy()
    own = [sl.pql(y[k], n[k], x[k], dep[k]).beta[1] * t.scale
           for k in [dep > 0, *(dep != g for g in np.unique(dep))]]
    j, r = sl.jackknife(own[0], np.array(own[1:])), table.loc[t.name]
    gaps.append({"test": t.name, "estimate": abs(j["estimate"] - r["estimate"]), "se": abs(j["se"] - r["se"]),
                 "p": abs(j["p"] - r["p"])})
out = pd.DataFrame(gaps)
print(out.round(5).to_string(index=False))
if not (out[["estimate", "se", "p"]] <= 0.0003).all().all():  # the gap README.md reports; bar set after the results
    raise SystemExit("the second path is not within 0.0003 of results.csv")
