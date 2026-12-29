# Brief B-040: Part 4 robustness runs (exact-code brief)

## Goal
Create `src/part4_robust.py` exactly as written below. The tests in `tests/test_part4_robust.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_part4_robust.py`, `tests/test_src_hygiene.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`.** Do not open other files in `src/`;
  this module only uses, already written: `src/part4_data.py` (`CORE`, `EXTENDED`), `src/part4_final.py`
  (`final_map`, `fit_full`), `src/part4_folds.py` (`apply_map`), `src/part4_outputs.py` (`dev_frame`, `crossings`)
  and `src/part4_tables.py` (`CROSSINGS`).
- **Do not run the module on real data**; it takes hours. The judge runs it.

## Context
Three pre-registered robustness runs beside the main result: the model with adult schooling added, the winner
refitted on each of 20 imputations of unknown departure years (combined, with the main run's hidden cells), and the
winner without households where more emigrants were reported than listed.

## File: `src/part4_robust.py` (copy exactly; end the file with a newline)
```python
"""Part 4 robustness runs (prereg-part4 §5): extended model, bounding run (b) and the sensitivity run."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src import part4_data as p4
from src import part4_final as fn
from src import part4_folds as pf
from src import part4_outputs as po
from src import part4_tables as tb

N_IMP = 20


def predict(name: str, frame: pd.DataFrame, keys: list[str], recalibrate: bool, workdir: Path) -> np.ndarray:
    """Fit on all of frame and predict it; recalibrated models get their child-18 map fitted on this frame."""
    ab = fn.final_map(name, frame, keys, recalibrate, workdir / "map")
    p = fn.fit_full(name, frame, frame, keys, workdir / "fit")
    return p if ab == (0.0, 1.0) else pf.apply_map(p, ab)


def masked(t: pd.DataFrame, base: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """Apply run (a)'s `mostrado` to t (keys matched as text; groups absent from base hidden); blank hidden numbers."""
    b = base[keys].astype(str).assign(mostrado=base["mostrado"].astype(bool))
    out = t.drop(columns="mostrado").assign(_k=t[keys].astype(str).agg("|".join, axis=1))
    show = out["_k"].map(dict(zip(b[keys].agg("|".join, axis=1), b["mostrado"], strict=True))).fillna(False)
    num = [c for c in out.columns if c not in [*keys, "_k"]]
    out.loc[~show.astype(bool), num] = np.nan
    return out.drop(columns="_k").assign(mostrado=show.astype(bool).to_numpy())


def combine(tables: list[pd.DataFrame], keys: list[str]) -> pd.DataFrame:
    """Across imputations: mean observed rate, mean model probability, and its min and max, per group (sorted)."""
    g = pd.concat(tables, ignore_index=True).groupby(keys, sort=True)
    return pd.DataFrame({"tasa_observada_media": g["tasa_observada"].mean(), "p_modelo_media": g["p_modelo"].mean(),
                         "p_modelo_min": g["p_modelo"].min(), "p_modelo_max": g["p_modelo"].max()}).reset_index()


def main(argv: list[str]) -> int:
    """CLI: mode cells_dir dataset_dev geo themes test_json bakeoff_json a_dir workdir out_dir; aggregates only.

    mode is extendido, b or sensibilidad; files are written to out_dir.

    extendido: logistica and the winner with EXTENDED keys, crossings 1, 2, 9 -> extendido_{model}_cruce_{n}.csv.
    b: the winner on each cells_b_{i:02d}.parquet (predictions kept as workdir/b/p_{i:02d}.npy, resumable),
    crossings 1-8, combined over imputations, run (a)'s mask from a_dir/cruce_{n}.csv -> b_cruce_{n}.csv.
    sensibilidad: the winner without unlisted households, crossings 1, 2 -> sensibilidad_cruce_{n}.csv.
    """
    mode, cells_dir, dataset_csv, geo_csv, themes_json, test_json, bakeoff_json, a_dir, workdir, out_dir = argv
    win = json.loads(Path(bakeoff_json).read_text(encoding="utf-8"))
    name, recal = win["ganador"], set(win["recalibrados"])
    data = [dataset_csv, geo_csv, themes_json, test_json]
    work, out = Path(workdir), Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    cells_a = str(Path(cells_dir) / "cells_a.parquet")
    if mode == "extendido":
        frame = po.dev_frame(cells_a, *data, p4.EXTENDED, False)
        for m in dict.fromkeys(["logistica", name]):
            p = predict(m, frame, p4.EXTENDED, m in recal, work / "extendido" / m)
            for n, t in po.crossings(frame, p, None, [1, 2, 9]).items():
                t.to_csv(out / f"extendido_{m}_cruce_{n}.csv", index=False)
    elif mode == "b":
        per: dict[int, list[pd.DataFrame]] = {n: [] for n in range(1, 9)}
        for i in range(N_IMP):
            frame = po.dev_frame(str(Path(cells_dir) / f"cells_b_{i:02d}.parquet"), *data, p4.CORE, False)
            path = work / "b" / f"p_{i:02d}.npy"
            if not path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                np.save(path, predict(name, frame, p4.CORE, name in recal, work / "b" / f"imp_{i:02d}"))
            for n, t in po.crossings(frame, np.load(path), None, list(range(1, 9))).items():
                per[n].append(t)
        for n, ts in per.items():
            keys = sum(tb.CROSSINGS[n], [])
            base = pd.read_csv(Path(a_dir) / f"cruce_{n}.csv")
            masked(combine(ts, keys).assign(mostrado=True), base, keys).to_csv(out / f"b_cruce_{n}.csv", index=False)
    elif mode == "sensibilidad":
        frame = po.dev_frame(cells_a, *data, p4.CORE, True)
        p = predict(name, frame, p4.CORE, name in recal, work / "sensibilidad")
        for n, t in po.crossings(frame, p, None, [1, 2]).items():
            t.to_csv(out / f"sensibilidad_cruce_{n}.csv", index=False)
    else:
        raise ValueError(f"unknown mode {mode}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.

## Rules
- Only create `src/part4_robust.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_part4_robust.py tests/test_src_hygiene.py tests/test_r_calls.py::test_no_direct_subprocess`
  and `/opt/anaconda3/bin/python3 -m ruff check src tests`
