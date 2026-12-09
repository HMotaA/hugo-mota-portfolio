# Brief B-013: step 9, opening the test departments once (exact-code brief: the rule is pre-registered)

## Goal
Create `src/step9.py` exactly as written below. The tests in `tests/test_step9.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_step9.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/` or any file in `src/`.**

## Context
The plan opens the 4 locked test departments once. Each of the six prediction models is fitted on the 18
development departments and scored on the test departments. This file joins the test rows to the development rows,
builds one fold with every test department held out, runs the models, and writes the scores and a sanity check.
It reuses functions that already exist in `src/` (imported below); do not change them.

## File: `src/step9.py` (copy exactly; end the file with a newline)
```python
"""Plan step 9: open the 4 test departments once; each model fitted on the 18 development departments (rule-step9)."""

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src import predict_base as pb
from src.compare import MODELS, THREAD_VARS, scores
from src.dataset import DEPT_CODES, build, earlier_rate, load_inputs, to_wide
from src.predict_glmm import model_c
from src.predict_ml import model_d, model_e
from src.summaries import per_department
from src.themes import load_config

THRESHOLD = 0.5
STREAM = 5
HELD = 0


def gp_seed() -> int:
    """GP seed for step 9: stream 5 of SeedSequence(SEED), used nowhere else."""
    return int(np.random.SeedSequence(pb.SEED).spawn(STREAM + 1)[STREAM].generate_state(1)[0])


def combine(dev: pd.DataFrame, test: pd.DataFrame, test_codes: set[int]) -> pd.DataFrame:
    """Development and test rows in one frame sorted by municipality, refusing overlaps or misplaced rows."""
    if dev["departamento"].isin(test_codes).any() or not test["departamento"].isin(test_codes).all():
        raise ValueError("a development row is in a test department, or a test row is not")
    if list(dev.columns) != list(test.columns):
        raise ValueError("development and test columns differ")
    out = pd.concat([dev, test], ignore_index=True)
    if out["muni_2002"].duplicated().any():
        raise ValueError("a municipality appears twice")
    return out.sort_values("muni_2002").reset_index(drop=True)


def test_frames(data: pd.DataFrame, geo: pd.DataFrame, config: dict,
                test_codes: set[int]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Development (training) and test (held-out) frames: one fold with all test departments relabelled HELD."""
    pooled = data.assign(departamento=data["departamento"].where(~data["departamento"].isin(test_codes), HELD))
    tr, te = pb.fold_frames(pooled, geo, config, HELD)
    te["departamento"] = te["muni_2002"].map(data.set_index("muni_2002")["departamento"]).to_numpy()
    return tr, te


def run_test(tr: pd.DataFrame, te: pd.DataFrame, r_script: Path, neighbours: Path,
             seed: int) -> tuple[pd.DataFrame, dict]:
    """All six models fitted once on the training rows; long predictions for the held-out rows, and tuning notes."""
    out, notes = {}, {}
    out["a"] = pb.model_a(tr, te)
    out["b"] = pb.model_b(tr, te)
    out["c"] = model_c(tr, te, r_script, neighbours)
    out["d"], notes["d"] = model_d(tr, te)
    out["e"], notes["e"] = model_e(tr, te, seed, False)
    out["e_lineal"], notes["e_lineal"] = model_e(tr, te, seed, True)
    rows = [o.assign(modelo=m, departamento=te["departamento"].to_numpy(), muni_2002=te["muni_2002"].to_numpy(),
                     y=te["y"].to_numpy(), n=te["n"].to_numpy()) for m, o in out.items()]
    return pd.concat(rows, ignore_index=True), notes


def vs_b(pred: pd.DataFrame) -> pd.DataFrame:
    """Per model except (b): mean over municipalities of (b)'s absolute error minus the model's, in points."""
    err = pred.assign(e=(100 * (pred["pred"] - pred["y"] / pred["n"])).abs())
    wide = err.pivot_table(index="muni_2002", columns="modelo", values="e")
    others = [m for m in MODELS if m != "b"]
    return pd.DataFrame({"modelo": others, "mejora_vs_b": [float((wide["b"] - wide[m]).mean()) for m in others]})


def sanity(sc: pd.DataFrame, gains: pd.DataFrame, dev_err: pd.DataFrame, threshold: float) -> dict:
    """Per model, test MAE against its worst development department; 'questioned' if any gain reaches threshold."""
    mae = sc.set_index("modelo")["mae_municipio"]
    worst = dev_err[MODELS].max()
    models = {m: {"mae_prueba": float(mae[m]), "peor_desarrollo": float(worst[m]),
                  "consistente": bool(mae[m] <= worst[m])} for m in MODELS}
    big = gains.loc[gains["mejora_vs_b"] >= threshold, "modelo"].tolist()
    return {"modelos": models, "mejora_vs_b": dict(zip(gains["modelo"], gains["mejora_vs_b"].astype(float),
                                                         strict=True)),
            "supera_b_por_umbral": big, "conclusion": "questioned" if big else "confirmed"}


def main(argv: list[str]) -> int:
    """CLI (13 paths, docs/rule-step9.md); runs once: refuses if the output folder already holds sanidad.json."""
    (long_csv, keys_csv, c16_csv, target_test_csv, dev_csv, geo_csv, themes_json, r_script, neighbours, test_json,
     dev_err_csv, out_dir, sealed_dir) = argv
    out, sealed = Path(out_dir), Path(sealed_dir)
    if (out / "sanidad.json").exists():
        raise SystemExit("step 9 has already run: the test departments are opened once")
    names = json.loads(Path(test_json).read_text(encoding="utf-8"))["test_departments"]
    codes = {DEPT_CODES[name] for name in names}
    test = build(to_wide(load_inputs(Path(long_csv), Path(keys_csv))), earlier_rate(Path(c16_csv)),
                 pd.read_csv(target_test_csv))
    data = combine(pd.read_csv(dev_csv), test, codes)
    sealed.mkdir(parents=True, exist_ok=True)
    data.to_csv(sealed / "dataset_todos.csv", index=False)
    tr, te = test_frames(data, pd.read_csv(geo_csv), load_config(Path(themes_json)), codes)
    os.environ.update(dict.fromkeys(THREAD_VARS, "1"))
    pred, notes = run_test(tr, te, Path(r_script), Path(neighbours), gp_seed())
    sc, gains = scores(pred), vs_b(pred)
    report = sanity(sc, gains, pd.read_csv(dev_err_csv), THRESHOLD) | {"ajustes": notes}
    out.mkdir(parents=True, exist_ok=True)
    pred.to_csv(out / "predicciones.csv", index=False)
    sc.to_csv(out / "puntajes.csv", index=False)
    per_department(pred).to_csv(out / "errores_departamento.csv", index=False)
    (out / "sanidad.json").write_text(json.dumps(report, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"conclusion": report["conclusion"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.
- Do not run `python -m src.step9` (it opens the test data; the judge runs it).

## Rules
- Only create `src/step9.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_step9.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
