"""Second step: the study's own Gaussian process code in the sensitivity runs, as published (10 restarts, its seeds) and with 40
restarts: does it stop at a worse likelihood? Usage: python sensitivity_gp_study.py processes. Model-level numbers only."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import sys, warnings
from laml import *
from multiprocessing import Pool
sys.path.insert(0, str(ROOT)); warnings.filterwarnings("ignore")
from src import predict_ml as ml, predict_base as pb
from src.themes import load_config

RUN = [("cota_superior", True), ("cota_superior", False), ("sin_divididos", False), ("ventana_2009", True)]
real = ml.GaussianProcessRegressor; box = {}


def job(a):
    run, lin, j = a; d = pd.read_csv(ROOT / "data/derived/dataset_dev.csv"); geo = pd.read_csv(ROOT / "data/derived/geo_2002.csv")
    if run == "sin_divididos":
        d = d[~d.muni_2002.isin([507, 1302, 1322, 1613, 1705, 1708, 1901])].reset_index(drop=True)
    else:
        d["hogares_emig_2008_2018"] = d["hogares_emig_2009_2018" if run == "ventana_2009" else "hogares_emig_cota_sup"]
    dept = sorted(d.departamento.unique().tolist())[j]
    seed = [int(s.generate_state(1)[0]) for s in np.random.SeedSequence(pb.SEED).spawn(4)[3].spawn(18)][j]
    tr, te = pb.fold_frames(d, geo, load_config(ROOT / "config/themes.json"), dept); out = []
    for restarts, s in ((10, seed), (40, seed + 1)):
        class GP(real):
            def __init__(self, kernel=None, *, alpha=1e-10, normalize_y=False, n_restarts_optimizer=0, random_state=None):
                super().__init__(kernel, alpha=alpha, normalize_y=normalize_y, n_restarts_optimizer=restarts, random_state=random_state)
            def fit(self, X, y):
                r = super().fit(X, y); box["l"] = r.log_marginal_likelihood_value_; return r
        ml.GaussianProcessRegressor = GP; p, _ = ml.model_e(tr, te, s, lin); out.append((box["l"], 100 * np.abs(p["pred"].to_numpy() - te["y"].to_numpy() / te["n"].to_numpy())))
    (l1, e1), (l2, e2) = out
    return run, lin, l2 - l1, e1, e1 if l1 >= l2 else e2


if __name__ == "__main__":
    with Pool(int(sys.argv[1])) as p:
        R = p.map(job, [(r, l, j) for r, l in RUN for j in range(18)], chunksize=1)
    o = []
    for r, l in RUN:
        q = [x for x in R if x[0] == r and x[1] == l]; g = np.array([x[2] for x in q])
        o.append(dict(run=r, model="e_lineal" if l else "e", mae_as_published=round(np.concatenate([x[3] for x in q]).mean(), 2),
                      mae_best=round(np.concatenate([x[4] for x in q]).mean(), 2), folds_published_worse_by_01=int((g > .1).sum()), largest=round(g.max(), 2)))
    pd.DataFrame(o).to_csv(HERE / "sensitivity_gp_study.csv", index=False); print(pd.DataFrame(o).to_string())
