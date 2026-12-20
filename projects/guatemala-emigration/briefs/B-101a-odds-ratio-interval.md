# Brief B-101a: the odds-ratio interval in the findings data (fix brief, exact code, one edit)

## Goal
Edit `src/site_findings.py` exactly as below. The tests in `tests/test_site_findings.py` must pass. Do not edit any
test.

## Files to read (only these; everything else you need is in this brief)
- `src/site_findings.py`
- `tests/test_site_findings.py`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/`** or any other file. Never install anything.

## Context
The judge found a rounding error after B-101 was accepted: the page turned the rounded log-odds bounds into an
odds-ratio interval, so earlier emigration's upper bound read 3.03 where the unrounded value is 3.05. The exporter now
writes the odds-ratio interval itself, from the unrounded bounds, and the page shows it as stored.

## The edits (new files: every line after `+`; edits: the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/src/site_findings.py b/src/site_findings.py
index 76bbf3c..6dbe8a1 100644
--- a/src/site_findings.py
+++ b/src/site_findings.py
@@ -46,6 +46,7 @@ def holding(models: pd.DataFrame, spatial: pd.DataFrame, budget: pd.DataFrame) -
     """Return the stable rows of the theme models (not "_directo"), ordered by Holm-adjusted p, smallest first.
 
     p is the two-sided normal p of estimado / ee, over every theme-model row; holm() adjusts them together.
+    razon_odds_ic is the interval on the odds-ratio scale, from the unrounded log-odds bounds.
     z_espacial is estimado / ee of the same term in the same model with the spatial term. lecturas is [holds, of]
     of the budget claim CLAIMS names. Every float is rounded by significant().
     """
@@ -65,6 +66,7 @@ def holding(models: pd.DataFrame, spatial: pd.DataFrame, budget: pd.DataFrame) -
                     "estimado": significant(r["estimado"]),
                     "ic": [significant(r["ic_inf"]), significant(r["ic_sup"])],
                     "razon_odds": significant(math.exp(r["estimado"])),
+                    "razon_odds_ic": [significant(math.exp(r["ic_inf"])), significant(math.exp(r["ic_sup"]))],
                     "holm": significant(h),
                     "z_espacial": significant(sp["estimado"] / sp["ee"]),
                     "lecturas": [int(claim["holds"]), int(claim["of"])],
```

Reference ran: `.venv/bin/python -m pytest -q tests/test_site_findings.py tests/test_check_site_data.py` (40 of 40), and the
exporter gives the committed `site/public/data/hallazgos.json` byte for byte, checked by `scripts/check_site_data.py`
(PASS), 2026-12-20.

## Known pitfalls
- The new key sits right after `razon_odds`, so the JSON keeps its key order.
- `math.exp` takes the unrounded `r["ic_inf"]` and `r["ic_sup"]`; `significant` rounds only the result.

## How to work
- Small, targeted edits with the edit tool; never rewrite the file. Run commands from the current folder; don't `cd`.
- Never run the full test suite or the exporter on the real data; the judge does. Never create a test or probe file.

## Rules
- Only edit `src/site_findings.py`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m pytest -q tests/test_site_findings.py && .venv/bin/python -m ruff check src/site_findings.py --select E,F,W,I,B,UP,D --ignore D203,D213,D100,D104 && .venv/bin/python -m ruff check src/site_findings.py && .venv/bin/python -m ruff format --check src/site_findings.py && .venv/bin/python -m mypy src/site_findings.py`
