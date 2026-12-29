# Brief B-041: Part 4 locked departments (exact-code brief)

## Goal
Create `src/part4_locked.py` exactly as written below. The tests in `tests/test_part4_locked.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_part4_locked.py`, `tests/test_src_hygiene.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`.** Do not open other files in `src/`;
  this module only uses, already written: `src/part4_data.py`, `src/part4_final.py`, `src/part4_folds.py`
  (`apply_map`), `src/part4_outputs.py` (`dev_frame`, `crossings`), `src/part4_score.py` (`scores`),
  `src/dataset.py` (`DEPT_CODES`) and `src/themes.py` (`load_config`).
- **Never run the module itself**: it opens the locked departments, which may happen only once, by the judge.

## Context
Four departments were locked away from every model choice. After everything else is committed, the final model is
scored there once, as a sanity check that is never used to change a model. The runner refuses a second opening.

## File: `src/part4_locked.py` (copy exactly; end the file with a newline)
```python
"""Part 4 locked departments (prereg-part4 §5): opened once, after everything else; a sanity check only."""

import json
import sys
from pathlib import Path

import pandas as pd

from src import part4_data as p4
from src import part4_final as fn
from src import part4_folds as pf
from src import part4_outputs as po
from src import part4_score as sc
from src.dataset import DEPT_CODES
from src.themes import load_config


def locked_frame(cells_path: str, todos_csv: str, geo_csv: str, themes_json: str, test_json: str,
                 keys: list[str]) -> pd.DataFrame:
    """Test-department cells with inputs from the development PCA and z-scores (fitted on non-test rows of todos)."""
    names = json.loads(Path(test_json).read_text(encoding="utf-8"))["test_departments"]
    test = {DEPT_CODES[n] for n in names}
    cells = pd.read_parquet(cells_path)
    todos = pd.read_csv(todos_csv)
    inputs = p4.municipal_inputs(todos, pd.read_csv(geo_csv), load_config(Path(themes_json)),
                                 ~todos["departamento"].isin(test))
    return p4.frame(cells[cells["dep"].isin(test)], inputs, keys, False)


def main(argv: list[str]) -> int:
    """CLI: cells dataset_dev dataset_todos geo themes test_json bakeoff_json workdir out_dir.

    Refuses if out_dir/bloqueados.json exists (the locked departments are opened once). The winner is fitted on all
    development cells (with its child-18 map if it was recalibrated) and predicts the locked cells; writes the scores
    on all locked cells to bloqueados.json and crossing 1 (2008-2017) to bloqueados_cruce_1.csv.
    """
    cells, dev_csv, todos_csv, geo_csv, themes_json, test_json, bakeoff_json, workdir, out_dir = argv
    out = Path(out_dir)
    if (out / "bloqueados.json").exists():
        raise RuntimeError("the locked departments were already opened")
    win = json.loads(Path(bakeoff_json).read_text(encoding="utf-8"))
    name = win["ganador"]
    dev = po.dev_frame(cells, dev_csv, geo_csv, themes_json, test_json, p4.CORE, False)
    locked = locked_frame(cells, todos_csv, geo_csv, themes_json, test_json, p4.CORE)
    work = Path(workdir)
    ab = fn.final_map(name, dev, p4.CORE, name in win["recalibrados"], work / "map")
    p = fn.fit_full(name, dev, locked, p4.CORE, work / "fit")
    p = p if ab == (0.0, 1.0) else pf.apply_map(p, ab)
    py, ev = locked["py"].to_numpy(float), locked["ev"].to_numpy(float)
    summary = {"modelo": name, "departamentos": sorted(int(d) for d in locked["dep"].unique()),
               "celdas": len(locked), "persona_anios": int(py.sum()), "eventos": int(ev.sum()),
               **sc.scores(p, py, ev)}
    out.mkdir(parents=True, exist_ok=True)
    po.crossings(locked, p, None, [1])[1].to_csv(out / "bloqueados_cruce_1.csv", index=False)
    (out / "bloqueados.json").write_text(json.dumps(summary, sort_keys=True) + "\n", encoding="utf-8")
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
- Only create `src/part4_locked.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_part4_locked.py tests/test_src_hygiene.py tests/test_r_calls.py::test_no_direct_subprocess`
  and `/opt/anaconda3/bin/python3 -m ruff check src tests`
