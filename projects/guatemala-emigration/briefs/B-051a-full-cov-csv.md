# Brief B-051a: write the full-covariance type shares as a CSV too (exact-code brief)

## Goal
`src/gmm_full_check.py` (from B-051) writes the type shares only inside `full_cov_resumen.json`. Add one line so
`main` also writes them as `full_cov_cuotas.csv`. The tests in `tests/test_gmm_full_check.py` must pass. Do not edit
any test.

## Files to read (only these)
- `src/gmm_full_check.py`, only to apply the edit. Do not open any other file. Don't `cd`.
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`.**

## Apply exactly this diff; change nothing else
```diff
diff --git a/src/gmm_full_check.py b/src/gmm_full_check.py
index 5c7d95d..a3db782 100644
--- a/src/gmm_full_check.py
+++ b/src/gmm_full_check.py
@@ -75,6 +75,7 @@ def main(argv: list[str]) -> int:
     out_path = Path(out_dir)
     out_path.mkdir(parents=True, exist_ok=True)
     table.to_csv(out_path / "full_cov.csv", index=False)
+    pd.DataFrame(out["cuotas"]).to_csv(out_path / "full_cov_cuotas.csv", index=False)
     (out_path / "full_cov_resumen.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n",
                                                     encoding="utf-8")
     print(json.dumps({"ari_k2": round(out["ari_k2"], 4), "k_mejor_full": out["k_mejor_full"],
```

## How to work
- One small targeted edit with the edit tool; never rewrite the file.
- Run commands from the current folder; don't `cd`.

## Rules
- Only this line of this one file. Every file ends with a newline. Never run `main` on the real data; the judge does.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m ruff check src tests && /opt/anaconda3/bin/python3 -m pytest -q tests/test_gmm_full_check.py tests/test_src_hygiene.py`
