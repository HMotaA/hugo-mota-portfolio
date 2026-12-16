# Brief B-053: reading the spatial stability refits (spec brief, algorithm given in full)

## Goal
Create `src/spatial_stability.py` with the constants, the 3 functions and `main` below. The tests in
`tests/test_spatial_stability.py` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_spatial_stability.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`** or any other file in `src/`.
- **Never run `main` on the real refits**; the judge runs the module.

## Context
4,000 refits of the spatial models were written as one CSV per refit, `work/<grafo>/<modelo>/<kkk>.csv` (columns
`modelo, termino, estimado, ee, edf_espacial`), or a `<kkk>.fail` file when the fit failed. This module reads them
and, for each model's own variables, gives the share of refits whose sign agrees with the full fit, whether the
finding is spatially stable (95% interval excludes 0 and sign share at least 0.8), and whether a Part 2 stable
finding held ("se mantiene") or changed ("cambia"). A model with more than 10% failed refits is "no evaluable".

Names you use from another module (do not open it): `from src import part2 as p2`: `p2.NODES` (dict: model name ->
list of its own variable names), `p2.model_specs()` (list of (name, terms); the first 10 are the spatial models),
`p2.N_SUB` (number of refits per model). Read `p2.N_SUB` when `main` runs, not at import (a test changes it).

## Constants (copy exactly)
```python
Z95 = 1.959963984540054
MAX_FAIL = 0.1
COLUMNS = ["modelo", "termino", "estimado", "ee", "ic_inf", "ic_sup", "signo_estable", "ajustes_ok",
           "ajustes_fallidos", "estable_espacial", "estable_parte2", "lectura"]
```

## Functions (exact signatures and rules)
```python
def load_refits(work: Path, grafo: str, modelos: list[str], n: int) -> tuple[pd.DataFrame, dict[str, int]]:
    """Successful refit estimates (modelo, termino, estimado, k) and failures per model; a missing refit is an error."""
    # frames, fails = [], {}
    # for m in modelos: fails[m] = 0; for k in range(n): out = work / grafo / m / f"{k:03d}.csv"
    #   if out.exists(): t = pd.read_csv(out); frames.append(t.assign(k=k)[["modelo", "termino", "estimado", "k"]])
    #   elif out.with_suffix(".fail").exists(): fails[m] += 1
    #   else: raise ValueError(f"refit missing: {grafo}/{m}/{k:03d}")
    # est = pd.concat(frames, ignore_index=True) if frames else an empty DataFrame with those 4 columns
    # return est, fails

def stability(full: pd.DataFrame, refits: pd.DataFrame, fails: dict[str, int], part2: pd.DataFrame,
              n: int) -> pd.DataFrame:
    """One row per model and own term, in full's order, with the COLUMNS of the rule."""
    # m = full rows whose termino is in p2.NODES[modelo] (zip(..., strict=True)); keep rows whose modelo is a key
    #     of fails; reset the index
    # stable2 = {(modelo, termino): bool(estable)} from part2
    # For each row r of m (itertuples):
    #   s = refits estimado where modelo == r.modelo and termino == r.termino (numpy array)
    #   share = float(np.mean(np.sign(s) == np.sign(r.estimado))) if len(s) else float("nan")
    #   lo, hi = r.estimado - Z95 * r.ee, r.estimado + Z95 * r.ee
    #   part2_stable = stable2[(r.modelo, r.termino)]
    #   if fails[r.modelo] > MAX_FAIL * n: spatial, reading = pd.NA, "no evaluable"
    #   else: spatial = bool((lo > 0 or hi < 0) and share >= 0.8)
    #         reading = ("se mantiene" if spatial else "cambia") if part2_stable else ""
    #   row: modelo, termino, estimado, ee, ic_inf=lo, ic_sup=hi, signo_estable=share, ajustes_ok=int(len(s)),
    #        ajustes_fallidos=fails[r.modelo], estable_espacial=spatial, estable_parte2=part2_stable, lectura=reading
    # out = pd.DataFrame(rows, columns=COLUMNS); out["estable_espacial"] = out["estable_espacial"].astype("boolean")
    # return out

def summary(t: pd.DataFrame) -> dict:
    """Count for one graph: terms, Part 2 stable, spatially stable, held, changed, not assessable, failed refits."""
    # per_model = t.drop_duplicates("modelo")["ajustes_fallidos"]
    # return {"terminos": int(len(t)), "estables_parte2": int(t["estable_parte2"].sum()),
    #         "estables_espaciales": int(t["estable_espacial"].fillna(False).sum()),
    #         "se_mantiene": int((t["lectura"] == "se mantiene").sum()), "cambia": int((t["lectura"] == "cambia").sum()),
    #         "no_evaluable": int((t["lectura"] == "no evaluable").sum()), "ajustes_fallidos": int(per_model.sum())}

def main(argv: list[str]) -> int:
    """CLI: work_dir part2_csv out_dir grafo=full_csv ...; writes estabilidad_{grafo}.csv and resumen.json."""
    # Raise ValueError("expected at least 4 arguments") if len(argv) < 4.
    # work, part2_csv, out_dir = Path(argv[0]), Path(argv[1]), Path(argv[2])
    # modelos = [name for name, _ in p2.model_specs()[:10]]; part2 = pd.read_csv(part2_csv)
    # out_dir.mkdir(parents=True, exist_ok=True); res = {}
    # For each arg in argv[3:]: grafo, _, full_csv = arg.partition("=")
    #   refits, fails = load_refits(work, grafo, modelos, p2.N_SUB)
    #   t = stability(pd.read_csv(full_csv), refits, fails, part2, p2.N_SUB)
    #   t.to_csv(out_dir / f"estabilidad_{grafo}.csv", index=False); res[grafo] = summary(t)
    # Write json.dumps(res, indent=1, sort_keys=True) + "\n" to out_dir / "resumen.json" (utf-8)
    # print(json.dumps(res)); return 0
```
End the file with `if __name__ == "__main__": sys.exit(main(sys.argv[1:]))`.

## Known pitfalls
- `estable_espacial` is a nullable boolean: `pd.NA` for a model that is not assessable, never `False`.
- "More than 10%" is strict: exactly 10% failed refits is still read.
- Imports: `json`, `sys`, `pathlib.Path`, `numpy as np`, `pandas as pd`, `from src import part2 as p2`.

## How to work
- Create the file with the write tool, then run the checks. Fix a failing check with small targeted edits.
- Run commands from the current folder; don't `cd`. Keep your reasoning short.

## Rules
- Only create `src/spatial_stability.py`. No other file. Type hints and a one-line docstring on every function (the
  docstrings above, word for word). Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m ruff check src tests && /opt/anaconda3/bin/python3 -m pytest -q tests/test_spatial_stability.py tests/test_src_hygiene.py`
