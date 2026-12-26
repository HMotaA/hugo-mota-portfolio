"""Binomial multilevel model with an optional map term, written from the rules only (no mgcv).

eta = X b + department effect + s, s = iid + map effect. Map effect: precision (graph Laplacian)/tau2, flat on each
connected piece. The variances maximise the Laplace approximate restricted likelihood (what "REML" means for a
binomial GAM), with exact gradient. Intervals: Wald, from the inverse penalised Hessian at the chosen variances.
"""
import os
for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[v] = "1"
from pathlib import Path
import numpy as np, pandas as pd
from scipy.linalg import cho_factor, cho_solve, eigh
from scipy.optimize import minimize
from scipy.sparse.csgraph import connected_components

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
THEMES = ["Services", "Housing", "Education", "Farm", "Labour", "Age"]
V = dict(Geography=["dist_frontera", "dist_capital"], Identity=["maya", "idioma_maya"], Urban=["urbana"],
         Earlier=["previa"], **{t: [t] for t in THEMES})
A = dict(Geography=[], Identity=["Geography"], Urban=["Earlier", "Geography"], Earlier=["Geography", "Identity"],
         Age=["Earlier", "Identity", "Urban"], Education=["Earlier", "Identity", "Urban"],
         Farm=["Earlier", "Geography", "Identity", "Urban"], Labour=["Earlier", "Education", "Farm", "Urban"],
         Housing=["Earlier", "Farm", "Identity", "Urban"], Services=["Earlier", "Identity", "Urban"])
SPECS = [(t, "main", a) for t, a in A.items()] + [("Geography", "direct", ["Earlier"]),
                                                 ("Identity", "direct", ["Geography", "Earlier"])]


def load():
    d = pd.read_csv(ROOT / "data/derived/dataset_dev.csv")
    g = pd.read_csv(ROOT / "data/derived/geo_2002.csv")[["muni_2002", "dist_capital_km", "dist_frontera_mx_km"]]
    d = d.merge(g, on="muni_2002").sort_values("muni_2002").reset_index(drop=True)
    assert len(d) == 266 and d.departamento.nunique() == 18 and d.hogares_emig_2008_2018.sum() == 108601
    return d


def z(x):
    return (x - x.mean(axis=0)) / x.std(axis=0, ddof=0)  # SD with n (ambiguity A5 of the first replication)


def shares(d):
    """The six themes' shares (config/themes.json, as transcribed in ../replication/common.R); anchor first."""
    r = lambda n, m: d[n.split()].sum(axis=1) / d[m]
    t = {}
    t["Services"] = [r("b2__chorro_uso_exclusivo b2__chorro_varios_hogares", "b2__total_hogares"),
        r("b3__exclusivo_inodoro_drenaje b3__compartido_inodoro_drenaje", "b3__total_hogares"),
        r("b3__no_disponen", "b3__total_hogares"), r("b4__alumbrado_electrico", "b4__total_hogares"),
        r("b4__cocina_lena", "b4__total_hogares"),
        r("c2__servicio_municipal c2__servicio_privado", "c2__total_hogares")]
    t["Housing"] = [r("d5__tierra", "d5__total_viviendas"),
        r("d3__block d3__concreto d3__ladrillo", "d3__total_viviendas"), r("d3__adobe", "d3__total_viviendas"),
        r("d4__lamina_metalica", "d4__total_viviendas"), r("d4__concreto", "d4__total_viviendas"),
        r("b1__en_propiedad", "b1__total_hogares")]
    t["Education"] = [r("a4__alfabeta_total", "a4__pob_7mas_total"), r("a4__esc_ninguno", "a4__pob_7mas_total"),
        r("a4__esc_media_1_3 a4__esc_media_4_7 a4__esc_superior", "a4__pob_7mas_total"),
        r("a5__asist_publico a5__asist_privado", "a5__asist_total_7mas")]
    t["Farm"] = [r("a8__r01_agricultura_caza_silvicultura_pesca", "a8__total"),
        r("a9__o06_agricultores_calificados", "a9__total"), r("a7__cuenta_propia", "a7__categoria_total"),
        r("a7__familiar_no_remunerado", "a7__categoria_total")]
    t["Labour"] = [r("a7__activa_total", "a4__pob_7mas_total"), r("a7__activa_mujeres", "a4__mujeres"),
        r("a6__desocupada_primera_vez a6__desocupada_trabajo_antes", "a6__pea_total")]
    t["Age"] = [r("d1__poblacion_particulares", "c2__total_hogares"), r("a1__edad_15_17", "a1__poblacion_total"),
        r("a1__edad_18_59", "a1__poblacion_total"), r("a1__hombres", "a1__mujeres")]
    return {a: np.column_stack(b) for a, b in t.items()}


def inputs(d):
    out = {}
    for t, s in shares(d).items():
        q = z(s); v = np.linalg.eigh(q.T @ q)[1][:, -1]
        out[t] = q @ (v * np.sign(v[0]))
    out.update(urbana=d.a1__urbana / d.a1__poblacion_total, maya=d.a2__pert_maya / d.a2__poblacion_total,
               idioma_maya=d.a2__idioma_maya / d.a2__idioma_total_3mas, previa=d.emig_previa_1992_2002_pct,
               dist_frontera=d.dist_frontera_mx_km, dist_capital=d.dist_capital_km)
    return z(pd.DataFrame(out))


def design(X, dep, spec, earlier_means=True):
    """Own variables, adjusters, then department means (Mundlak). Earlier's model carries the means of its municipal
    adjusters (plan amendment 3); earlier_means=False is the strict pre-registration reading."""
    t, _, adj = spec
    own = V[t]; vs = own + [v for a in adj for v in V[a]]
    m = [v for v in vs if v != "previa"] if (t != "Earlier" or earlier_means) else []
    M = X[m].groupby(dep).transform("mean") if m else X[[]]
    return np.column_stack([X[vs].to_numpy(), M.to_numpy()]), len(own)


def graph(d, which):
    f = {"delaunay": "vecinos_2002.csv", "knn5": "vecinos_knn5_dev.csv"}[which]
    e = pd.read_csv(ROOT / "data/derived" / f)
    if which == "delaunay":
        e = e[e.km <= 100]
    pos = {m: i for i, m in enumerate(d.muni_2002)}
    e = e[e.muni_a.isin(pos) & e.muni_b.isin(pos)]
    W = np.zeros((len(d), len(d))); i = e.muni_a.map(pos).to_numpy(); j = e.muni_b.map(pos).to_numpy()
    W[i, j] = W[j, i] = 1
    return W


def fit(Xf, dep, k, N, W=None, start=None):
    n = len(k); Zd = (dep[:, None] == np.unique(dep)[None, :]).astype(float); q = Zd.shape[1]
    F = np.column_stack([np.ones(n), Xf]); ncomp = 1; nv = 2
    if W is not None:
        nv = 3; ncomp, lab = connected_components(W)
        if ncomp > 1:  # the map term is flat on each piece: one free level per extra piece
            F = np.column_stack([F] + [(lab == c).astype(float) for c in range(1, ncomp)])
        lam, U = eigh(np.diag(W.sum(1)) - W); lam[:ncomp] = np.inf  # no map variance along the flat directions
    p = F.shape[1]; J = np.column_stack([F, Zd]); r = p + q; T = r + n; I = np.eye(T); rr = np.arange(r); rn = np.arange(r, T)
    th0 = np.zeros(T); th0[0] = np.log(k.sum() / (N.sum() - k.sum())); state = {"th": th0}

    def solve(rho):
        pd_ = np.r_[np.zeros(p), np.full(q, np.exp(-rho[0]))]
        vs = np.full(n, np.exp(rho[1])) if W is None else np.exp(rho[1]) + np.exp(rho[2]) / lam
        Pm = np.diag(1 / vs) if W is None else (U / vs) @ U.T
        def obj(th):
            e = J @ th[:r] + th[r:]
            return k @ e - N @ np.logaddexp(0, e) - .5 * pd_ @ th[:r] ** 2 - .5 * th[r:] @ (Pm @ th[r:])
        th = state["th"].copy(); f = obj(th)
        for _ in range(100):
            e = J @ th[:r] + th[r:]; mu = 1 / (1 + np.exp(-e)); w = N * mu * (1 - mu); JW = J * w[:, None]
            H = np.empty((T, T)); H[:r, :r] = J.T @ JW; H[rr, rr] += pd_
            H[r:, :r] = JW; H[:r, r:] = JW.T; H[r:, r:] = Pm; H[rn, rn] += w
            g = k - N * mu; g = np.r_[J.T @ g - pd_ * th[:r], g - Pm @ th[r:]]
            c = cho_factor(H, lower=True, check_finite=False); dl = cho_solve(c, g, check_finite=False)
            if np.abs(dl).max() < 1e-7:
                break
            s = 1.
            while True:
                t1 = th + s * dl; f1 = obj(t1)
                if f1 >= f - 1e-7 or s < 1e-6:
                    break
                s /= 2
            th, f = t1, f1
        state["th"] = th
        return th, f, c, mu, w, pd_, vs

    def nll(rho):
        th, f, c, mu, w, pd_, vs = solve(rho)
        val = f - .5 * q * rho[0] - .5 * np.log(vs).sum() - np.log(np.diag(c[0])).sum()
        Hi = cho_solve(c, I, check_finite=False); AH = J @ Hi[:r] + Hi[r:]
        lev = (AH[:, :r] * J).sum(1) + AH[np.arange(n), rn]; g3 = w * (1 - 2 * mu); grad = []
        for m in range(nv):
            dPt = np.zeros(T)
            if m == 0:
                dPt[:r] = -pd_ * th[:r]; quad = th[:r] @ dPt[:r]; ldP = -q; tr = -Hi[rr, rr] @ pd_
            else:
                dv = np.full(n, np.exp(rho[1])) if m == 1 else np.exp(rho[2]) / lam
                a = -dv / vs ** 2
                if W is None:
                    dPt[r:] = a * th[r:]; tr = Hi[rn, rn] @ a
                else:
                    dPt[r:] = U @ (a * (U.T @ th[r:])); tr = ((U.T @ Hi[r:, r:]) * U.T).sum(1) @ a
                quad = th[r:] @ dPt[r:]; ldP = -(dv / vs).sum()
            grad.append(-.5 * quad + .5 * ldP - .5 * (tr + lev @ (g3 * -(AH @ dPt))))
        return -val, -np.array(grad)

    x0 = np.array([-1.5, -1.5, -2.])[:nv] if start is None else np.asarray(start)
    o = minimize(nll, x0, jac=True, method="L-BFGS-B", bounds=[(-12, 5)] * nv, options=dict(ftol=1e-12, gtol=1e-5, maxiter=200))
    th, f, c, *_ = solve(o.x); m = Xf.shape[1]
    se = np.sqrt(cho_solve(c, I[:, 1:m + 1])[np.arange(1, m + 1), np.arange(m)])
    pg = np.where((o.x <= -12) & (o.jac > 0), 0, o.jac)
    return dict(b=th[1:m + 1], se=se, rho=o.x, reml=o.fun, ok=bool(np.abs(pg).max() < .01), ncomp=ncomp, grad=np.abs(pg).max())
