"""Spatial sensitivity: every theme model again with a map term, on two graphs, and 200 department-subset refits each."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

from laml import *
from itertools import combinations
from multiprocessing import Pool
import time

d = load(); X = inputs(d); dep = d.departamento.to_numpy()
k = d.hogares_emig_2008_2018.to_numpy(float); N = d.hogares.to_numpy(float)
G = {"none": None, "delaunay": graph(d, "delaunay"), "knn5": graph(d, "knn5")}
ALL3 = list(combinations(np.unique(dep), 3)); assert len(ALL3) == 816
SUB = np.random.default_rng(np.random.SeedSequence(20261208)).choice(816, 200, replace=False)  # own draw


def job(a):
    g, m, means = a; spec = SPECS[m]; M, own = design(X, dep, spec, means); W = G[g]; r = fit(M, dep, k, N, W)
    sg = []; bad = pieces = 0
    for t in (ALL3[u] for u in SUB):
        i = ~np.isin(dep, t)  # graph: edges among the municipalities that stay; no new triangulation
        q = fit(M[i], dep[i], k[i], N[i], None if W is None else W[np.ix_(i, i)], start=r["rho"].clip(-9, 3))
        sg.append(np.sign(q["b"][:own])); bad += not q["ok"]; pieces += q["ncomp"] > 1
    sh = (np.array(sg) == np.sign(r["b"][:own])).mean(0); out = []
    for j in range(own):
        b, se = r["b"][j], r["se"][j]; lo, hi = b - 1.959964 * se, b + 1.959964 * se
        sd = np.exp(r["rho"] / 2)
        out.append(dict(graph=g, theme=spec[0], kind=spec[1] if means else "strict_prereg", term=V[spec[0]][j],
            est=round(b, 4), lo=round(lo, 4), hi=round(hi, 4), sd_dep=round(sd[0], 3), sd_iid=round(sd[1], 3),
            tau_map=None if W is None else round(sd[2], 3), sign_share=sh[j], signal=bool(lo * hi > 0),
            stable=bool(lo * hi > 0 and sh[j] >= .8), max_grad=float(f'{r["grad"]:.1e}'),
            refits_not_converged=bad, refits_split_graph=pieces))
    return out


if __name__ == "__main__":
    t = time.time()
    J = [(g, m, True) for g in ("delaunay", "knn5", "none") for m in range(12)] + [(g, 3, False) for g in G]
    with Pool(3) as p:
        R = pd.DataFrame([x for y in p.map(job, J, chunksize=1) for x in y])
    R.to_csv(HERE / "spatial_coefficients.csv", index=False); print(R.drop(columns=["max_grad"]).to_string()); print(time.time() - t)
