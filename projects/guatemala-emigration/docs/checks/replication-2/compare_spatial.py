"""Second step, after opening the published tables: k = 5 graph with the study's 100 km cap, and the study's own 200
department subsets, against reports/espacial_estabilidad/."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

from laml import *
from multiprocessing import Pool
sys.path.insert(0, str(ROOT))
from src.part2 import subsets

d = load(); X = inputs(d); dep = d.departamento.to_numpy()
k = d.hogares_emig_2008_2018.to_numpy(float); N = d.hogares.to_numpy(float)
e = pd.read_csv(ROOT / "data/derived/vecinos_knn5_dev.csv"); far = e[e.km > 100]
W5 = graph(d, "knn5"); pos = {m: i for i, m in enumerate(d.muni_2002)}
for a, b in zip(far.muni_a, far.muni_b):
    W5[pos[a], pos[b]] = W5[pos[b], pos[a]] = 0
G = {"delaunay": graph(d, "delaunay"), "knn5": W5}
SUBS = [list(s) for s in subsets(sorted(int(v) for v in set(dep)), 200, 3, 20261208)]
NAMES = dict(dist_frontera="dist_frontera_mx_km", dist_capital="dist_capital_km", maya="Identity__maya",
             idioma_maya="Identity__idioma_maya", urbana="Urban__urbana", previa="emig_previa_1992_2002_pct")


def job(a):
    g, m = a; M, own = design(X, dep, SPECS[m]); W = G[g]; r = fit(M, dep, k, N, W); sg = []; pieces = 0
    for t in SUBS:
        i = ~np.isin(dep, t); q = fit(M[i], dep[i], k[i], N[i], W[np.ix_(i, i)], start=r["rho"].clip(-9, 3))
        sg.append(np.sign(q["b"][:own])); pieces += q["ncomp"] > 1
    sh = (np.array(sg) == np.sign(r["b"][:own])).mean(0)
    return [dict(graph=g, modelo=SPECS[m][0], termino=NAMES.get(v, v), est=r["b"][j], se=r["se"][j], share=sh[j], split=pieces)
            for j, v in enumerate(V[SPECS[m][0]])]


if __name__ == "__main__":
    with Pool(3) as p:
        R = pd.DataFrame([x for y in p.map(job, [(g, m) for g in G for m in range(10)], chunksize=1) for x in y])
    P = pd.concat([pd.read_csv(ROOT / f"reports/espacial_estabilidad/estabilidad_{g}.csv").assign(graph=g) for g in G])
    Q = R.merge(P, on=["graph", "modelo", "termino"], validate="1:1"); assert len(Q) == 24
    Q["lo"], Q["hi"] = Q.est - 1.959964 * Q.se, Q.est + 1.959964 * Q.se
    Q["stable"] = (Q.lo * Q.hi > 0) & (Q.share >= .8); Q["same_verdict"] = Q.stable == Q.estable_espacial
    O = Q[["graph", "modelo", "termino", "est", "estimado", "se", "ee", "share", "signo_estable", "split", "same_verdict"]]
    O.round(4).to_csv(HERE / "compare_spatial.csv", index=False); print(O.round(4).to_string())
    for g, h in Q.groupby("graph"):
        print(g, "max gap: estimate", np.abs(h.est - h.estimado).max().round(5), "se", np.abs(h.se - h.ee).max().round(5), "share", np.abs(h.share - h.signo_estable).max(), "verdicts", h.same_verdict.sum(), "of", len(h))
