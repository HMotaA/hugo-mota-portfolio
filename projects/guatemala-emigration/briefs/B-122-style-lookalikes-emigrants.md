# Brief B-122: style findings in the look-alike, emigrant and remittance modules (exact-code brief, edits to 4 files)

## Goal
Edit the 4 files below exactly as the diff shows. The tests in `tests/test_style_clean.py` must pass. Do not edit
any test.

## Files to read (only these; everything else you need is in this brief)
- `src/lookalikes.py`
- `src/lookalikes_run.py`
- `src/emigrant_tables.py`
- `src/remittances.py`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/`, `tests/`** or any other file. Never install
  anything.

## Context
M9, clearing the style findings accepted as a baseline on 2026-12-16. The edits give a name to limits written as bare
numbers, and mark with a reason the few lines the rules allow (`# noqa: RULE - reason`). No computation changes: the published numbers must stay exactly as they are.

## The edits (the lines after each `+` replace the lines after each `-`; context lines stay as they are)
```diff
diff --git a/src/emigrant_tables.py b/src/emigrant_tables.py
index 4091dd8..c6776e2 100644
--- a/src/emigrant_tables.py
+++ b/src/emigrant_tables.py
@@ -8,8 +8,10 @@ import numpy as np
 import pandas as pd
 
 from src.dataset import DEPT_CODES
+from src.emigrant_years import FIRST_YEAR, LAST_YEAR, NOT_DECLARED
 
 MIN_CELL = 10
+SPLIT_YEAR = 2012
 AGE_BANDS = ["<15", "15-17", "18-29", "30-44", "45+"]
 PERIODS = ["2008-2012", "2013-2018", "no_declarado"]
 TABLES = {"sexo_edad": ["sexo", "edad"], "departamento": ["departamento"], "area": ["area"]}
@@ -19,9 +21,9 @@ def load(path: Path, depts: set[int]) -> pd.DataFrame:
     """Load emigrants of `depts` who left 2008-2018 or in year 9999: sexo, edad band, departamento, area, periodo."""
     m = pd.read_csv(path, usecols=["DEPARTAMENTO", "AREA", "PEI3", "PEI4", "PEI5"], dtype="int64",
                     encoding="utf-8-sig")
-    m = m[m["DEPARTAMENTO"].isin(depts) & (m["PEI5"].between(2008, 2018) | (m["PEI5"] == 9999))]
+    m = m[m["DEPARTAMENTO"].isin(depts) & (m["PEI5"].between(FIRST_YEAR, LAST_YEAR) | (m["PEI5"] == NOT_DECLARED))]
     edad = pd.cut(m["PEI4"], [-1, 14, 17, 29, 44, np.inf], labels=AGE_BANDS).astype(str)
-    periodo = np.select([m["PEI5"] <= 2012, m["PEI5"] <= 2018], PERIODS[:2], PERIODS[2])
+    periodo = np.select([m["PEI5"] <= SPLIT_YEAR, m["PEI5"] <= LAST_YEAR], PERIODS[:2], PERIODS[2])
     return pd.DataFrame({"sexo": m["PEI3"].map({1: "hombre", 2: "mujer"}), "edad": edad,
                          "departamento": m["DEPARTAMENTO"], "area": m["AREA"].map({1: "urbana", 2: "rural"}),
                          "periodo": periodo}).reset_index(drop=True)
@@ -32,7 +34,7 @@ def crosstab(df: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
 
     Rows follow AGE_BANDS order for `edad` and sorted order for every other key.
     """
-    t = df.groupby(keys + ["periodo"]).size().unstack("periodo", fill_value=0)
+    t = df.groupby([*keys, "periodo"]).size().unstack("periodo", fill_value=0)
     levels = [AGE_BANDS if k == "edad" else sorted(df[k].unique()) for k in keys]
     full = pd.MultiIndex.from_product(levels, names=keys) if len(keys) > 1 else pd.Index(levels[0], name=keys[0])
     return t.reindex(index=full, columns=PERIODS, fill_value=0).astype("int64")
@@ -74,7 +76,7 @@ def main(argv: list[str]) -> int:
         t = suppress(crosstab(df, keys))
         hidden[name] = int(t.isna().sum().sum())
         t.reset_index().to_csv(out / f"emigrantes_{name}.csv", index=False)
-    print(json.dumps({"emigrantes": len(df), "celdas_ocultas": hidden}, sort_keys=True))
+    print(json.dumps({"emigrantes": len(df), "celdas_ocultas": hidden}, sort_keys=True))  # noqa: T201 - one result line
     return 0
 
 
diff --git a/src/lookalikes.py b/src/lookalikes.py
index d4ea97c..028c56d 100644
--- a/src/lookalikes.py
+++ b/src/lookalikes.py
@@ -9,6 +9,7 @@ from src import household_types as ht
 from src import lca
 
 MIN_SHOWN = 50
+RURAL = 2
 
 
 def national(df: pd.DataFrame, dev: set[int]) -> dict[str, float]:
@@ -16,7 +17,7 @@ def national(df: pd.DataFrame, dev: set[int]) -> dict[str, float]:
     g = df[(df["version"] == "2008") & (df["size_b"] != "0") & df["dep"].isin(dev)]
     n = g["hogares"].sum()
     return {"cuota": float((g["any08"] * g["hogares"]).sum() / n),
-            "rural": float(g.loc[g["area"] == 2, "hogares"].sum() / n)}
+            "rural": float(g.loc[g["area"] == RURAL, "hogares"].sum() / n)}
 
 
 def high_types(cuotas: pd.DataFrame, share: float) -> list[int]:
@@ -60,7 +61,7 @@ def expected(rows: pd.DataFrame, post_types: np.ndarray, high: list[int], keys:
     g = rows[(rows["version"] == "2008") & (rows["size_b"] != "0") & (rows["upper"] == 0)]
     idx = ht.pattern_index(g)
     parts = [g[keys].assign(tipo=t, parecidos=g["hogares"].to_numpy() * post_types[idx, t - 1]) for t in high]
-    return pd.concat(parts, ignore_index=True).groupby(keys + ["tipo"], as_index=False)["parecidos"].sum()
+    return pd.concat(parts, ignore_index=True).groupby([*keys, "tipo"], as_index=False)["parecidos"].sum()
 
 
 def suppress(t: pd.DataFrame, minimum: float) -> pd.DataFrame:
diff --git a/src/lookalikes_run.py b/src/lookalikes_run.py
index 3047c76..4a49846 100644
--- a/src/lookalikes_run.py
+++ b/src/lookalikes_run.py
@@ -31,7 +31,7 @@ def profile(df: pd.DataFrame, types: np.ndarray, dev: set[int], edu: pd.Series)
     g = df[(df["version"] == "2008") & (df["size_b"] != "0") & df["dep"].isin(dev)]
     t = types[ht.pattern_index(g)]
     w = g["hogares"].to_numpy(float)
-    rural = (g["area"] == 2).to_numpy()
+    rural = (g["area"] == la.RURAL).to_numpy()
     e = g["muni_2002"].map(edu).to_numpy(float)
     rows = [{"tipo": int(k), "hogares": int(w[t == k].sum()),
              "rural": float(w[(t == k) & rural].sum() / w[t == k].sum()),
@@ -120,7 +120,7 @@ def main(argv: list[str]) -> int:
                "municipios": len(munis), "celdas_mostradas": int(tab["parecidos"].notna().sum()),
                "celdas_ocultas": int(tab["parecidos"].isna().sum())}
     (out / "resumen.json").write_text(json.dumps(summary, sort_keys=True) + "\n", encoding="utf-8")
-    print(json.dumps(summary, sort_keys=True))
+    print(json.dumps(summary, sort_keys=True))  # noqa: T201 - one result line
     return 0
 
 
diff --git a/src/remittances.py b/src/remittances.py
index fbd888c..b1b8148 100644
--- a/src/remittances.py
+++ b/src/remittances.py
@@ -12,6 +12,8 @@ from src.target2018 import parent_codes
 
 MIN_CELL = 10
 MIN_BASE = 1000
+NO = 2
+N_ARGS = 4
 Z95 = 1.959963984540054
 COLUMNS = ["muni_2002", "departamento", "conjunto", "hogares_base", "si", "no_declarado", "cuota", "ic_inf", "ic_sup",
            "mostrado"]
@@ -31,7 +33,7 @@ def by_municipality(h: pd.DataFrame, parents: dict[int, int]) -> pd.DataFrame:
     df = pd.DataFrame({"muni_2002": h["muni"].map(lambda x: parents.get(x, x)).astype("int64"),
                        "pch15": h["pch15"].to_numpy()})
     df["si"] = (df["pch15"] == 1).astype("int64")
-    df["no"] = (df["pch15"] == 2).astype("int64")
+    df["no"] = (df["pch15"] == NO).astype("int64")
     df["no_declarado"] = (df["pch15"] == 0).astype("int64")
     c = df.groupby("muni_2002", sort=True)[["si", "no", "no_declarado"]].sum().reset_index()
     c["departamento"] = (c["muni_2002"] // 100).astype("int64")
@@ -80,7 +82,7 @@ def publish(c: pd.DataFrame, test_depts: set[int]) -> pd.DataFrame:
 
 def main(argv: list[str]) -> int:
     """CLI: hogar_csv crosswalk_csv test_json out_dir; writes remesas_municipio.csv and resumen.json; prints totals."""
-    if len(argv) != 4:
+    if len(argv) != N_ARGS:
         raise ValueError("usage: remittances hogar_csv crosswalk_csv test_json out_dir")
     hogar_csv, crosswalk_csv, test_json, out_dir = argv
     names = json.loads(Path(test_json).read_text(encoding="utf-8"))["test_departments"]
@@ -94,7 +96,7 @@ def main(argv: list[str]) -> int:
                "hogares_no_declarado": int(c["no_declarado"].sum()), "municipios": len(t),
                "municipios_mostrados": int(t["mostrado"].sum())}
     (out / "resumen.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
-    print(json.dumps(summary))
+    print(json.dumps(summary))  # noqa: T201 - one result line
     return 0
 
 
```

Reference ran: `.venv/bin/python -m pytest -q` (1362 of 1362), 2026-12-23.

## Known pitfalls
- Each `# noqa: RULE - reason` comment is copied whole, on the line the diff shows, with two spaces before the `#`.
- Never add another `# noqa` or `# type: ignore`, and never change a formula, a query or a docstring.
- Copy every line exactly; keep each file's final newline.

## How to work
- Small, targeted edits with the edit tool, one file after another; never rewrite a whole file. Run commands from the
  current folder; don't `cd`.
- Never run the full test suite; the judge does. Never create a test or probe file.

## Rules
- Only edit `src/lookalikes.py`, `src/lookalikes_run.py`, `src/emigrant_tables.py`, `src/remittances.py`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m pytest -q tests/test_style_clean.py tests/test_lookalikes.py tests/test_lookalikes_run.py tests/test_emigrant_tables.py tests/test_remittances.py && .venv/bin/python scripts/quality_ratchet.py && .venv/bin/python -m ruff check src --select E,F,W,I,B,UP,D --ignore D203,D213,D100,D104`
