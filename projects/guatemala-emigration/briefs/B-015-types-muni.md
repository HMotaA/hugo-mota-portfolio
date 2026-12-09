# Brief B-015: municipality types and their shares (exact-code brief: the rule is pre-registered)

## Goal
Create `src/types_muni.py` exactly as written below. The tests in `tests/test_types_muni.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_types_muni.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/` or any file in `src/`.**

## Context
Part 3 groups the 266 development municipalities into types from 11 standardised 2002 inputs, using the rule in
src/gmm_types.py (already written; imported below). Each type's 2018 emigration share is computed afterwards, with
an interval. The 65 test municipalities are assigned to types after the fit and shown apart. It reuses existing
functions from src/ (imported below); do not change them.

## File: `src/types_muni.py` (copy exactly; end the file with a newline)
```python
"""Municipality types (plan §6, docs/design-part3.md §2): mixture on 11 standardised 2002 inputs; shares afterwards."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src import gmm_types as gt
from src import predict_base as pb
from src.dataset import DEPT_CODES
from src.step9 import test_frames
from src.themes import load_config

INPUTS = ["Services", "Housing", "Education", "Farm", "Labour", "Age", "Urban__urbana", "Identity__maya",
          "Identity__idioma_maya", "dist_capital_km", "dist_frontera_mx_km"]
MIN_MUNIS = 15
N_SHARE = 2000


def numbering(labels: np.ndarray, urban: np.ndarray) -> dict[int, int]:
    """Map raw labels to type numbers 1..k by descending mean urban input, ties broken by the raw label."""
    means = {int(lab): float(urban[labels == lab].mean()) for lab in np.unique(labels)}
    order = sorted(means, key=lambda lab: (-means[lab], lab))
    return {lab: i + 1 for i, lab in enumerate(order)}


def shares(df: pd.DataFrame) -> pd.DataFrame:
    """Per (type, sample): municipalities, mean earlier rate, household-weighted 2018 share, 95% bootstrap interval."""
    groups = sorted(df.groupby(["tipo", "muestra"]).groups)
    rows = []
    for i, (t, s) in enumerate(groups):
        g = df[(df["tipo"] == t) & (df["muestra"] == s)]
        y, n = g["y"].to_numpy(), g["n"].to_numpy()
        rng = np.random.default_rng(gt.child_seed(2, i, len(groups)))
        boot = []
        for _ in range(N_SHARE):
            idx = rng.integers(0, len(g), len(g))
            boot.append(y[idx].sum() / n[idx].sum())
        lo, hi = np.quantile(boot, [0.025, 0.975])
        rows.append({"tipo": int(t), "muestra": s, "municipios": len(g),
                     "emig_previa_media": float(g[pb.EARLIER].mean()), "cuota_2018": float(y.sum() / n.sum()),
                     "ic_inf": float(lo), "ic_sup": float(hi)})
    return pd.DataFrame(rows)


def profiles(x: np.ndarray, types: np.ndarray) -> pd.DataFrame:
    """Mean of each standardised input per type (development rows), types in ascending order."""
    out = pd.DataFrame(x, columns=INPUTS).assign(tipo=types).groupby("tipo")[INPUTS].mean()
    return out.reset_index()


def main(argv: list[str]) -> int:
    """CLI: dataset_all geo themes test_json out_dir; writes the k table, types, assignment and a summary."""
    data_csv, geo_csv, themes_json, test_json, out_dir = argv
    names = json.loads(Path(test_json).read_text(encoding="utf-8"))["test_departments"]
    codes = {DEPT_CODES[name] for name in names}
    tr, te = test_frames(pd.read_csv(data_csv), pd.read_csv(geo_csv), load_config(Path(themes_json)), codes)
    xtr, xte = pb.standardise(tr, te, INPUTS)
    bic = gt.bic_path(xtr)
    models, ari, sizes = {}, {}, {}
    for k in gt.CANDIDATES:
        models[k] = gt.fit_gmm(xtr, k, gt.child_seed(0, k - 1, len(gt.KS)), gt.N_INIT)
        lab = models[k].predict(xtr)
        sizes[k] = int(np.bincount(lab, minlength=k).min())
        ari[k] = gt.stability(xtr, k, lab)
    choice = gt.choose_k(bic, ari, sizes, MIN_MUNIS)
    model = models[choice["k"]]
    raw_tr, raw_te = model.predict(xtr), model.predict(xte)
    num = numbering(raw_tr, xtr[:, INPUTS.index("Urban__urbana")])
    t_tr = np.array([num[int(v)] for v in raw_tr])
    t_te = np.array([num.get(int(v), 0) for v in raw_te])
    cols = ["muni_2002", "departamento", pb.EARLIER, "y", "n"]
    df = pd.concat([tr[cols].assign(muestra="desarrollo", tipo=t_tr), te[cols].assign(muestra="prueba", tipo=t_te)],
                   ignore_index=True)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(choice["filas"]).to_csv(out / "seleccion_k.csv", index=False)
    shares(df).to_csv(out / "cuotas.csv", index=False)
    profiles(xtr, t_tr).to_csv(out / "perfiles.csv", index=False)
    df[["muni_2002", "departamento", "muestra", "tipo"]].to_csv(out / "asignacion.csv", index=False)
    summary = {"k": choice["k"], "estable": choice["estable"]}
    (out / "resumen.json").write_text(json.dumps(summary, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.
- Do not run `python -m` on any module in `src/`; the judge runs the full data.

## Rules
- Only create `src/types_muni.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_types_muni.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
