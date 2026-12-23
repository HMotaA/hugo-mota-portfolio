"""Look-alike counts (design-part3 §5): households without an emigrant in high-emigration types, as expected counts."""

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment

from src import gmm_types as gt
from src import household_types as ht
from src import lca

MIN_SHOWN = 50
RURAL = 2


def national(df: pd.DataFrame, dev: set[int]) -> dict[str, float]:
    """Development 2008 households (size band not '0'): lower-bound share with an emigrant, and the rural share."""
    g = df[(df["version"] == "2008") & (df["size_b"] != "0") & df["dep"].isin(dev)]
    n = g["hogares"].sum()
    return {"cuota": float((g["any08"] * g["hogares"]).sum() / n),
            "rural": float(g.loc[g["area"] == RURAL, "hogares"].sum() / n)}


def high_types(cuotas: pd.DataFrame, share: float) -> list[int]:
    """Types of the main run whose development lower-bound interval lies entirely above `share` (ic_inf > share)."""
    g = cuotas[(cuotas["corrida"] == "principal") & (cuotas["muestra"] == "desarrollo")]
    return sorted(int(t) for t in g.loc[g["ic_inf"] > share, "tipo"])


def match(orig: np.ndarray, new: np.ndarray, counts: np.ndarray, k: int) -> np.ndarray:
    """For each refit class, the original class it is matched to (Hungarian, most household-weighted agreement)."""
    agree = np.zeros((k, k))
    np.add.at(agree, (new, orig), counts)
    rows, cols = linear_sum_assignment(-agree)
    out = np.empty(k, dtype=int)
    out[rows] = cols
    return out


def refit_posteriors(counts: np.ndarray, k: int, orig: np.ndarray) -> list[np.ndarray]:
    """Redo the N_BOOT refits of the stability check (same seeds); reorder each posterior to the original classes."""
    n = int(counts.sum())
    out = []
    for b in range(gt.N_BOOT):
        rng = np.random.default_rng(gt.child_seed(4, b, gt.N_BOOT))
        boot = rng.multinomial(n, counts / n).astype(float)
        res = lca.fit(ht.X, boot, ht.LEVELS, k, rng, gt.N_INIT_BOOT)
        post = lca.posterior(ht.X, res["pi"], res["theta"])
        perm = match(orig, post.argmax(axis=1), counts, k)
        fixed = np.zeros_like(post)
        fixed[:, perm] = post
        out.append(fixed)
    return out


def expected(rows: pd.DataFrame, post_types: np.ndarray, high: list[int], keys: list[str]) -> pd.DataFrame:
    """Sum expected look-alikes by keys and high type.

    A look-alike is a 2008 household without an emigrant (upper == 0), counted by its pattern's probability of the
    type; `post_types` is 192 x k with column t-1 for type t.
    """
    g = rows[(rows["version"] == "2008") & (rows["size_b"] != "0") & (rows["upper"] == 0)]
    idx = ht.pattern_index(g)
    parts = [g[keys].assign(tipo=t, parecidos=g["hogares"].to_numpy() * post_types[idx, t - 1]) for t in high]
    return pd.concat(parts, ignore_index=True).groupby([*keys, "tipo"], as_index=False)["parecidos"].sum()


def suppress(t: pd.DataFrame, minimum: float) -> pd.DataFrame:
    """Hide cells under `minimum`, then complementary cells (as emigrant_tables.suppress, with this minimum)."""
    out = t.astype(float).where(t >= minimum)
    changed = True
    while changed:
        changed = False
        for axis in (1, 0):
            lines = out if axis == 1 else out.T
            for label, line in lines.iterrows():
                if line.isna().sum() == 1 and line.notna().any():
                    col = line.dropna().idxmin()
                    if axis == 1:
                        out.loc[label, col] = np.nan
                    else:
                        out.loc[col, label] = np.nan
                    changed = True
    return out
