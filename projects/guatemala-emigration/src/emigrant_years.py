"""Emigrants by department and year of leaving (M8 T-804a): emigrants still abroad in 2018; small cells hidden."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.cli import need
from src.dataset import DEPT_CODES

MIN_CELL = 10
NOT_DECLARED = 9999
FIRST_YEAR = 2008
LAST_YEAR = 2018
SPLIT_YEAR = 2012
YEARS = [str(y) for y in range(FIRST_YEAR, LAST_YEAR + 1)] + ["no_declarado"]
LINES = [["departamento", "periodo"], ["anio"]]
COLUMNS = ["departamento", "anio", "periodo", "emigrantes"]
N_ARGS = 2


def period_of(anio: str) -> str:
    """Return the published period of a year label: 2008-2012, 2013-2018 or no_declarado."""
    if anio == "no_declarado":
        return "no_declarado"
    return "2008-2012" if int(anio) <= SPLIT_YEAR else "2013-2018"


def load_years(path: Path) -> pd.DataFrame:
    """Return departamento (int) and anio (a YEARS label) for emigrants who left 2008-2018 or in year 9999."""
    m = pd.read_csv(path, usecols=["DEPARTAMENTO", "PEI5"], dtype="int64", encoding="utf-8-sig")
    m = m[m["PEI5"].between(FIRST_YEAR, LAST_YEAR) | (m["PEI5"] == NOT_DECLARED)]
    anio = np.where(m["PEI5"] == NOT_DECLARED, "no_declarado", m["PEI5"].astype(str))
    return pd.DataFrame({"departamento": m["DEPARTAMENTO"].to_numpy(), "anio": anio})


def count_long(df: pd.DataFrame, depts: list[int]) -> pd.DataFrame:
    """Return COLUMNS for every department in `depts` x YEARS, zeros kept, sorted by department then YEARS order."""
    counts = df.groupby(["departamento", "anio"]).size()
    idx = pd.MultiIndex.from_product([sorted(depts), YEARS], names=["departamento", "anio"])
    t = counts.reindex(idx, fill_value=0).rename("emigrantes").reset_index()
    t["periodo"] = t["anio"].map(period_of)
    return t[COLUMNS].astype({"departamento": "int64", "emigrantes": "int64"})


def hide(t: pd.DataFrame) -> pd.DataFrame:
    """Hide counts under MIN_CELL, then complementary cells; emigrantes becomes Int64 with <NA> when hidden.

    Complementary rule: a group of rows equal on one LINES key set with exactly one hidden cell and at least one
    shown cell also hides its smallest shown cell (first in row order on a tie); repeat until no group changes.
    """
    out = t.copy()
    shown = out["emigrantes"] >= MIN_CELL
    changed = True
    while changed:
        changed = False
        for keys in LINES:
            for _, group in out.groupby(keys, sort=False):
                idx = group.index
                s = shown.loc[idx]
                if (~s).sum() == 1 and s.any():
                    shown.loc[out.loc[idx][s.to_numpy()]["emigrantes"].idxmin()] = False
                    changed = True
    out["emigrantes"] = out["emigrantes"].astype("Int64").where(shown)
    return out


def main(argv: list[str]) -> int:
    """CLI: migracion_csv out_csv; writes the long table for all 22 departments and prints a summary line."""
    if len(argv) != N_ARGS:
        raise ValueError(f"usage: emigrant_years <migracion_csv> <out_csv>; got {len(argv)} arguments")
    path, out_csv = argv
    need(path)
    df = load_years(Path(path))
    t = hide(count_long(df, sorted(DEPT_CODES.values())))
    Path(out_csv).parent.mkdir(parents=True, exist_ok=True)
    t.to_csv(out_csv, index=False)
    summary = {"emigrantes": len(df), "celdas": len(t), "celdas_ocultas": int(t["emigrantes"].isna().sum())}
    sys.stdout.write(json.dumps(summary) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
