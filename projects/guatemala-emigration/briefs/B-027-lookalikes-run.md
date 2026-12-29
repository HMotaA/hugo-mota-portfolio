# Brief B-027: run the look-alike counts and the decision-4 label (exact-code brief)

## Goal
Create `src/lookalikes_run.py` exactly as written below. The tests in `tests/test_lookalikes_run.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_lookalikes_run.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`.** Do not open other files in `src/`;
  this module only uses, already written: `src/lookalikes.py` (`national`, `high_types`, `expected`,
  `refit_posteriors`, `suppress`, `MIN_SHOWN`), `src/household_types.py` (`X`, `LEVELS`, `pattern_index`,
  `pattern_counts`, `numbering`), `src/lca.py` (`fit`, `posterior`), `src/gmm_types.py` (`child_seed`, `KS`,
  `N_INIT`), `src/themes.py` (`build_indices`, `load_config`) and `src/dataset.py` (`DEPT_CODES`).
- **Do not run the module on real data** (`python -m src.lookalikes_run ...`); the judge runs it.

## Context
Step 3.6. Household types whose emigration share is clearly above the development average are "high-emigration"
types. This runner labels them (decision 4: a rural profile in municipalities with lower 2002 schooling), then counts
per municipality the households **without** an emigrant that belong to those types, as expected counts with
intervals from the bootstrap refits. Small counts are hidden. Only aggregates are written.

## File: `src/lookalikes_run.py` (copy exactly; end the file with a newline)
```python
"""Step 3.6 runner: high-emigration household types, the decision-4 label and look-alike counts (aggregates only)."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src import gmm_types as gt
from src import household_types as ht
from src import lca
from src import lookalikes as la
from src.dataset import DEPT_CODES
from src.themes import build_indices, load_config


def type_posterior(fit: dict, counts: np.ndarray, k: int) -> np.ndarray:
    """Return the 192 x k posterior with column t-1 for type t (raw classes renumbered by ht.numbering)."""
    post = lca.posterior(ht.X, fit["pi"], fit["theta"])
    num = ht.numbering(post.argmax(axis=1), counts, k)
    out = np.zeros_like(post)
    for c, t in num.items():
        out[:, t - 1] = post[:, c]
    return out


def profile(df: pd.DataFrame, types: np.ndarray, dev: set[int], edu: pd.Series) -> pd.DataFrame:
    """Per type (modal class), development 2008 households: count, rural share, household-weighted 2002 Education."""
    g = df[(df["version"] == "2008") & (df["size_b"] != "0") & df["dep"].isin(dev)]
    t = types[ht.pattern_index(g)]
    w = g["hogares"].to_numpy(float)
    rural = (g["area"] == 2).to_numpy()
    e = g["muni_2002"].map(edu).to_numpy(float)
    rows = [{"tipo": int(k), "hogares": int(w[t == k].sum()),
             "rural": float(w[(t == k) & rural].sum() / w[t == k].sum()),
             "educacion_2002": float((w * e)[t == k].sum() / w[t == k].sum())} for k in sorted(set(t))]
    return pd.DataFrame(rows)


def label(prof: pd.DataFrame, high: list[int], rural: float, edu: float) -> pd.DataFrame:
    """Add alta (a high-emigration type) and califica (alta, rural share above `rural`, Education below `edu`)."""
    out = prof.copy()
    out["alta"] = out["tipo"].isin(high)
    out["califica"] = out["alta"] & (out["rural"] > rural) & (out["educacion_2002"] < edu)
    return out


def table(point: pd.DataFrame, refits: list[pd.DataFrame], high: list[int], munis: list[int]) -> pd.DataFrame:
    """Long table muni_2002, tipo ('total' or the type), parecidos, ic_inf, ic_sup; hidden cells all empty.

    Point and refit counts are pivoted to municipalities x [high types..., total] (missing = 0); the interval is the
    2.5 and 97.5 percentiles over refits; la.suppress with MIN_SHOWN hides cells on the point values.
    """
    cols = [str(t) for t in high] + ["total"]

    def wide(frame: pd.DataFrame) -> pd.DataFrame:
        w = frame.pivot_table(index="muni_2002", columns="tipo", values="parecidos", aggfunc="sum", fill_value=0.0)
        w.columns = [str(c) for c in w.columns]
        w = w.reindex(index=munis, columns=cols[:-1], fill_value=0.0)
        return w.assign(total=w.sum(axis=1))

    p = wide(point)
    stack = np.stack([wide(r).to_numpy() for r in refits])
    lo = pd.DataFrame(np.percentile(stack, 2.5, axis=0), index=p.index, columns=cols)
    hi = pd.DataFrame(np.percentile(stack, 97.5, axis=0), index=p.index, columns=cols)
    shown = la.suppress(p, la.MIN_SHOWN).notna()
    long = []
    for frame, name in ((p, "parecidos"), (lo, "ic_inf"), (hi, "ic_sup")):
        s = frame.where(shown).stack(future_stack=True).rename(name)
        long.append(s)
    out = pd.concat(long, axis=1).reset_index()
    out.columns = ["muni_2002", "tipo", "parecidos", "ic_inf", "ic_sup"]
    return out


def main(argv: list[str]) -> int:
    """CLI: patterns_csv dataset_dev_csv themes_json test_json types_dir out_dir; development departments only.

    Writes the type labels (tipos_alta.csv), the look-alike table (parecidos_municipio.csv) and resumen.json.
    """
    patterns_csv, dataset_csv, themes_json, test_json, types_dir, out_dir = argv
    df = pd.read_csv(patterns_csv, dtype={"version": str, "size_b": str, "kids_b": str, "old_b": str})
    names = json.loads(Path(test_json).read_text(encoding="utf-8"))["test_departments"]
    dev = set(DEPT_CODES.values()) - {DEPT_CODES[n] for n in names}
    data = pd.read_csv(dataset_csv)
    idx, _ = build_indices(data, load_config(Path(themes_json)), pd.Series(True, index=data.index))
    edu = idx.set_index("muni_2002")["Education"]
    k = json.loads((Path(types_dir) / "resumen.json").read_text(encoding="utf-8"))["k"]
    counts = ht.pattern_counts(df, "2008", dev, False)
    fit = lca.fit(ht.X, counts, ht.LEVELS, k, np.random.default_rng(gt.child_seed(3, k - 1, len(gt.KS))), gt.N_INIT)
    post = type_posterior(fit, counts, k)
    types = post.argmax(axis=1) + 1
    nat = la.national(df, dev)
    high = la.high_types(pd.read_csv(Path(types_dir) / "cuotas.csv"), nat["cuota"])
    prof = profile(df, types, dev, edu)
    w = df[(df["version"] == "2008") & (df["size_b"] != "0") & df["dep"].isin(dev)]
    edu_nat = float((w["hogares"] * w["muni_2002"].map(edu)).sum() / w["hogares"].sum())
    lab = label(prof, high, nat["rural"], edu_nat)
    rows = df[df["dep"].isin(dev)]
    munis = sorted(int(m) for m in w["muni_2002"].unique())
    if high:
        point = la.expected(rows, post, high, ["muni_2002"])
        refits = [la.expected(rows, p, high, ["muni_2002"]) for p in la.refit_posteriors(counts, k, types - 1)]
        tab = table(point, refits, high, munis)
        totals = [float(point["parecidos"].sum())] + [float(r["parecidos"].sum()) for r in refits]
    else:
        tab = pd.DataFrame(columns=["muni_2002", "tipo", "parecidos", "ic_inf", "ic_sup"])
        totals = [0.0]
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    lab.to_csv(out / "tipos_alta.csv", index=False)
    tab.to_csv(out / "parecidos_municipio.csv", index=False)
    summary = {"k": k, "cuota_nacional": nat["cuota"], "rural_nacional": nat["rural"], "educacion_nacional": edu_nat,
               "tipos_alta": high, "tipos_califican": [int(t) for t in lab.loc[lab["califica"], "tipo"]],
               "parecidos_total": totals[0],
               "parecidos_total_ic": [float(np.percentile(totals[1:], 2.5)), float(np.percentile(totals[1:], 97.5))]
               if len(totals) > 1 else [0.0, 0.0],
               "municipios": len(munis), "celdas_mostradas": int(tab["parecidos"].notna().sum()),
               "celdas_ocultas": int(tab["parecidos"].isna().sum())}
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
- Only create `src/lookalikes_run.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_lookalikes_run.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
