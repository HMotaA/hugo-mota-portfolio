# Brief B-101: the short findings' site data (exact-code brief, one new file)

## Goal
Create `src/site_findings.py` exactly as below. The tests in `tests/test_site_findings.py` must pass. Do not edit
any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_site_findings.py`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/`** or any other file. The module imports
  `significant(x: float) -> float` (three significant digits) and `write_json(obj, path) -> None` from
  `src/site_export.py`: they are written and tested; do not open or change that file. Never install anything.

## Context
M8, the short findings after the desk. The module reads the results' report files and writes
`site/public/data/hallazgos.json`: the two municipal types and the inputs that tell them apart, the four stable Part 2
associations with their Holm-adjusted p (across the 12 theme-model coefficients), their z with a spatial term and their
reading-error count, the best prediction gain over the earlier-emigration baseline, the Part 4 counts, the remittance
counts, and the two 2002 readers' error counts. The judge committed the file; the gate rebuilds it and compares.

## The edits (new files: every line after `+`; edits: the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/src/site_findings.py b/src/site_findings.py
new file mode 100644
index 0000000..76bbf3c
--- /dev/null
+++ b/src/site_findings.py
@@ -0,0 +1,152 @@
+"""The short findings after the desk (M8 T-804, B-101): every number read from a results report file."""
+
+import json
+import math
+import sys
+from pathlib import Path
+from typing import Any
+
+import pandas as pd
+
+from src.site_export import significant, write_json
+
+PART2 = "reports/part2_models.csv"
+SPATIAL = "reports/espacial/sensibilidad_espacial.csv"
+BUDGET = "reports/budget/claims.csv"
+TYPE_SHARES = "reports/tipos_municipios/cuotas.csv"
+TYPE_PROFILES = "reports/tipos_municipios/perfiles.csv"
+TYPE_SUMMARY = "reports/tipos_municipios/resumen.json"
+PREDICTION = "reports/prediccion/comparacion.csv"
+PART4 = "reports/probabilidades/resumen.json"
+REMITTANCES = "reports/remesas/resumen.json"
+READERS = "reports/extraction/scores.csv"
+CLAIMS = {
+    "dist_frontera_mx_km": "border",
+    "Urban__urbana": "urban",
+    "emig_previa_1992_2002_pct": "earlier",
+    "Education": "education",
+}
+TOP_INPUTS = 3
+READER_KEYS = ("qwen", "claude_blind")
+N_ARGS = 2
+
+
+def holm(p: list[float]) -> list[float]:
+    """Return Holm-adjusted p-values in input order: ascending p times (m - rank), running maximum, capped at 1."""
+    order = sorted(range(len(p)), key=lambda i: p[i])
+    adjusted = [0.0] * len(p)
+    running = 0.0
+    for rank, i in enumerate(order):
+        running = max(running, min(1.0, (len(p) - rank) * p[i]))
+        adjusted[i] = running
+    return adjusted
+
+
+def holding(models: pd.DataFrame, spatial: pd.DataFrame, budget: pd.DataFrame) -> list[dict[str, Any]]:
+    """Return the stable rows of the theme models (not "_directo"), ordered by Holm-adjusted p, smallest first.
+
+    p is the two-sided normal p of estimado / ee, over every theme-model row; holm() adjusts them together.
+    z_espacial is estimado / ee of the same term in the same model with the spatial term. lecturas is [holds, of]
+    of the budget claim CLAIMS names. Every float is rounded by significant().
+    """
+    rows = models[~models["modelo"].astype(str).str.endswith("_directo")].to_dict("records")
+    adjusted = holm([math.erfc(abs(r["estimado"] / r["ee"]) / math.sqrt(2)) for r in rows])
+    out: list[tuple[float, dict[str, Any]]] = []
+    for r, h in zip(rows, adjusted, strict=True):
+        if not bool(r["estable"]):
+            continue
+        sp = spatial[(spatial["modelo"] == r["modelo"]) & (spatial["termino"] == r["termino"])].iloc[0]
+        claim = budget[budget["claim"] == CLAIMS[str(r["termino"])]].iloc[0]
+        out.append(
+            (
+                h,
+                {
+                    "termino": str(r["termino"]),
+                    "estimado": significant(r["estimado"]),
+                    "ic": [significant(r["ic_inf"]), significant(r["ic_sup"])],
+                    "razon_odds": significant(math.exp(r["estimado"])),
+                    "holm": significant(h),
+                    "z_espacial": significant(sp["estimado"] / sp["ee"]),
+                    "lecturas": [int(claim["holds"]), int(claim["of"])],
+                },
+            )
+        )
+    return [row for _, row in sorted(out, key=lambda x: x[0])]
+
+
+def types(shares: pd.DataFrame, profiles: pd.DataFrame, summary: dict[str, Any]) -> dict[str, Any]:
+    """Return the municipal types: k, stable, the development shares per type and the TOP_INPUTS inputs that differ.
+
+    grupos has one row per type in type order (development rows only); diferencias holds the inputs with the largest
+    absolute gap between type 2 and type 1 profiles, largest first (ties in file order).
+    """
+    dev = shares[shares["muestra"] == "desarrollo"].sort_values("tipo")
+    prof = profiles.set_index("tipo")
+    gap = (prof.loc[2] - prof.loc[1]).abs().sort_values(ascending=False, kind="stable")
+    return {
+        "k": int(summary["k"]),
+        "estable": bool(summary["estable"]),
+        "municipios": int(dev["municipios"].sum()),
+        "grupos": [
+            {
+                "tipo": int(r["tipo"]),
+                "municipios": int(r["municipios"]),
+                "cuota": significant(r["cuota_2018"]),
+                "ic": [significant(r["ic_inf"]), significant(r["ic_sup"])],
+            }
+            for _, r in dev.iterrows()
+        ],
+        "diferencias": [
+            {"entrada": str(k), "tipo_1": significant(prof.loc[1, k]), "tipo_2": significant(prof.loc[2, k])}
+            for k in gap.index[:TOP_INPUTS]
+        ],
+    }
+
+
+def findings(root: Path) -> dict[str, Any]:
+    """Return the six short findings: tipos, se_sostiene, prediccion, parte4, remesas and lectores."""
+    doc = {n: json.loads((root / n).read_text(encoding="utf-8")) for n in (TYPE_SUMMARY, PART4, REMITTANCES)}
+    pred = pd.read_csv(root / PREDICTION)
+    best = pred.loc[pred["mejora_vs_b"].idxmax()]
+    p4, rem = doc[PART4], doc[REMITTANCES]
+    scores = pd.read_csv(root / READERS, comment="#").set_index("reader")
+    return {
+        "tipos": types(pd.read_csv(root / TYPE_SHARES), pd.read_csv(root / TYPE_PROFILES), doc[TYPE_SUMMARY]),
+        "se_sostiene": holding(pd.read_csv(root / PART2), pd.read_csv(root / SPATIAL), pd.read_csv(root / BUDGET)),
+        "prediccion": {
+            "modelos": len(pred),
+            "mejor": str(best["modelo"]),
+            "mejora": significant(best["mejora_vs_b"]),
+            "ic": [significant(best["ic_inf"]), significant(best["ic_sup"])],
+            "supera": bool(pred["supera_b"].any()),
+        },
+        "parte4": {
+            "eventos": int(p4["eventos_ventana"]),
+            "persona_anios": int(p4["persona_anios_ventana"]),
+            "ganador": str(p4["ganador"]),
+        },
+        "remesas": {k: int(rem[k]) for k in ("hogares_si", "hogares_no", "municipios", "municipios_mostrados")},
+        "lectores": [
+            {
+                "lector": k,
+                "celdas": int(scores.loc[k, "rep_eligible"]),
+                "errores": int(scores.loc[k, "rep_wrong"]),
+                "superior": significant(scores.loc[k, "rep_upper"]),
+            }
+            for k in READER_KEYS
+        ],
+    }
+
+
+def main(argv: list[str]) -> int:
+    """CLI: project_root out_dir; writes hallazgos.json and prints how many stable rows it holds."""
+    if len(argv) != N_ARGS:
+        raise ValueError(f"usage: site_findings <project_root> <out_dir>; got {len(argv)} arguments")
+    data = findings(Path(argv[0]))
+    write_json(data, Path(argv[1]) / "hallazgos.json")
+    sys.stdout.write(json.dumps({"se_sostiene": len(data["se_sostiene"])}) + "\n")
+    return 0
+
+
+if __name__ == "__main__":
+    sys.exit(main(sys.argv[1:]))
```

Reference ran: `.venv/bin/python -m pytest -q` (1235 of 1235), and `.venv/bin/python -m src.site_findings . <tmp>` gives the
committed `site/public/data/hallazgos.json` byte for byte, checked by `scripts/check_site_data.py` (PASS), 2026-12-20.

## Known pitfalls
- Holm keeps input order: sort indices by p, multiply by (m - rank), keep the running maximum, cap at 1.
- `holding` sorts by the unrounded adjusted p, then drops it: each list item is a (p, row) tuple until the return.
- `math.erfc(abs(z) / math.sqrt(2))` is the two-sided normal p; no scipy.
- Copy every line exactly, comments and docstrings included; keep the final newline.

## How to work
- Create the file with the file-writing tool. Run commands from the current folder; don't `cd`.
- Never run the full test suite or the exporter on the real data; the judge does. Never create a test or probe file.

## Rules
- Only create `src/site_findings.py`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m pytest -q tests/test_site_findings.py && .venv/bin/python -m ruff check src/site_findings.py --select E,F,W,I,B,UP,D --ignore D203,D213,D100,D104 && .venv/bin/python -m ruff check src/site_findings.py && .venv/bin/python -m ruff format --check src/site_findings.py && .venv/bin/python -m mypy src/site_findings.py`
