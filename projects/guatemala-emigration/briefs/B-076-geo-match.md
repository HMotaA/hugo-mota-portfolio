# Brief B-076: match municipal polygons to the 2002 municipalities (exact-code brief, one new file)

## Goal
Create `src/geo_match.py` with exactly the code below. The tests in `tests/test_geo_match.py` must pass. Do not edit
any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_geo_match.py`
- **Do not read `docs/`, `data/`, `briefs/`, `sealed/`, `reports/`, `results/`, `extraction/`, `contracts/`,
  `config/`** or any other file in `src/`. This module imports nothing from the project.
- **Never run the module's `main` on real data and never run anything in the scripts folder**; the judge does.

## Context
M8 T-802. The site needs municipal and department shapes. The boundary file (geoBoundaries) names its 342 polygons
but carries no INE code. This module matches each polygon to a municipality on 2002 boundaries by name (after
removing accents and case, and through a short alias table), tells apart the few names used twice by the nearest
municipal centre, maps the 9 municipalities created after 2002 to their parent, and leaves the 2 lakes unmatched.
It uses only the standard library, numpy and pandas: no geometry library.

## The new file `src/geo_match.py` (copy exactly; the lines after each `+`)
```diff
diff --git a/projects/guatemala-emigration/src/geo_match.py b/projects/guatemala-emigration/src/geo_match.py
new file mode 100644
index 0000000..1062004
--- /dev/null
+++ b/projects/guatemala-emigration/src/geo_match.py
@@ -0,0 +1,140 @@
+"""Match geoBoundaries municipal polygons to the 331 municipalities on 2002 boundaries (T-802); no geometry library."""
+
+import json
+import sys
+import unicodedata
+from pathlib import Path
+
+import numpy as np
+import pandas as pd
+
+EARTH_KM = 6371.0088
+N_ARGS = 6
+FAR_KM = 5.0
+COLUMNS = ["shape_id", "shape_name", "tipo", "muni_2002", "departamento", "dist_km"]
+
+
+def norm_name(name: str) -> str:
+    """Return name in lower case, without accents, with runs of whitespace as single spaces."""
+    text = unicodedata.normalize("NFKD", name.lower())
+    return " ".join("".join(ch for ch in text if not unicodedata.combining(ch)).split())
+
+
+def load_polygons(path: Path) -> pd.DataFrame:
+    """Return shape_id, shape_name, lon, lat per feature; lon and lat are the mean of every outer-ring vertex."""
+    features = json.loads(path.read_text(encoding="utf-8"))["features"]
+    rows = []
+    for feature in features:
+        geom = feature["geometry"]
+        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
+        pts = [pt for poly in polys for pt in poly[0]]
+        rows.append(
+            {
+                "shape_id": feature["properties"]["shapeID"],
+                "shape_name": feature["properties"]["shapeName"],
+                "lon": sum(pt[0] for pt in pts) / len(pts),
+                "lat": sum(pt[1] for pt in pts) / len(pts),
+            }
+        )
+    return pd.DataFrame(rows, columns=["shape_id", "shape_name", "lon", "lat"])
+
+
+def build_targets(growth: pd.DataFrame, geo: pd.DataFrame, crosswalk: pd.DataFrame) -> pd.DataFrame:
+    """Return key, tipo, muni_2002, departamento, lon, lat: one row per 2002 municipality, then one per new one."""
+    base = growth[["code", "dep", "name"]].merge(
+        geo[["muni_2002", "departamento", "lon_lugares", "lat_lugares"]],
+        left_on="code",
+        right_on="muni_2002",
+        how="inner",
+        validate="one_to_one",
+    )
+    if len(base) != len(growth):
+        raise ValueError(f"{len(growth) - len(base)} municipalities have no centre in geo_2002")
+    old = pd.DataFrame(
+        {
+            "key": base["name"].map(norm_name),
+            "tipo": "2002",
+            "muni_2002": base["code"].astype("int64"),
+            "departamento": base["departamento"].astype("int64"),
+            "lon": base["lon_lugares"],
+            "lat": base["lat_lugares"],
+            "dep_key": base["dep"].map(norm_name),
+        }
+    )
+    lookup = {(d, k): i for i, (d, k) in enumerate(zip(old["dep_key"], old["key"], strict=True))}
+    new_rows = []
+    for row in crosswalk.itertuples(index=False):
+        pos = lookup.get((norm_name(row.departamento), norm_name(row.padre_2002)))
+        if pos is None:
+            raise ValueError(f"parent {row.padre_2002!r} of {row.municipio_2018!r} not found")
+        parent = old.iloc[pos]
+        new_rows.append(
+            {
+                "key": norm_name(row.municipio_2018),
+                "tipo": "nuevo_2018",
+                "muni_2002": int(parent["muni_2002"]),
+                "departamento": int(parent["departamento"]),
+                "lon": parent["lon"],
+                "lat": parent["lat"],
+            }
+        )
+    new = pd.DataFrame(new_rows, columns=["key", "tipo", "muni_2002", "departamento", "lon", "lat"])
+    return pd.concat([old.drop(columns="dep_key"), new], ignore_index=True)
+
+
+def match(polys: pd.DataFrame, targets: pd.DataFrame, alias: dict[str, str], lakes: list[str]) -> pd.DataFrame:
+    """Return COLUMNS, one row per polygon in polys' order; each target is used exactly once, lakes by none."""
+    rows = []
+    used: set[int] = set()
+    for poly in polys.itertuples(index=False):
+        key = norm_name(poly.shape_name)
+        if key in lakes:
+            rows.append([poly.shape_id, poly.shape_name, "lago", pd.NA, pd.NA, np.nan])
+            continue
+        cand = targets[targets["key"] == alias.get(key, key)]
+        if cand.empty:
+            raise ValueError(f"no municipality for polygon {poly.shape_name!r}")
+        lat1, lon1 = np.radians(poly.lat), np.radians(poly.lon)
+        lat2, lon2 = np.radians(cand["lat"].to_numpy()), np.radians(cand["lon"].to_numpy())
+        h = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
+        km = 2 * EARTH_KM * np.arcsin(np.sqrt(h))
+        best = int(np.argmin(km))
+        idx = int(cand.index[best])
+        if idx in used:
+            raise ValueError(f"municipality {cand.loc[idx, 'key']!r} matched twice")
+        used.add(idx)
+        t = cand.loc[idx]
+        rows.append([poly.shape_id, poly.shape_name, t["tipo"], t["muni_2002"], t["departamento"], float(km[best])])
+    missing = sorted(set(targets.index) - used)
+    if missing:
+        raise ValueError(f"municipalities with no polygon: {targets.loc[missing, 'key'].tolist()}")
+    out = pd.DataFrame(rows, columns=COLUMNS)
+    out["muni_2002"] = out["muni_2002"].astype("Int64")
+    out["departamento"] = out["departamento"].astype("Int64")
+    return out
+
+
+def main(argv: list[str]) -> int:
+    """CLI: geojson growth_check geo_2002 crosswalk aliases_json out_csv; write the match table, print a summary."""
+    if len(argv) != N_ARGS:
+        raise ValueError("expected 6 arguments")
+    geojson, growth_csv, geo_csv, crosswalk_csv, aliases_json, out_csv = argv
+    aliases = json.loads(Path(aliases_json).read_text(encoding="utf-8"))
+    targets = build_targets(pd.read_csv(growth_csv), pd.read_csv(geo_csv), pd.read_csv(crosswalk_csv))
+    table = match(load_polygons(Path(geojson)), targets, aliases["alias"], aliases["lagos"])
+    Path(out_csv).parent.mkdir(parents=True, exist_ok=True)
+    table.to_csv(out_csv, index=False, float_format="%.3f")
+    old = table[table["tipo"] == "2002"]
+    summary = {
+        "poligonos": len(table),
+        "por_tipo": {k: int(v) for k, v in table["tipo"].value_counts().sort_index().items()},
+        "municipios_2002": int(table["muni_2002"].nunique()),
+        "dist_km_max_2002": round(float(old["dist_km"].max()), 3),
+        "lejos_2002": int((old["dist_km"] > FAR_KM).sum()),
+    }
+    sys.stdout.write(json.dumps(summary, sort_keys=True) + "\n")
+    return 0
+
+
+if __name__ == "__main__":
+    raise SystemExit(main(sys.argv[1:]))
```

Reference ran: `.venv/bin/python -m pytest -q` 1157 of 1157 (with the reference in `src/`, 2026-12-19).

## Known pitfalls
- `muni_2002` and `departamento` must end as the nullable `Int64` dtype (the lakes have no value); keep the two
  `astype("Int64")` lines.
- `load_polygons` averages only each polygon's outer ring (`poly[0]`), closing vertex included; holes are ignored.

## How to work
- Create the new file with the write tool. Run commands from the current folder; don't `cd`. Keep your reasoning
  short.
- Fix any formatting with exactly this command: `.venv/bin/python -m ruff format src/geo_match.py`. Never create a
  test or probe file anywhere, in the repo, in `/tmp` or elsewhere.

## Rules
- Only create `src/geo_match.py`; no other file, inside or outside the repo.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/geo_match.py && .venv/bin/python -m ruff check src tests --select E,F,W,I,B,UP,D --ignore D203,D213,D100,D104 && .venv/bin/python -m mypy src/geo_match.py --follow-imports=silent && .venv/bin/python -m pytest -q tests/test_geo_match.py tests/test_src_hygiene.py`
