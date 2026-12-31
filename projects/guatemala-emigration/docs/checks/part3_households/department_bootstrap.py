"""Department bootstrap of type 3's share and its ratio to the development share (ds-audit; descriptive, computed after)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json

import numpy as np
import pandas as pd

sys.path.insert(0, ".")
from src.dataset import DEPT_CODES  # noqa: E402

test = {DEPT_CODES[n] for n in json.loads(Path("config/test_departments.json").read_text())["test_departments"]}
h = pd.read_csv("sealed/hogares_patrones.csv", dtype={"version": str, "size_b": str, "kids_b": str, "old_b": str})
h = h[(h.version == "2008") & (h.size_b != "0") & ~h.dep.isin(test)]
p = pd.read_csv("reports/tipos_hogares/patrones.csv", dtype={"size_b": str, "kids_b": str, "old_b": str})
m = h.merge(p[["area", "ident", "size_b", "kids_b", "old_b", "tipo"]], how="left", validate="many_to_one")
m["e"] = m.any08 * m.hogares
d = m.assign(t3=m.tipo == 3).groupby(["dep", "t3"])[["e", "hogares"]].sum().unstack()
e3, n3 = d[("e", True)], d[("hogares", True)]
ea, na = d["e"].sum(axis=1), d["hogares"].sum(axis=1)
print("departments where type 3 is above the department's share:", int(((e3 / n3) > (ea / na)).sum()), "of", len(d))
rng = np.random.default_rng(20261214)
b3, ba = [], []
for _ in range(4000):
    i = rng.integers(0, len(d), len(d))
    b3.append(e3.iloc[i].sum() / n3.iloc[i].sum())
    ba.append(ea.iloc[i].sum() / na.iloc[i].sum())
b3, ba = np.array(b3), np.array(ba)
print("type-3 share 95%:", np.percentile(b3, [2.5, 97.5]).round(4))
print("ratio to the development share 95%:", np.percentile(b3 / ba, [2.5, 97.5]).round(3),
      "point", round(e3.sum() / n3.sum() / (ea.sum() / na.sum()), 3))
