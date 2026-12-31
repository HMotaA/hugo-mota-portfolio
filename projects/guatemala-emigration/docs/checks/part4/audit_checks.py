"""Part 4 ds-audit checks (descriptive, computed after; 2026-12-14). Aggregates only are printed.

A1: refit the final model once and compare with sealed/part4/final_a1/final_p.npy. A2: observed totals by DuckDB on
the cells file; the amended map applied by hand to R's raw predictions. B1: development + locked = run (a) totals.
C6: the pooled map with each department's fold left out. D2: naive held-out baselines (descriptive, computed after).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json
import os
import tempfile

import duckdb
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.special import expit, logit

sys.path.insert(0, ".")
from src import part4_data as p4
from src import part4_final as fn
from src import part4_outputs as po

CODES = json.loads(Path("reports/part4_bloqueados/bloqueados.json").read_text(encoding="utf-8"))["departamentos"]
A, B = fn.pooled_map("logistica", Path("sealed/part4/bakeoff"))
print(f"pooled map a={A:.6f} b={B:.6f}")

# A2: observed totals by another path
q = duckdb.sql(f"""SELECT sum(py)::BIGINT py, sum(ev)::BIGINT ev, count(*) FILTER (WHERE true) n
    FROM (SELECT dep, muni_2002, sex, age_b, t, area, ident, size_b, kids_b, sum(py) py, sum(ev) ev
          FROM 'sealed/person_years/cells_a.parquet' WHERE dep NOT IN ({",".join(map(str, CODES))}) GROUP BY ALL)
    WHERE t <= 2017""").fetchall()[0]
print("A2 window 2008-2017 development: person-years", q[0], "events", q[1])
q2 = duckdb.sql(f"""SELECT dep IN ({",".join(map(str, CODES))}) locked, sum(py)::BIGINT, sum(ev)::BIGINT
    FROM 'sealed/person_years/cells_a.parquet' GROUP BY 1 ORDER BY 1""").fetchall()
print("B1 all years, development / locked (person-years, events):", q2)
raw = pd.read_csv("sealed/part4/final_a1/final/pred.csv")["p"].to_numpy()
mine = expit(A + B * logit(np.clip(raw, 1e-12, 1 - 1e-12)))
fp = np.load("sealed/part4/final_a1/final_p.npy")
print("A2 map by hand vs final_p.npy: max abs diff", float(np.max(np.abs(mine - fp))))

frame = po.dev_frame("sealed/person_years/cells_a.parquet", "data/derived/dataset_dev.csv",
                     "data/derived/geo_2002.csv", "config/themes.json", "config/test_departments.json", p4.CORE, False)
w = (frame["t"] <= 2017).to_numpy()
print("A2 expected events 2008-2017 from final_p:", round(float((fp[w] * frame["py"].to_numpy()[w]).sum())))

# A1: one fresh refit of the final model
if os.environ.get("REFIT") == "1":
    with tempfile.TemporaryDirectory() as tmp:
        p = fn.fit_full("logistica", frame, frame, p4.CORE, Path(tmp) / "fit")
    again = expit(A + B * logit(np.clip(p, 1e-12, 1 - 1e-12)))
    print("A1 refit vs final_p: identical", bool(np.array_equal(again, fp)), "max abs diff", float(np.max(np.abs(again - fp))))

# C6 and D2 on the held-out folds
folds = pd.concat([pd.read_parquet(f) for f in plain_errors.files("sealed/part4/bakeoff", "fold_*.parquet")])
for dep in sorted(folds["dep"].unique()):
    d = folds[folds["dep"] != dep]
    lp = logit(np.clip(d["logistica"].to_numpy(float), 1e-12, 1 - 1e-12))
    r = sm.GLM(np.column_stack([d["ev"], d["py"] - d["ev"]]), sm.add_constant(lp), family=sm.families.Binomial()).fit()
    a, b = r.params
    e = float((expit(a + b * logit(np.clip(raw[w], 1e-12, 1 - 1e-12))) * frame["py"].to_numpy()[w]).sum())
    print(f"C6 map without dep {int(dep):2d}: a={a:.3f} b={b:.3f} expected 2008-2017 {e:,.0f}")


def ll(p: np.ndarray, d: pd.DataFrame) -> float:
    """Pooled log loss per person-year."""
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return float(-(d["ev"] * np.log(p) + (d["py"] - d["ev"]) * np.log(1 - p)).sum() / d["py"].sum())


tot = folds.groupby("dep")[["ev", "py"]].sum()
base = folds["dep"].map(lambda k: (tot["ev"].sum() - tot.loc[k, "ev"]) / (tot["py"].sum() - tot.loc[k, "py"]))
g = folds.groupby(["dep", "sex", "age_b"])[["ev", "py"]].sum()
ga = g.groupby(["sex", "age_b"]).sum()
key = list(zip(folds["dep"], folds["sex"], folds["age_b"], strict=True))
sa = [(ga.loc[(s, a), "ev"] - g.loc[(k, s, a), "ev"]) / (ga.loc[(s, a), "py"] - g.loc[(k, s, a), "py"]) for k, s, a in key]
print(f"D2 held-out log loss: overall rate {ll(base.to_numpy(float), folds):.6f}; "
      f"sex x age rate {ll(np.array(sa, float), folds):.6f}; logistic raw {ll(folds['logistica'].to_numpy(float), folds):.6f}")
