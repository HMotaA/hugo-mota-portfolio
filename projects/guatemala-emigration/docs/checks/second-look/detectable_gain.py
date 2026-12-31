"""Which condition sets the smallest detectable gain (docs/results-prediction.md, last section)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import numpy as np, pandas as pd

d = pd.read_csv("reports/prediccion/predicciones.csv").dropna(subset=["y"])
d = d[d.n > 0]
d["e"] = (d.pred - d.y / d.n).abs() * 100
p = d.pivot(index=["departamento", "muni_2002"], columns="modelo", values="e")
print(len(p), p.index.get_level_values(0).nunique())
rng = np.random.default_rng(7)
deps = p.index.get_level_values(0).values
U = np.unique(deps)
for m in ("e_lineal", "d", "c"):
    D = (p.b - p[m]).values
    r = D - D.mean()
    s = np.array([r[deps == u].sum() for u in U])
    n = np.array([(deps == u).sum() for u in U])
    bar = []
    lo = []
    for _ in range(1000):
        i = rng.integers(0, 18, 18)
        S_, N = s[i], n[i]
        bar.append(0.5 - S_.sum() / N.sum())
        j = rng.integers(0, 18, (2000, 18))
        lo.append(-np.quantile(S_[j].sum(1) / N[j].sum(1), 0.025))
    bar, lo = np.array(bar), np.array(lo)
    q = lambda t: np.sort(t)[799]
    print(m, "gain %.2f" % D.mean(), "bar %.2f" % q(bar), "interval %.2f" % q(lo), "both %.2f" % q(np.maximum(bar, lo)))
