# Brief B-034: Part 4 bake-off runner (exact-code brief)

## Goal
Create `src/part4_bakeoff.py` exactly as written below. The tests in `tests/test_part4_bakeoff.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_part4_bakeoff.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`.** Do not open other files in `src/`;
  this module only uses, already written: `src/part4_data.py` (`municipal_inputs`, `frame`, `CORE`),
  `src/part4_folds.py` (`fit_predict`, `inner_map`, `apply_map`, `deciles`, `seed6`, `N_MLP`), `src/part4_score.py`
  (`ORDER`, `scores`, `by_department`, `draws`, `winner`), `src/dataset.py` (`DEPT_CODES`) and `src/themes.py`
  (`load_config`).
- **Do not run the module on real data**; it takes hours. The judge runs it.

## Context
Part 4's bake-off: leave one development department out at a time, fit the three models on the rest, score the
held-out predictions, recalibrate any model outside the calibration limits, and apply the pre-registered winner rule.
Each fold's predictions are saved so a long run can resume.

## File: `src/part4_bakeoff.py` (copy exactly; end the file with a newline)
```python
"""Part 4 bake-off runner (prereg-part4 §3-§4): leave one department out over the development departments."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src import part4_data as p4
from src import part4_folds as pf
from src import part4_score as sc
from src.dataset import DEPT_CODES
from src.themes import load_config


def fold_predictions(frame: pd.DataFrame, keys: list[str], workdir: Path) -> pd.DataFrame:
    """Held-out predictions of every model for every department (folds by sorted code), one parquet per fold.

    A fold whose file exists is read, not refitted. Columns: the frame's columns, fold, then one column per model in
    sc.ORDER, then mlp_0..mlp_4 (the ensemble members).
    """
    parts = []
    for f, d in enumerate(sorted(frame["dep"].unique())):
        path = workdir / f"fold_{f:02d}.parquet"
        if not path.exists():
            tr, te = frame[frame["dep"] != d], frame[frame["dep"] == d].copy()
            te["fold"] = f
            for name in sc.ORDER:
                p, members = pf.fit_predict(name, tr, te, keys, workdir / "tmp")
                te[name] = p
                for i, m in enumerate(members):
                    te[f"mlp_{i}"] = m
            te.to_parquet(path, index=False)
        parts.append(pd.read_parquet(path))
    return pd.concat(parts, ignore_index=True)


def recalibrated(pred: pd.DataFrame, frame: pd.DataFrame, keys: list[str], name: str, workdir: Path) -> np.ndarray:
    """Model `name`'s held-out predictions, each fold mapped by its inner map (child = fold) fitted on its 17."""
    out = pred[name].to_numpy().copy()
    for f, d in enumerate(sorted(frame["dep"].unique())):
        ab = pf.inner_map(name, frame[frame["dep"] != d], keys, f, workdir / "tmp")
        rows = (pred["fold"] == f).to_numpy()
        out[rows] = pf.apply_map(out[rows], ab)
    return out


def main(argv: list[str]) -> int:
    """CLI: cells_parquet dataset_dev geo themes test_json workdir out_dir; aggregate outputs only in out_dir."""
    cells_path, dataset_csv, geo_csv, themes_json, test_json, workdir, out_dir = argv
    names = json.loads(Path(test_json).read_text(encoding="utf-8"))["test_departments"]
    test = {DEPT_CODES[n] for n in names}
    cells = pd.read_parquet(cells_path)
    cells = cells[~cells["dep"].isin(test)]
    data = pd.read_csv(dataset_csv)
    inputs = p4.municipal_inputs(data, pd.read_csv(geo_csv), load_config(Path(themes_json)),
                                 pd.Series(True, index=data.index))
    frame = p4.frame(cells, inputs, p4.CORE, False)
    work = Path(workdir)
    work.mkdir(parents=True, exist_ok=True)
    pred = fold_predictions(frame, p4.CORE, work)
    py, ev, dep = pred["py"].to_numpy(float), pred["ev"].to_numpy(float), pred["dep"].to_numpy()
    rows, final, qualified, rel = [], {}, {}, []
    for name in sc.ORDER:
        raw = sc.scores(pred[name].to_numpy(), py, ev)
        rows.append({"modelo": name, "version": "original", **raw})
        final[name], qualified[name] = pred[name].to_numpy(), raw["calibrado"]
        if not raw["calibrado"]:
            final[name] = recalibrated(pred, frame, p4.CORE, name, work)
            rec = sc.scores(final[name], py, ev)
            rows.append({"modelo": name, "version": "recalibrado", **rec})
            qualified[name] = rec["calibrado"]
        rel.append(pf.deciles(final[name], py, ev).assign(modelo=name))
    dept = {m: sc.by_department(final[m], py, ev, dep) for m in sc.ORDER}
    idx = sc.draws(np.random.default_rng(pf.seed6(3, 0, 1)), len(dept["logistica"]))
    win, steps = sc.winner(dept, qualified, idx)
    members = [{"miembro": i, "log_loss": sc.scores(pred[f"mlp_{i}"].to_numpy(), py, ev)["log_loss"]}
               for i in range(pf.N_MLP)]
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out / "comparacion.csv", index=False)
    pd.DataFrame(steps).to_csv(out / "pasos.csv", index=False)
    pd.concat(rel, ignore_index=True).to_csv(out / "fiabilidad.csv", index=False)
    pd.DataFrame(members).to_csv(out / "mlp_miembros.csv", index=False)
    summary = {"ganador": win, "calificados": qualified, "recalibrados": [m for m in sc.ORDER if len(
        [r for r in rows if r["modelo"] == m]) == 2], "departamentos": len(dept["logistica"]),
        "celdas": len(pred), "persona_anios": int(py.sum()), "eventos": int(ev.sum())}
    (out / "ganador.json").write_text(json.dumps(summary, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.

## Rules
- Only create `src/part4_bakeoff.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_part4_bakeoff.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
