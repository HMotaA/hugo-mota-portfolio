"""Second step: at the variances mgcv chose, is the restricted likelihood worse than at laml.py's optimum? Reads trace_mgcv.csv."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import laml
from compare_spatial import *
from types import SimpleNamespace as NS

t = pd.read_csv(HERE / "trace_mgcv.csv"); real = laml.minimize; M_ = dict(previa=3, Services=9, maya=1); worse = []
at = lambda f, x0, jac, method, bounds, options: NS(x=np.asarray(x0), fun=f(np.asarray(x0))[0], jac=f(np.asarray(x0))[1])
for r in t.itertuples():
    i = ~np.isin(dep, SUBS[r.subset]); M, own = design(X, dep, SPECS[M_[r.term]]); W = G[r.graph][np.ix_(i, i)]
    rho = 2 * np.log(np.maximum([r.sd_dep, r.sd_iid, r.sd_map], 1e-6))
    laml.minimize = at; a = laml.fit(M[i], dep[i], k[i], N[i], W, start=rho)
    laml.minimize = real; b = min((laml.fit(M[i], dep[i], k[i], N[i], W, start=s) for s in (None, (-3, -3, 1), (-1, -6, 1), (-9, -9, 1), rho.clip(-11.9, 4.9))), key=lambda q: q["reml"])
    worse.append(a["reml"] - b["reml"])
t["mgcv_worse_by"] = np.round(worse, 3); t.to_csv(HERE / "trace_mgcv.csv", index=False)
print(t[["graph", "term", "subset", "pieces", "mine", "mgcv", "sign_differs", "mgcv_worse_by"]].to_string())
