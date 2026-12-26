"""Emigrant cross-tabulations (design-part3 §4): counts of listed emigrants, not a clustering; small cells hidden."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.cli import arguments
from src.dataset import DEPT_CODES
from src.emigrant_years import FIRST_YEAR, LAST_YEAR, NOT_DECLARED

MIN_CELL = 10
SPLIT_YEAR = 2012
AGE_BANDS = ["<15", "15-17", "18-29", "30-44", "45+"]
PERIODS = ["2008-2012", "2013-2018", "no_declarado"]
TABLES = {"sexo_edad": ["sexo", "edad"], "departamento": ["departamento"], "area": ["area"]}


def load(path: Path, depts: set[int]) -> pd.DataFrame:
    """Load emigrants of `depts` who left 2008-2018 or in year 9999: sexo, edad band, departamento, area, periodo."""
    m = pd.read_csv(path, usecols=["DEPARTAMENTO", "AREA", "PEI3", "PEI4", "PEI5"], dtype="int64",
                    encoding="utf-8-sig")
    m = m[m["DEPARTAMENTO"].isin(depts) & (m["PEI5"].between(FIRST_YEAR, LAST_YEAR) | (m["PEI5"] == NOT_DECLARED))]
    edad = pd.cut(m["PEI4"], [-1, 14, 17, 29, 44, np.inf], labels=AGE_BANDS).astype(str)
    periodo = np.select([m["PEI5"] <= SPLIT_YEAR, m["PEI5"] <= LAST_YEAR], PERIODS[:2], PERIODS[2])
    return pd.DataFrame({"sexo": m["PEI3"].map({1: "hombre", 2: "mujer"}), "edad": edad,
                         "departamento": m["DEPARTAMENTO"], "area": m["AREA"].map({1: "urbana", 2: "rural"}),
                         "periodo": periodo}).reset_index(drop=True)


def crosstab(df: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """Count by keys (rows) x PERIODS (columns); every combination of seen key values kept (zeros too).

    Rows follow AGE_BANDS order for `edad` and sorted order for every other key.
    """
    t = df.groupby([*keys, "periodo"]).size().unstack("periodo", fill_value=0)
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
    path, test_json, out_dir = arguments(argv, "path test_json out_dir")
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
    print(json.dumps({"emigrantes": len(df), "celdas_ocultas": hidden}, sort_keys=True))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
