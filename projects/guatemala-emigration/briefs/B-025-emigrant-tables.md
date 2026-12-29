# Brief B-025: emigrant cross-tabulations (exact-code brief)

## Goal
Create `src/emigrant_tables.py` exactly as written below. The tests in `tests/test_emigrant_tables.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_emigrant_tables.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`.** Do not open other files in `src/`;
  this module only uses `DEPT_CODES` (department name to code) from `src/dataset.py`.
- **Never open or print the raw census files** under `~/Documents/Datos Guatemala/`. The last test reads them through
  the code; that is all.

## Context
Counts of listed emigrants who left in 2008–2018, by sex and age at departure, by department and by area, with the
emigrants whose year was not declared in their own column. These are cross-tabulations, not a clustering. A cell
under 10 emigrants is hidden, and so are the cells that would let someone recover it from the totals.

## File: `src/emigrant_tables.py` (copy exactly; end the file with a newline)
```python
"""Emigrant cross-tabulations (design-part3 §4): counts of listed emigrants, not a clustering; small cells hidden."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.dataset import DEPT_CODES

MIN_CELL = 10
AGE_BANDS = ["<15", "15-17", "18-29", "30-44", "45+"]
PERIODS = ["2008-2012", "2013-2018", "no_declarado"]
TABLES = {"sexo_edad": ["sexo", "edad"], "departamento": ["departamento"], "area": ["area"]}


def load(path: Path, depts: set[int]) -> pd.DataFrame:
    """Load emigrants of `depts` who left 2008-2018 or in year 9999: sexo, edad band, departamento, area, periodo."""
    m = pd.read_csv(path, usecols=["DEPARTAMENTO", "AREA", "PEI3", "PEI4", "PEI5"], dtype="int64",
                    encoding="utf-8-sig")
    m = m[m["DEPARTAMENTO"].isin(depts) & (m["PEI5"].between(2008, 2018) | (m["PEI5"] == 9999))]
    edad = pd.cut(m["PEI4"], [-1, 14, 17, 29, 44, np.inf], labels=AGE_BANDS).astype(str)
    periodo = np.select([m["PEI5"] <= 2012, m["PEI5"] <= 2018], PERIODS[:2], PERIODS[2])
    return pd.DataFrame({"sexo": m["PEI3"].map({1: "hombre", 2: "mujer"}), "edad": edad,
                         "departamento": m["DEPARTAMENTO"], "area": m["AREA"].map({1: "urbana", 2: "rural"}),
                         "periodo": periodo}).reset_index(drop=True)


def crosstab(df: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """Count by keys (rows) x PERIODS (columns); every combination of seen key values kept (zeros too).

    Rows follow AGE_BANDS order for `edad` and sorted order for every other key.
    """
    t = df.groupby(keys + ["periodo"]).size().unstack("periodo", fill_value=0)
    levels = [AGE_BANDS if k == "edad" else sorted(df[k].unique()) for k in keys]
    full = pd.MultiIndex.from_product(levels, names=keys) if len(keys) > 1 else pd.Index(levels[0], name=keys[0])
    return t.reindex(index=full, columns=PERIODS, fill_value=0).astype("int64")


def suppress(t: pd.DataFrame) -> pd.DataFrame:
    """Hide cells under MIN_CELL, then the complementary cells; returns nullable integers (hidden = <NA>).

    Complementary rule: in any row or column with exactly one hidden cell and another cell showing, also hide that
    line's smallest shown cell (first in order on a tie); repeat until no line has a single hidden cell.
    """
    out = t.astype(float).where(t >= MIN_CELL)
    changed = True
    while changed:
        changed = False
        for axis in (1, 0):
            lines = out if axis == 1 else out.T
            for label, line in lines.iterrows():
                if line.isna().sum() == 1 and line.notna().any():
                    col = line.dropna().idxmin()
                    if axis == 1:
                        out.loc[label, col] = np.nan
                    else:
                        out.loc[col, label] = np.nan
                    changed = True
    return out.astype("Int64")


def main(argv: list[str]) -> int:
    """CLI: migracion_csv test_json out_dir; writes one CSV per table (development departments only)."""
    path, test_json, out_dir = argv
    names = json.loads(Path(test_json).read_text(encoding="utf-8"))["test_departments"]
    dev = set(DEPT_CODES.values()) - {DEPT_CODES[n] for n in names}
    df = load(Path(path), dev)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    hidden = {}
    for name, keys in TABLES.items():
        t = suppress(crosstab(df, keys))
        hidden[name] = int(t.isna().sum().sum())
        t.reset_index().to_csv(out / f"emigrantes_{name}.csv", index=False)
    print(json.dumps({"emigrantes": len(df), "celdas_ocultas": hidden}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.

## Rules
- Only create `src/emigrant_tables.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_emigrant_tables.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
