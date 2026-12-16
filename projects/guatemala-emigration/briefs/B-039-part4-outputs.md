# Brief B-039: Part 4 final outputs runner (exact-code brief)

## Goal
Create `src/part4_outputs.py` exactly as written below. The tests in `tests/test_part4_outputs.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_part4_outputs.py`, `tests/test_src_hygiene.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`.** Do not open other files in `src/`;
  this module only uses, already written: `src/part4_data.py`, `src/part4_final.py`, `src/part4_folds.py`
  (`apply_map`), `src/part4_tables.py`, `src/dataset.py` (`DEPT_CODES`), `src/rlog.py` (`run_rscript`),
  `src/themes.py` (`load_config`) and the R script `src/part4_coef.R`.
- **Do not run the module on real data**; it takes hours. The judge runs it.

## Context
After the bake-off picks a winner, this runner refits it on all 18 development departments, builds the 200
department-cluster refits for intervals, writes the eight published crossings, and fits the logistic odds ratios.
Long steps save their results so the run can resume.

## File: `src/part4_outputs.py` (copy exactly; end the file with a newline)
```python
"""Part 4 final outputs (prereg-part4 §5): winner refitted on all 18, 200 refits, crossings 1-8, odds ratios."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src import part4_data as p4
from src import part4_final as fn
from src import part4_folds as pf
from src import part4_tables as tb
from src.dataset import DEPT_CODES
from src.rlog import run_rscript
from src.themes import load_config

COEF_SCRIPT = Path(__file__).with_name("part4_coef.R")


def dev_frame(cells_path: str, dataset_csv: str, geo_csv: str, themes_json: str, test_json: str, keys: list[str],
              drop_unlisted: bool) -> pd.DataFrame:
    """Development cells collapsed on keys with the municipal inputs (test departments removed first)."""
    names = json.loads(Path(test_json).read_text(encoding="utf-8"))["test_departments"]
    cells = pd.read_parquet(cells_path)
    cells = cells[~cells["dep"].isin({DEPT_CODES[n] for n in names})]
    data = pd.read_csv(dataset_csv)
    inputs = p4.municipal_inputs(data, pd.read_csv(geo_csv), load_config(Path(themes_json)),
                                 pd.Series(True, index=data.index))
    return p4.frame(cells, inputs, keys, drop_unlisted)


def coefficients(frame: pd.DataFrame, keys: list[str], workdir: Path) -> tuple[pd.DataFrame, dict]:
    """Odds ratios from COEF_SCRIPT on frame (through run_rscript); raises if the fit did not converge."""
    workdir.mkdir(parents=True, exist_ok=True)
    paths = [workdir / n for n in ("tr.csv", "coef.csv", "info.json")]
    frame.to_csv(paths[0], index=False)
    run_rscript(["Rscript", str(COEF_SCRIPT), *map(str, paths), ",".join(keys)])
    info = json.loads(paths[2].read_text(encoding="utf-8"))
    if not info["convergio"]:
        raise RuntimeError("coefficient fit did not converge")
    return pd.read_csv(paths[1]), info


def crossings(frame: pd.DataFrame, p: np.ndarray, refits: np.ndarray | None, numbers: list[int],
              show: dict[int, np.ndarray] | None = None) -> dict[int, pd.DataFrame]:
    """Tables tb.CROSSINGS[n] over the frame's cells in the window; `show` maps n to an override mask."""
    w = tb.window(frame)
    cells = frame[w]
    out = {}
    for n in numbers:
        rows, cols = tb.CROSSINGS[n]
        out[n] = tb.table(cells, p[w], None if refits is None else refits[w], rows, cols,
                          None if show is None else show[n])
    return out


def main(argv: list[str]) -> int:
    """CLI: cells dataset_dev geo themes test_json bakeoff_json workdir out_dir; aggregates only in out_dir.

    Writes cruce_1.csv .. cruce_8.csv, coeficientes.csv and resumen.json. The final predictions are kept in
    workdir/final_p.npy and read back if present (resume), like the refits.
    """
    cells_path, dataset_csv, geo_csv, themes_json, test_json, bakeoff_json, workdir, out_dir = argv
    win = json.loads(Path(bakeoff_json).read_text(encoding="utf-8"))
    name = win["ganador"]
    frame = dev_frame(cells_path, dataset_csv, geo_csv, themes_json, test_json, p4.CORE, False)
    work = Path(workdir)
    work.mkdir(parents=True, exist_ok=True)
    ab = fn.final_map(name, frame, p4.CORE, name in win["recalibrados"], work / "map")
    path = work / "final_p.npy"
    if not path.exists():
        p = fn.fit_full(name, frame, frame, p4.CORE, work / "final")
        np.save(path, p if ab == (0.0, 1.0) else pf.apply_map(p, ab))
    p = np.load(path)
    refits = fn.refits(name, frame, frame, p4.CORE, ab, work / "refits")
    tables = crossings(frame, p, refits, list(range(1, 9)))
    coef, info = coefficients(frame, p4.CORE, work / "coef")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for n, t in tables.items():
        t.to_csv(out / f"cruce_{n}.csv", index=False)
    coef.to_csv(out / "coeficientes.csv", index=False)
    w = tb.window(frame)
    summary = {"ganador": name, "recalibrado": name in win["recalibrados"], "mapa": list(ab),
               "refits": int(refits.shape[1]), "celdas": len(frame), "persona_anios_ventana": int(frame["py"][w].sum()),
               "eventos_ventana": int(frame["ev"][w].sum()), "coef_convergio": info["convergio"]}
    (out / "resumen.json").write_text(json.dumps(summary, sort_keys=True) + "\n", encoding="utf-8")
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
- Only create `src/part4_outputs.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_part4_outputs.py tests/test_src_hygiene.py tests/test_r_calls.py::test_no_direct_subprocess`
  and `/opt/anaconda3/bin/python3 -m ruff check src tests`
