# Brief B-121: style findings in the household modules (exact-code brief, edits to 5 files)

## Goal
Edit the 5 files below exactly as the diff shows. The tests in `tests/test_style_clean.py` must pass. Do not edit
any test.

## Files to read (only these; everything else you need is in this brief)
- `src/rebuild.py`
- `src/person_years.py`
- `src/household_assets.py`
- `src/household_types_run.py`
- `src/lca.py`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/`, `tests/`** or any other file. Never install
  anything.

## Context
M9, clearing the style findings accepted as a baseline on 2026-12-16. The edits give a name to limits written as bare
numbers, and mark with a reason the few lines the rules allow (`# noqa: RULE - reason`). No computation changes: the published numbers must stay exactly as they are.

## The edits (the lines after each `+` replace the lines after each `-`; context lines stay as they are)
```diff
diff --git a/src/household_assets.py b/src/household_assets.py
index 3761d34..650ecb8 100644
--- a/src/household_assets.py
+++ b/src/household_assets.py
@@ -37,7 +37,7 @@ def assets(con: duckdb.DuckDBPyConnection, raw: Path) -> None:
         (SELECT trim(MUNICIPIO)::INT mun, trim(NUM_VIVIENDA)::BIGINT viv, trim(NUM_HOGAR)::INT hog, {items}, {coded}
          FROM read_csv('{raw / "HOGAR_BDP.csv"}', {rb.OPTS})) h LEFT JOIN
         (SELECT trim(MUNICIPIO)::INT mun, trim(NUM_VIVIENDA)::BIGINT viv, {_coded(col, yes, hi, name)}
-         FROM read_csv('{raw / "VIVIENDA_BDP.csv"}', {rb.OPTS})) v USING (mun, viv)""")
+         FROM read_csv('{raw / "VIVIENDA_BDP.csv"}', {rb.OPTS})) v USING (mun, viv)""")  # noqa: S608 - module constants and the raw folder's path
 
 
 def asset_counts(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
@@ -46,7 +46,7 @@ def asset_counts(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
     return con.execute(f"""SELECT dep, area, ident, size_b, kids_b, old_b, count(*) hogares, {sums}
         FROM (SELECT ht.dep, ht.area, ht.ident, {rb.BANDS}, a.* EXCLUDE (mun, viv, hog) FROM ht
               LEFT JOIN (SELECT {rb.KEY}, size, kids, old FROM hy WHERE t = {rb.FIRST}) s USING (mun, viv, hog)
-              JOIN a USING (mun, viv, hog)) GROUP BY ALL ORDER BY ALL""").df()
+              JOIN a USING (mun, viv, hog)) GROUP BY ALL ORDER BY ALL""").df()  # noqa: S608 - module constants only
 
 
 def by_type(counts: pd.DataFrame, patterns: pd.DataFrame, dev: set[int]) -> pd.DataFrame:
@@ -84,7 +84,7 @@ def main(argv: list[str]) -> int:
     out = by_type(asset_counts(con), pd.read_csv(patterns_csv), dev)
     out_csv.parent.mkdir(parents=True, exist_ok=True)
     out.to_csv(out_csv, index=False)
-    print(json.dumps({"hogares": n_h, "desarrollo": int(out.loc[out["tipo"] == "todos", "hogares"].iloc[0])}))
+    print(json.dumps({"hogares": n_h, "desarrollo": int(out.loc[out["tipo"] == "todos", "hogares"].iloc[0])}))  # noqa: T201 - one result line
     return 0
 
 
diff --git a/src/household_types_run.py b/src/household_types_run.py
index 2942b3f..c7f1e1a 100644
--- a/src/household_types_run.py
+++ b/src/household_types_run.py
@@ -24,7 +24,7 @@ def types_of(fit: dict[str, Any], counts: np.ndarray, k: int) -> np.ndarray:
     return np.array([num[int(c)] for c in raw])
 
 
-def frame_for(df: pd.DataFrame, run: str, version: str, types: np.ndarray, test: set[int],
+def frame_for(df: pd.DataFrame, run: str, version: str, types: np.ndarray, test: set[int],  # noqa: PLR0913 - one run's inputs, passed explicitly
               drop_unlisted: bool) -> pd.DataFrame:
     """Per (corrida, tipo, muestra, muni_2002): households, households with an emigrant (lower) and upper bound."""
     g = df[(df["version"] == version) & (df["size_b"] != "0")]
@@ -105,7 +105,7 @@ def main(argv: list[str]) -> int:
                "ari_sin_reconstruccion": lca.weighted_ari(types - 1, types18 - 1, counts.astype(int)),
                "ari_aglomerativo": agglomerative_ari(counts, types - 1, k)}
     (out / "resumen.json").write_text(json.dumps(summary, sort_keys=True) + "\n", encoding="utf-8")
-    print(json.dumps(summary, sort_keys=True))
+    print(json.dumps(summary, sort_keys=True))  # noqa: T201 - one result line
     return 0
 
 
diff --git a/src/lca.py b/src/lca.py
index 4e8c332..e7ea607 100644
--- a/src/lca.py
+++ b/src/lca.py
@@ -48,7 +48,7 @@ def em(x: np.ndarray, counts: np.ndarray, pi: np.ndarray, theta: list[np.ndarray
     return {"ll": path[-1], "pi": pi, "theta": theta, "path": path}
 
 
-def fit(
+def fit(  # noqa: PLR0913 - one run's inputs, passed explicitly
     x: np.ndarray, counts: np.ndarray, levels: list[int], k: int, rng: np.random.Generator, starts: int
 ) -> dict[str, Any]:
     """Best of `starts` EM runs (highest final log-likelihood; the first wins a tie), starts drawn in order from rng."""
diff --git a/src/person_years.py b/src/person_years.py
index be0fe69..0a9a99b 100644
--- a/src/person_years.py
+++ b/src/person_years.py
@@ -40,7 +40,7 @@ def cells(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
         ELSE '7+' END size_b, CASE WHEN hy.kids = 0 THEN '0' WHEN hy.kids <= 2 THEN '1-2' ELSE '3+' END kids_b,
         ht.school, ht.unlisted, count(*)::BIGINT py, sum(py.ev)::BIGINT ev
     FROM py JOIN ht USING (mun, viv, hog) JOIN hy USING (mun, viv, hog, t) GROUP BY ALL
-    ORDER BY ALL""")
+    ORDER BY ALL""")  # noqa: S608 - module constants only
     py, ev, n = con.execute("SELECT sum(py), sum(ev), count(*) FROM c").fetchall()[0]
     return {"persona_anios": int(py), "eventos": int(ev), "celdas": int(n)}
 
@@ -97,7 +97,7 @@ def main(argv: list[str]) -> int:
         summary[f"b_{i:02d}"] = {**cells(con), **info}
         write(con, out / f"cells_b_{i:02d}.parquet")
     (out / "resumen.json").write_text(json.dumps(summary, sort_keys=True) + "\n", encoding="utf-8")
-    print(json.dumps(summary["a"], sort_keys=True))
+    print(json.dumps(summary["a"], sort_keys=True))  # noqa: T201 - one result line
     return 0
 
 
diff --git a/src/rebuild.py b/src/rebuild.py
index 4ddca31..951146f 100644
--- a/src/rebuild.py
+++ b/src/rebuild.py
@@ -23,16 +23,16 @@ def load(con: duckdb.DuckDBPyConnection, raw: Path, crosswalk: Path) -> None:
     con.execute(f"""CREATE OR REPLACE TABLE p AS SELECT trim(MUNICIPIO)::INT mun, trim(NUM_VIVIENDA)::BIGINT viv,
         trim(NUM_HOGAR)::INT hog, trim(PCP5)::INT pcp5, trim(PCP6)::INT sex, trim(PCP7)::INT age,
         trim(PCP12)::INT pcp12, try_cast(trim(PCP15) AS INT) pcp15, try_cast(trim(PCP17_A) AS INT) pcp17a
-        FROM read_csv('{raw / "PERSONA - BDP.csv"}', {OPTS}) WHERE trim(PCP5) <> '15'""")
+        FROM read_csv('{raw / "PERSONA - BDP.csv"}', {OPTS}) WHERE trim(PCP5) <> '15'""")  # noqa: S608 - module constants and the raw folder's path
     con.execute(f"""CREATE OR REPLACE TABLE h AS SELECT t.mun, t.viv, t.hog, t.area, t.pei1,
         coalesce(t.pei2, 0) pei2, coalesce(t.pei2e, 0) pei2e, coalesce(xw.parent, t.mun) muni_2002,
         coalesce(xw.parent, t.mun) // 100 dep FROM (SELECT trim(MUNICIPIO)::INT mun, trim(NUM_VIVIENDA)::BIGINT viv,
         trim(NUM_HOGAR)::INT hog, trim(AREA)::INT area, try_cast(trim(PEI1) AS INT) pei1,
         try_cast(trim(PEI2) AS INT) pei2, try_cast(trim(PEI2_E) AS INT) pei2e
-        FROM read_csv('{raw / "HOGAR_BDP.csv"}', {OPTS})) t LEFT JOIN xw USING (mun)""")
+        FROM read_csv('{raw / "HOGAR_BDP.csv"}', {OPTS})) t LEFT JOIN xw USING (mun)""")  # noqa: S608 - module constants and the raw folder's path
     con.execute(f"""CREATE OR REPLACE TABLE m AS SELECT trim(MUNICIPIO)::INT mun, trim(NUM_VIVIENDA)::BIGINT viv,
         trim(NUM_HOGAR)::INT hog, trim(PEI3)::INT sex, trim(PEI4)::INT age, trim(PEI5)::INT yr
-        FROM read_csv('{raw / "MIGRACION_BDP.csv"}', {OPTS})""")
+        FROM read_csv('{raw / "MIGRACION_BDP.csv"}', {OPTS})""")  # noqa: S608 - module constants and the raw folder's path
 
 
 def household_traits(con: duckdb.DuckDBPyConnection) -> None:
@@ -55,7 +55,7 @@ def household_traits(con: duckdb.DuckDBPyConnection) -> None:
         (coalesce(em.n08, 0) > 0 OR (h.pei1 = 1 AND (coalesce(em.nunk, 0) > 0 OR h.pei2 > h.pei2e)))::INT upper,
         (h.pei2 > h.pei2e)::INT unlisted
     FROM h JOIN head USING (mun, viv, hog) LEFT JOIN win USING (mun, viv, hog) LEFT JOIN sch USING (mun, viv, hog)
-    LEFT JOIN em USING (mun, viv, hog)""")
+    LEFT JOIN em USING (mun, viv, hog)""")  # noqa: S608 - module constants only
 
 
 def members_at(con: duckdb.DuckDBPyConnection, added_back: bool = True) -> None:
@@ -69,7 +69,7 @@ def members_at(con: duckdb.DuckDBPyConnection, added_back: bool = True) -> None:
         ppl AS (SELECT {KEY}, t, age - ({LAST} - t) a FROM p, yrs WHERE age - ({LAST} - t) >= 0)
         SELECT {KEY}, t, count(ppl.a) size, count(ppl.a) FILTER (WHERE ppl.a < 10) kids,
             count(ppl.a) FILTER (WHERE ppl.a >= 60) old
-        FROM (SELECT {KEY}, t FROM ht, yrs) hh LEFT JOIN ppl USING (mun, viv, hog, t) GROUP BY ALL""")
+        FROM (SELECT {KEY}, t FROM ht, yrs) hh LEFT JOIN ppl USING (mun, viv, hog, t) GROUP BY ALL""")  # noqa: S608 - module constants only
         return
     con.execute(f"""CREATE OR REPLACE TABLE hy AS
     WITH yrs AS (SELECT range::INT t FROM range({FIRST}, {LAST + 1})),
@@ -78,7 +78,7 @@ def members_at(con: duckdb.DuckDBPyConnection, added_back: bool = True) -> None:
             SELECT {KEY}, t, age - (yr - t) a FROM m, yrs WHERE yr BETWEEN {FIRST} AND {LAST} AND yr >= t
             AND age - (yr - t) >= 0)
     SELECT {KEY}, t, count(*) size, count(*) FILTER (WHERE a < 10) kids, count(*) FILTER (WHERE a >= 60) old
-    FROM ppl GROUP BY ALL""")
+    FROM ppl GROUP BY ALL""")  # noqa: S608 - module constants only
 
 
 BANDS = """CASE WHEN coalesce(size, 0) = 0 THEN '0' WHEN size <= 2 THEN '1-2' WHEN size <= 4 THEN '3-4'
@@ -90,10 +90,10 @@ BANDS = """CASE WHEN coalesce(size, 0) = 0 THEN '0' WHEN size <= 2 THEN '1-2' WH
 def pattern_counts(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
     """Household counts by every COLUMNS key: version '2008' (rebuilt) and '2018' (members as recorded, no rebuild)."""
     con.execute(f"""CREATE OR REPLACE TABLE now AS SELECT {KEY}, count(*) size, count(*) FILTER (WHERE age < 10) kids,
-        count(*) FILTER (WHERE age >= 60) old FROM p GROUP BY ALL""")
+        count(*) FILTER (WHERE age >= 60) old FROM p GROUP BY ALL""")  # noqa: S608 - module constants only
     keys = "muni_2002, dep, area, ident, size_b, kids_b, old_b, school, any08, upper, unlisted"
     q = f"""SELECT '{{v}}' version, {keys}, count(*) hogares FROM (SELECT ht.*, {BANDS} FROM ht
-        LEFT JOIN (SELECT {KEY}, size, kids, old FROM {{src}}) s USING (mun, viv, hog)) GROUP BY ALL"""
+        LEFT JOIN (SELECT {KEY}, size, kids, old FROM {{src}}) s USING (mun, viv, hog)) GROUP BY ALL"""  # noqa: S608 - module constants only
     old = q.replace("{v}", "2008").replace("{src}", f"hy WHERE t = {FIRST}")
     new = q.replace("{v}", "2018").replace("{src}", "now")
     df = con.execute(f"{old} UNION ALL {new}").df()
@@ -111,7 +111,7 @@ def main(argv: list[str]) -> int:
     df = pattern_counts(con)
     out.parent.mkdir(parents=True, exist_ok=True)
     df.to_csv(out, index=False)
-    print(df.groupby("version")["hogares"].sum().to_dict())
+    print(df.groupby("version")["hogares"].sum().to_dict())  # noqa: T201 - one result line
     return 0
 
 
```

Reference ran: `.venv/bin/python -m pytest -q` (1362 of 1362), 2026-12-23.

## Known pitfalls
- Each `# noqa: RULE - reason` comment is copied whole, on the line the diff shows, with two spaces before the `#`.
- Never add another `# noqa` or `# type: ignore`, and never change a formula, a query or a docstring.
- In a query that spans several lines, the `# noqa` comment goes after the closing quotes on the last line, never inside
  the query text.
- Copy every line exactly; keep each file's final newline.

## How to work
- Small, targeted edits with the edit tool, one file after another; never rewrite a whole file. Run commands from the
  current folder; don't `cd`.
- Never run the full test suite; the judge does. Never create a test or probe file.

## Rules
- Only edit `src/rebuild.py`, `src/person_years.py`, `src/household_assets.py`, `src/household_types_run.py`, `src/lca.py`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m pytest -q tests/test_style_clean.py tests/test_rebuild.py tests/test_person_years.py tests/test_household_assets.py tests/test_household_types_run.py tests/test_lca.py && .venv/bin/python scripts/quality_ratchet.py && .venv/bin/python -m ruff check src --select E,F,W,I,B,UP,D --ignore D203,D213,D100,D104`
