"""Run Part 3 step 3.4 (design-part3 §3): household types, the runs beside them, and aggregate outputs only."""

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering

from src import gmm_types as gt
from src import household_types as ht
from src import lca
from src.cli import arguments
from src.dataset import DEPT_CODES

SAMPLES = {"desarrollo": False, "prueba": True}


def types_of(fit: dict[str, Any], counts: np.ndarray, k: int) -> np.ndarray:
    """Type 1..k of each of the 192 patterns: modal class of the fit, numbered by ht.numbering."""
    raw = lca.posterior(ht.X, fit["pi"], fit["theta"]).argmax(axis=1)
    num = ht.numbering(raw, counts, k)
    return np.array([num[int(c)] for c in raw])


def frame_for(df: pd.DataFrame, run: str, version: str, types: np.ndarray, test: set[int],  # noqa: PLR0913 - one run's inputs, passed explicitly
              drop_unlisted: bool) -> pd.DataFrame:
    """Per (corrida, tipo, muestra, muni_2002): households, households with an emigrant (lower) and upper bound."""
    g = df[(df["version"] == version) & (df["size_b"] != "0")]
    if drop_unlisted:
        g = g[g["unlisted"] == 0]
    g = g.assign(tipo=types[ht.pattern_index(g)], muestra=np.where(g["dep"].isin(test), "prueba", "desarrollo"),
                 any08=g["any08"] * g["hogares"], upper=g["upper"] * g["hogares"], corrida=run)
    keys = ["corrida", "tipo", "muestra", "muni_2002"]
    return g.groupby(keys, as_index=False)[["hogares", "any08", "upper"]].sum()


def profiles(counts: np.ndarray, types: np.ndarray, k: int) -> pd.DataFrame:
    """Per type and indicator level: share of the type's development households, with the type's households."""
    rows = []
    for t in range(1, k + 1):
        n = counts[types == t].sum()
        for j, name in enumerate(ht.INDICATORS):
            for i, value in enumerate(ht.CODES[name]):
                share = counts[(types == t) & (ht.X[:, j] == i)].sum() / n
                rows.append({"tipo": t, "hogares": int(n), "indicador": name, "valor": str(value), "cuota": share})
    return pd.DataFrame(rows)


def schooling(df: pd.DataFrame, types: np.ndarray, dev: set[int]) -> pd.DataFrame:
    """Per type: share of development households by adult schooling (1, 2, 3, 9), described only, never clustered."""
    g = df[(df["version"] == "2008") & (df["size_b"] != "0") & df["dep"].isin(dev)]
    g = g.assign(tipo=types[ht.pattern_index(g)])
    t = g.pivot_table(index="tipo", columns="school", values="hogares", aggfunc="sum", fill_value=0)
    t = t.reindex(columns=[1, 2, 3, 9], fill_value=0)
    out = t.div(t.sum(axis=1), axis=0)
    out.columns = [f"escolaridad_{c}" for c in out.columns]
    return out.reset_index()


def agglomerative_ari(counts: np.ndarray, labels: np.ndarray, k: int) -> float:
    """Household-weighted ARI between the LCA types and average-linkage Hamming clusters of the observed patterns."""
    seen = counts > 0
    onehot = np.hstack([np.eye(n)[ht.X[seen, j]] for j, n in enumerate(ht.LEVELS)])
    other = AgglomerativeClustering(n_clusters=k, metric="hamming", linkage="average").fit_predict(onehot)
    return lca.weighted_ari(labels[seen], other, counts[seen].astype(int))


def main(argv: list[str]) -> int:
    """CLI: patterns_csv test_json out_dir; writes the k tables, shares, profiles, schooling, patterns, summary."""
    patterns_csv, test_json, out_dir = arguments(argv, "patterns_csv test_json out_dir")
    df = pd.read_csv(patterns_csv, dtype={"version": str, "size_b": str, "kids_b": str, "old_b": str})
    names = json.loads(Path(test_json).read_text(encoding="utf-8"))["test_departments"]
    test = {DEPT_CODES[n] for n in names}
    dev = set(DEPT_CODES.values()) - test
    counts = ht.pattern_counts(df, "2008", dev, False)
    sel = ht.select(counts)
    k = sel["choice"]["k"]
    types = types_of(sel["fits"][k], counts, k)
    c18 = ht.pattern_counts(df, "2018", dev, False)
    sel18 = ht.select(c18)
    types18 = types_of(sel18["fits"][k], c18, k)
    cu = ht.pattern_counts(df, "2008", dev, True)
    fit_u = lca.fit(ht.X, cu, ht.LEVELS, k, np.random.default_rng(gt.child_seed(3, k - 1, len(gt.KS))), gt.N_INIT)
    types_u = types_of(fit_u, cu, k)
    frame = pd.concat([frame_for(df, "principal", "2008", types, test, False),
                       frame_for(df, "sin_reconstruccion", "2018", types18, test, False),
                       frame_for(df, "sin_no_listados", "2008", types_u, test, True)], ignore_index=True)
    sh = ht.shares(frame)
    sh["publicable"] = sh["hogares"] >= ht.MIN_HOUSEHOLDS
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(sel["choice"]["filas"]).to_csv(out / "seleccion_k.csv", index=False)
    pd.DataFrame(sel18["choice"]["filas"]).to_csv(out / "seleccion_k_sin_reconstruccion.csv", index=False)
    sh.to_csv(out / "cuotas.csv", index=False)
    profiles(counts, types, k).to_csv(out / "perfiles.csv", index=False)
    schooling(df, types, dev).to_csv(out / "escolaridad.csv", index=False)
    post = lca.posterior(ht.X, sel["fits"][k]["pi"], sel["fits"][k]["theta"])
    pat = pd.DataFrame({c: [ht.CODES[c][i] for i in ht.X[:, j]] for j, c in enumerate(ht.INDICATORS)})
    pat.assign(tipo=types, prob_tipo=post.max(axis=1)).to_csv(out / "patrones.csv", index=False)
    summary = {"k": k, "estable": sel["choice"]["estable"], "k_sin_reconstruccion": sel18["choice"]["k"],
               "estable_sin_reconstruccion": sel18["choice"]["estable"], "hogares_desarrollo": int(counts.sum()),
               "ari_sin_no_listados": lca.weighted_ari(types - 1, types_u - 1, cu.astype(int)),
               "ari_sin_reconstruccion": lca.weighted_ari(types - 1, types18 - 1, counts.astype(int)),
               "ari_aglomerativo": agglomerative_ari(counts, types - 1, k)}
    (out / "resumen.json").write_text(json.dumps(summary, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, sort_keys=True))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
