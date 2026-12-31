"""Second step: the 4 sign shares that differ. Refits those models on the study's 200 subsets from several starts and keeps the
estimates, whether the graph splits, and the restricted likelihood. Usage: python trace_signs.py out.csv processes (coefficients only)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

from compare_spatial import *

WANT = [("delaunay", 3), ("knn5", 1), ("knn5", 9)]  # Earlier; Identity; Services
STARTS = [None, (-3, -3, 1), (-1, -6, 1), (-6, -1, -3), (-1, 0, -6), (-9, -9, 1)]


def one(a):
    g, m, u = a; i = ~np.isin(dep, SUBS[u]); M, own = design(X, dep, SPECS[m]); W = G[g]; S = W[np.ix_(i, i)]
    f = [fit(M[i], dep[i], k[i], N[i], S, start=s) for s in STARTS]
    w = fit(M[i], dep[i], k[i], N[i], S, start=fit(M, dep, k, N, W)["rho"].clip(-9, 3)); b = min(f + [w], key=lambda r: r["reml"])
    deg0 = int((S.sum(1) == 0).sum())
    return [dict(graph=g, m=m + 1, term=v, subset=u, pieces=b["ncomp"], isolated=deg0, first=w["b"][j], best=b["b"][j], se=b["se"][j],
                 worse_by=w["reml"] - b["reml"], worst_start=max(r["reml"] for r in f) - b["reml"], r1=b["rho"][0], r2=b["rho"][1], r3=b["rho"][2])
            for j, v in enumerate(V[SPECS[m][0]])]


if __name__ == "__main__":
    with Pool(int(sys.argv[2])) as p:
        R = pd.DataFrame([x for y in p.map(one, [(g, m, u) for g, m in WANT for u in range(200)], chunksize=5) for x in y])
    R.to_csv(sys.argv[1], index=False)
    full = pd.read_csv(HERE / "compare_spatial.csv"); inv = {v: a for a, v in NAMES.items()}; full["term"] = full.termino.map(lambda t: inv.get(t, t))
    for (g, t), h in R.groupby(["graph", "term"]):
        f = full[(full.graph == g) & (full.term == t)].iloc[0]; s = np.sign(f.est); sp = h.pieces > 1
        print(g, t, "| kept, first start", (np.sign(h["first"]) == s).sum(), "best start", (np.sign(h.best) == s).sum(), "published", round(200 * f.signo_estable),
              "| kept in split", (np.sign(h.best[sp]) == s).sum(), "of", sp.sum(), "| refits where the first start was worse by over 0.01:", (h.worse_by > .01).sum(),
              "| estimates within 0.02 of 0:", (h.best.abs() < .02).sum())
