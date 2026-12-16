# Brief B-024: run the household types and write aggregate outputs (exact-code brief)

## Goal
Create `src/household_types_run.py` exactly as written below. The tests in `tests/test_household_types_run.py` must
pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_household_types_run.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`.** Do not open other files in `src/`;
  this module only uses, already written: `src/household_types.py` (`X`, `LEVELS`, `CODES`, `INDICATORS`,
  `MIN_HOUSEHOLDS`, `pattern_index`, `pattern_counts`, `select`, `numbering`, `shares`), `src/lca.py` (`fit`,
  `posterior`, `weighted_ari`), `src/gmm_types.py` (`child_seed`, `KS`, `N_INIT`) and `src/dataset.py`
  (`DEPT_CODES`).
- **Do not run the module on real data** (`python -m src.household_types_run ...`): it takes about 20 minutes. The
  judge runs it.

## Context
This is the step 3.4 runner. It fits the household types on the development departments (2008 rebuilt households),
then the two runs the design asks for beside it (households as recorded in 2018, without the rebuild; and without
households that reported emigrants they did not list), a check with agglomerative clustering, and writes only
aggregate tables: the choice of k, each type's emigration shares with intervals, profiles, schooling, and the type of
each of the 192 answer patterns (no counts).

## File: `src/household_types_run.py` (copy exactly; end the file with a newline)
```python
"""Run Part 3 step 3.4 (design-part3 §3): household types, the runs beside them, and aggregate outputs only."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering

from src import gmm_types as gt
from src import household_types as ht
from src import lca
from src.dataset import DEPT_CODES

SAMPLES = {"desarrollo": False, "prueba": True}


def types_of(fit: dict, counts: np.ndarray, k: int) -> np.ndarray:
    """Type 1..k of each of the 192 patterns: modal class of the fit, numbered by ht.numbering."""
    raw = lca.posterior(ht.X, fit["pi"], fit["theta"]).argmax(axis=1)
    num = ht.numbering(raw, counts, k)
    return np.array([num[int(c)] for c in raw])


def frame_for(df: pd.DataFrame, run: str, version: str, types: np.ndarray, test: set[int],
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
    patterns_csv, test_json, out_dir = argv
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
    (out / "resumen.json").write_text(json.dumps(summary, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.

## Rules
- Only create `src/household_types_run.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_household_types_run.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
