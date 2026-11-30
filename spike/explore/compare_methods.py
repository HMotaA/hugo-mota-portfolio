"""Judge's exploration (not coder-written): compare clustering methods on the 2008-09 dev block. Never touches 2010."""
import json
import os
import sys
import time
import warnings

import numpy as np
import pandas as pd
from sklearn.cluster import HDBSCAN, AgglomerativeClustering, KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.mixture import GaussianMixture
from sklearn.model_selection import StratifiedKFold
from sklearn.neighbors import KNeighborsClassifier

from spike.src.clustering import (
    CATEGORICAL,
    NUMERIC,
    build_features,
    label_campaign_type,
    split_blocks,
)
from spike.src.profile import add_period, load_raw

warnings.filterwarnings("ignore")
SEED = 0
N_BOOT = int(os.environ.get("N_BOOT", "5"))
KS = [int(k) for k in os.environ.get("KS", "4,6,8,10,12").split(",")]

df = label_campaign_type(add_period(load_raw("data/raw/bank-additional-full.csv")))
dev, _ = split_blocks(df, SEED)
dev = dev.reset_index(drop=True)
X = build_features(dev).to_numpy()
y = (dev["y"] == "yes").to_numpy().astype(int)
rng0 = np.random.default_rng(SEED)
SIL_IDX = rng0.choice(len(X), 5000, replace=False)


# ---------- method wrappers: fit(idx) -> labels for ALL rows ----------
def kmeans(k):
    def f(idx, s):
        return KMeans(k, n_init=10, random_state=s).fit(X[idx]).predict(X)
    return f


def gmm(k):
    def f(idx, s):
        return GaussianMixture(k, covariance_type="diag", n_init=3, random_state=s).fit(X[idx]).predict(X)
    return f


def kproto(k):
    from kmodes.kprototypes import KPrototypes
    data = dev[NUMERIC + CATEGORICAL].copy()
    for c in NUMERIC:
        data[c] = (data[c] - data[c].mean()) / data[c].std(ddof=0)
    data["never_contacted"] = (dev["pdays"] == 999).astype(str)
    arr = data.astype(object).to_numpy()
    cat_idx = list(range(2, arr.shape[1]))

    def f(idx, s):
        sub = np.random.default_rng(s).choice(idx, min(6000, len(idx)), replace=False)
        m = KPrototypes(n_clusters=k, init="Cao", n_init=2, random_state=s, n_jobs=-1)
        m.fit(arr[sub], categorical=cat_idx)
        return m.predict(arr, categorical=cat_idx)
    return f


def lca(k):
    from stepmix.stepmix import StepMix
    data = dev[CATEGORICAL].copy()
    data["age_band"] = pd.cut(dev["age"], [0, 25, 35, 45, 55, 65, 120]).astype(str)
    data["never_contacted"] = (dev["pdays"] == 999).astype(str)
    codes = np.column_stack([pd.factorize(data[c])[0] for c in data.columns])

    def f(idx, s):
        m = StepMix(n_components=k, measurement="categorical", verbose=0, random_state=s, n_init=int(os.environ.get("LCA_INIT", "2")), max_iter=300)
        m.fit(codes[idx])
        return m.predict(codes)
    return f


def gower_agglo(k):
    num = dev[NUMERIC].to_numpy(float)
    rngs = num.max(0) - num.min(0)
    cats = np.column_stack([pd.factorize(dev[c])[0] for c in CATEGORICAL + ["poutcome"]])
    nev = (dev["pdays"] == 999).to_numpy().astype(int)[:, None]
    cats = np.hstack([cats, nev])

    def gower(a, b):
        dn = np.abs(num[a][:, None, :] - num[b][None, :, :]) / rngs
        dc = (cats[a][:, None, :] != cats[b][None, :, :])
        return (dn.sum(-1) + dc.sum(-1)) / (num.shape[1] + cats.shape[1])

    def f(idx, s):
        sub = np.random.default_rng(s).choice(idx, 3000, replace=False)
        D = gower(sub, sub)
        lab = AgglomerativeClustering(k, metric="precomputed", linkage="average").fit_predict(D)
        out = np.empty(len(X), int)
        for start in range(0, len(X), 2000):
            rows = np.arange(start, min(start + 2000, len(X)))
            Dr = gower(rows, sub)
            out[rows] = lab[Dr.argmin(1)]
        return out
    return f


def umap_hdbscan(min_size):
    import umap

    def f(idx, s):
        sub = np.random.default_rng(s).choice(idx, min(12000, len(idx)), replace=False)
        red = umap.UMAP(n_components=5, n_neighbors=30, min_dist=0.0, random_state=s).fit(X[sub])
        emb_sub = red.embedding_
        lab = HDBSCAN(min_cluster_size=min_size).fit_predict(emb_sub)
        keep = lab >= 0
        if keep.sum() == 0 or len(set(lab[keep])) < 2:
            return np.zeros(len(X), int)
        knn = KNeighborsClassifier(15).fit(emb_sub[keep], lab[keep])
        return knn.predict(red.transform(X))
    return f


# ---------- scorecard ----------
def usefulness(labels):
    """CV log-loss gain of predicting y from type yes-rate vs base rate (share of base log-loss)."""
    skf = StratifiedKFold(5, shuffle=True, random_state=SEED)
    ll_type = ll_base = 0.0
    for tr, te in skf.split(labels, y):
        base = y[tr].mean()
        rates = pd.Series(y[tr]).groupby(labels[tr]).agg(["sum", "count"])
        rate = ((rates["sum"] + 2 * base) / (rates["count"] + 2)).to_dict()  # light smoothing
        p = np.clip(np.array([rate.get(l, base) for l in labels[te]]), 1e-6, 1 - 1e-6)
        ll_type += -np.mean(y[te] * np.log(p) + (1 - y[te]) * np.log(1 - p))
        ll_base += -np.mean(y[te] * np.log(base) + (1 - y[te]) * np.log(1 - base))
    return float(1 - ll_type / ll_base)


def score(name, k, fn):
    t = time.time()
    all_idx = np.arange(len(X))
    ref = fn(all_idx, SEED)
    rng = np.random.default_rng(SEED)
    aris = []
    for b in range(N_BOOT):
        idx = rng.choice(len(X), int(0.8 * len(X)), replace=False)
        aris.append(adjusted_rand_score(ref, fn(idx, SEED + b + 1)))
    sizes = pd.Series(ref).value_counts(normalize=True)
    n_types = int((sizes >= 0.01).sum())
    sil = float(silhouette_score(X[SIL_IDX], ref[SIL_IDX])) if len(set(ref[SIL_IDX])) > 1 else float("nan")
    rates = pd.Series(y).groupby(ref).mean()
    row = {"method": name, "k_requested": k, "types_1pct": n_types, "stability": float(np.mean(aris)),
           "stability_min": float(np.min(aris)), "silhouette": sil, "usefulness": usefulness(ref),
           "yes_rate_range": [float(rates.min()), float(rates.max())], "seconds": round(time.time() - t)}
    print(json.dumps(row), flush=True)
    return row


methods = sys.argv[1].split(",") if len(sys.argv) > 1 else ["kmeans", "gmm", "lca", "kproto", "gower", "umap"]
rows = []
for m in methods:
    if m == "umap":
        for ms in [300, 600, 1200]:
            rows.append(score("umap_hdbscan", ms, umap_hdbscan(ms)))
        continue
    maker = {"kmeans": kmeans, "gmm": gmm, "lca": lca, "kproto": kproto, "gower": gower_agglo}[m]
    for k in KS:
        rows.append(score(m, k, maker(k)))
out_name = f"explore_{os.environ.get('TAG', '')}{'_'.join(methods)}.json"
with open(out_name, "w") as fh:
    json.dump(rows, fh, indent=1)
