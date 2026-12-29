# Brief B-054: post-hoc model (d) tuned on municipality MAE (spec brief, algorithm given in full)

## Goal
Create `src/predict_ml_posthoc.py` with the constants, the 4 functions and `main` below. The tests in
`tests/test_predict_ml_posthoc.py` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_predict_ml_posthoc.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`** or any other file in `src/`.
- **Never run `main` or `python -m src.predict_ml_posthoc`**: the full run takes many minutes; the judge runs it.

## Context
Model (d) is gradient boosting tuned by an inner leave-one-department-out on the binomial deviance. This post-hoc
run keeps everything the same but chooses depth and tree count by the inner mean absolute error in points, each
municipality counted once, then scores the result with the existing comparison code. It is labelled "post hoc,
computed after".

## What you import (signatures, do not open these files)
- `from src import compare as cmp`: `cmp.THREAD_VARS` (list of env var names); `cmp.scores(pred) -> DataFrame`
  with columns `modelo, mae_municipio, mae_hogar, pendiente, cobertura_90, calibrado`; `cmp.compare(pred, seed) ->
  DataFrame` with columns `modelo, mejora_vs_b, ic_inf, ic_sup, supera_b`. Both need long predictions of all six
  models (`a, b, c, d, e, e_lineal`).
- `from src import predict_base as pb`: `pb.INPUTS` (12 column names), `pb.SEED`, `pb.emp_logit(k, n)`,
  `pb.interval(eta, sd) -> DataFrame[pred, lo, hi]`, `pb.fold_frames(data, geo, config, dept) -> (tr, te)`;
  `tr` and `te` have columns `muni_2002, departamento, *INPUTS, y, n`.
- `from src.predict_ml import DEPTHS, MAX_TREES, STEP, _gbm, _two_rows`: `DEPTHS = (2, 3)`, `MAX_TREES = 2000`,
  `STEP = 50`; `_gbm(depth, trees)` returns an unfitted `GradientBoostingClassifier`; `_two_rows(x, k, n)` returns
  `(xs, ys, ws)` for `.fit(xs, ys, sample_weight=ws)`.
- `from src.themes import load_config`: `load_config(Path) -> dict`.
- Also: `json`, `os`, `sys`, `concurrent.futures.ProcessPoolExecutor`, `pathlib.Path`, `numpy as np`,
  `pandas as pd`, `scipy.special.logit`.

## Constants (copy exactly)
```python
LABEL = "d_mae"
NOTE = "post hoc, computed after"
WORKERS = 18
```

## Functions (exact signatures and docstrings)

```python
def inner_paths(tr: pd.DataFrame) -> tuple[dict[int, np.ndarray], dict[int, np.ndarray]]:
    """Inner leave-one-department-out: pooled municipality MAE (points) and held-out logits per depth and count."""
```
Algorithm (follow it exactly):
```
x, k, n, dep = tr[pb.INPUTS], tr["y"], tr["n"], tr["departamento"] as numpy arrays
counts = np.arange(STEP, MAX_TREES + 1, STEP)                       # 40 counts
err = {d: zeros(len(counts)) for d in DEPTHS}
eta = {d: zeros((len(counts), len(tr))) for d in DEPTHS}
for g in sorted(set(dep.tolist())):
    inn, out = dep != g, dep == g
    for d in DEPTHS:
        xs, ys, ws = _two_rows(x[inn], k[inn], n[inn])
        m = _gbm(d, MAX_TREES).fit(xs, ys, sample_weight=ws)
        for j, p in enumerate(m.staged_predict_proba(x[out])):
            if (j + 1) % STEP == 0:
                i = (j + 1) // STEP - 1
                q = np.clip(p[:, 1], 1e-12, 1 - 1e-12)
                err[d][i] += float(np.sum(np.abs(100 * (q - k[out] / n[out]))))
                eta[d][i, out] = logit(q)
return {d: err[d] / len(tr) for d in DEPTHS}, eta
```

```python
def model_d_mae(tr: pd.DataFrame, te: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Predict (d) with depth and tree count at the lowest inner MAE over the grid; ties to fewer trees, depth 2."""
```
Algorithm:
```
mae, eta = inner_paths(tr)
counts = np.arange(STEP, MAX_TREES + 1, STEP)
depth, i = min over all pairs (d in DEPTHS, i in range(len(counts))) of the key (mae[d][i], i, d)
k, n = tr["y"], tr["n"] as numpy arrays
sd = float(np.std(pb.emp_logit(k, n) - eta[depth][i], ddof=1))
xs, ys, ws = _two_rows(tr[pb.INPUTS] as numpy, k, n)
m = _gbm(depth, int(counts[i])).fit(xs, ys, sample_weight=ws)
q = np.clip(m.predict_proba(te[pb.INPUTS] as numpy)[:, 1], 1e-12, 1 - 1e-12)
notes = {"depth": depth, "trees": int(counts[i]), "mae_interna": round(float(mae[depth][i]), 6)}
return pb.interval(logit(q), sd), notes
```
Call `inner_paths` and `_gbm` by those bare names (the tests replace them on this module).

```python
def run_fold(args: tuple) -> tuple[pd.DataFrame, dict]:
    """Run the post-hoc (d) for one held-out department; long rows labelled d_mae and the tuning notes."""
```
`args` is `(data_csv, geo_csv, themes_json, dept)`. Build `tr, te = pb.fold_frames(pd.read_csv(data_csv),
pd.read_csv(geo_csv), load_config(Path(themes_json)), dept)`, call `out, notes = model_d_mae(tr, te)`, and return
`out.assign(modelo=LABEL, departamento=dept, muni_2002=te["muni_2002"].to_numpy(), y=te["y"].to_numpy(),
n=te["n"].to_numpy())` and `{str(dept): notes}`.

```python
def summarise(new: pd.DataFrame, old: pd.DataFrame) -> pd.DataFrame:
    """Score the pre-registered (d) and the post-hoc (d) with compare.scores and compare.compare; two rows."""
```
Algorithm:
```
swapped = pd.concat([old[old["modelo"] != "d"], new.assign(modelo="d")], ignore_index=True)
rows = []
for name, pred, note in [("d", old, "pre-registered"), (LABEL, swapped, NOTE)]:
    sc = cmp.scores(pred).set_index("modelo").loc["d"]
    cp = cmp.compare(pred, pb.SEED).set_index("modelo").loc["d"]
    rows.append({"modelo": name, "etiqueta": note, **sc.to_dict(), **cp.to_dict()})
return pd.DataFrame(rows)
```

```python
def main(argv: list[str]) -> int:
    """CLI: dataset_dev geo themes predicciones out_dir; writes the post-hoc predictions, scores and notes."""
```
Algorithm:
```
data_csv, geo_csv, themes_json, old_csv, out_dir = argv
depts = sorted(pd.read_csv(data_csv)["departamento"].unique().tolist())
jobs = [(data_csv, geo_csv, themes_json, d) for d in depts]
os.environ.update(dict.fromkeys(cmp.THREAD_VARS, "1"))
if WORKERS > 1: res = list(ProcessPoolExecutor(max_workers=WORKERS).map(run_fold, jobs))  (use a with block)
else: res = [run_fold(j) for j in jobs]
new = pd.concat([r[0] for r in res], ignore_index=True)
notes = {k: v for r in res for k, v in r[1].items()}
out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
new.to_csv(out / "posthoc_d_mae_predicciones.csv", index=False)
table = summarise(new, pd.read_csv(old_csv)); table.to_csv(out / "posthoc_d_mae.csv", index=False)
(out / "posthoc_d_mae_ajustes.json").write_text(json.dumps(notes, indent=1, sort_keys=True) + "\n", encoding="utf-8")
print(json.dumps({"supera_b": bool(table.loc[1, "supera_b"])}))
return 0
```
End the file with `if __name__ == "__main__": raise SystemExit(main(sys.argv[1:]))`.

## Known pitfalls
- The tie rule is the key `(mae, i, d)`: lower MAE first, then fewer trees, then depth 2. Do not use the
  "first count where 50 more trees stop helping" rule of `src/predict_ml.py`.
- The MAE is in points (`100 *`) and each municipality counts once: divide the summed absolute errors by `len(tr)`,
  never weight by `n`.
- Notes keys are text: `str(dept)`.

## How to work
- Create the file with the write tool, then run the checks. Fix a failing check with small targeted edits.
- Run commands from the current folder; don't `cd`. Keep your reasoning short.

## Rules
- Only create `src/predict_ml_posthoc.py`. No other file. Type hints and a one-line docstring on every function (the
  docstrings above, word for word). Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff check src tests && .venv/bin/python -m pytest -q tests/test_predict_ml_posthoc.py tests/test_src_hygiene.py tests/test_r_calls.py::test_no_direct_subprocess`
