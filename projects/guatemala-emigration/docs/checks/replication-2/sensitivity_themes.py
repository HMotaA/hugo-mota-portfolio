"""The three runs of docs/rule-sensitivity.md for the theme models: 16 coefficients and 200 department subsets each.

Run from the project root: .venv/bin/python docs/checks/replication-2/sensitivity_themes.py <processes>
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

from laml import *
from itertools import combinations
from multiprocessing import Pool

SPLIT = [507, 1302, 1322, 1613, 1705, 1708, 1901]
RUNS = dict(base="hogares_emig_2008_2018", sin_divididos="hogares_emig_2008_2018", ventana_2009="hogares_emig_2009_2018",
            cota_superior="hogares_emig_cota_sup")


def job(a):
    run, m = a; d = load()
    if run == "sin_divididos":
        d = d[~d.muni_2002.isin(SPLIT)].reset_index(drop=True); assert len(d) == 259
    X = inputs(d); dep = d.departamento.to_numpy(); k = d[RUNS[run]].to_numpy(float); N = d.hogares.to_numpy(float)
    t3 = list(combinations(np.unique(dep), 3)); assert len(t3) == 816
    sub = np.random.default_rng(np.random.SeedSequence(20261208)).choice(816, 200, replace=False)  # own draw
    spec = SPECS[m]; M, own = design(X, dep, spec); r = fit(M, dep, k, N); sg = []; bad = 0
    for u in sub:
        i = ~np.isin(dep, t3[u]); q = fit(M[i], dep[i], k[i], N[i], start=r["rho"].clip(-9, 3)); bad += not q["ok"]
        sg.append(np.sign(q["b"][:own]))
    sh = (np.array(sg) == np.sign(r["b"][:own])).mean(0)
    return [dict(run=run, theme=spec[0], kind=spec[1], term=v, est=r["b"][j], lo=r["b"][j] - 1.959964 * r["se"][j],
                 hi=r["b"][j] + 1.959964 * r["se"][j], sign_share=sh[j], ok=r["ok"], refits_not_converged=bad)
            for j, v in enumerate(V[spec[0]])]


if __name__ == "__main__":
    with Pool(int(sys.argv[1])) as p:
        R = pd.DataFrame([x for y in p.map(job, [(r, m) for r in RUNS for m in range(12)], chunksize=1) for x in y])
    B = R[R.run == "base"].set_index(["theme", "kind", "term"]); c = [tuple(x) for x in R[["theme", "kind", "term"]].to_numpy()]
    b = B.loc[c].reset_index(drop=True); inc = lambda q: q.lo * q.hi <= 0
    R["sign_flips"] = np.sign(R.est) != np.sign(b.est); R["zero_changes"] = inc(R) != inc(b)
    R["changed"] = R.sign_flips | R.zero_changes; R["no_signal_in_either"] = inc(R) & inc(b)
    R["moved_over_half"] = (R.est - b.est).abs() > b.est.abs() / 2
    R.round(4).to_csv(HERE / "sensitivity_themes.csv", index=False); print(R.round(4).to_string())
