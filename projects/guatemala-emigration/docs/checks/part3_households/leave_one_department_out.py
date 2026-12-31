"""C6: leave one development department out; refit k = 3; compare types and type 3's share (descriptive, after)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json, sys
import numpy as np, pandas as pd
from scipy.optimize import linear_sum_assignment
sys.path.insert(0, ".")
from src import household_types as ht, lca
from src.dataset import DEPT_CODES
from src import gmm_types as gt
test = {DEPT_CODES[n] for n in json.loads(Path("config/test_departments.json").read_text())["test_departments"]}
df = pd.read_csv("sealed/hogares_patrones.csv", dtype={"version": str, "size_b": str, "kids_b": str, "old_b": str})
dev = sorted(set(DEPT_CODES.values()) - test)
full = ht.pattern_counts(df, "2008", set(dev), False)
assert full.sum() == 2835795, full.sum()
main_types = pd.read_csv("reports/tipos_hogares/patrones.csv", dtype=str)
mt = main_types["tipo"].astype(int).to_numpy()  # patrones.csv is in X order? check below
assert len(mt) == len(ht.X)
rows = []
for d in dev:
    c = ht.pattern_counts(df, "2008", set(dev) - {d}, False)
    fit = lca.fit(ht.X, c, ht.LEVELS, 3, np.random.default_rng(gt.child_seed(3, 2, len(gt.KS))), gt.N_INIT)
    raw = lca.posterior(ht.X, fit["pi"], fit["theta"]).argmax(axis=1)
    ct = np.zeros((3, 3))
    for a, b, w in zip(raw, mt - 1, c): ct[a, b] += w
    r, cc = linear_sum_assignment(-ct)
    lab = np.array([dict(zip(r, cc))[x] for x in raw]) + 1
    ari = lca.weighted_ari(lab, mt, c)
    sub = df[(df["version"] == "2008") & (df["size_b"] != "0") & df["dep"].isin(set(dev) - {d})]
    t = lab[ht.pattern_index(sub)]
    e = sub["any08"] * sub["hogares"]
    s3 = e[t == 3].sum() / sub["hogares"][t == 3].sum()
    rows.append({"fuera": d, "ari": ari, "hogares_tipo3": int(sub["hogares"][t == 3].sum()), "cuota_tipo3": s3})
out = pd.DataFrame(rows); print(out.round(4).to_string(index=False))
print("min ARI", out["ari"].min().round(4), "type-3 share range", out["cuota_tipo3"].min().round(4), out["cuota_tipo3"].max().round(4))
