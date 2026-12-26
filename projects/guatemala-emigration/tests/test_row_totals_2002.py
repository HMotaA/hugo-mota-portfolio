"""Every 2002 municipal row adds up to its printed totals (docs/rule-row-totals.md, F23 and F32)."""

import csv
from pathlib import Path

import pandas as pd
import pytest

HERE = Path(__file__).resolve().parents[1]
INE = HERE / "data/ine2002"
CORRECTIONS = INE / "correcciones_filas_2002.csv"
LONG = INE / "censo2002_municipios_formato_largo.csv"
TABLES = sorted(p.name.split("_")[1] for p in INE.glob("cuadro_*_municipios.csv"))
N_IDENTITIES = 41
KEY = ["cuadro", "departamento", "fila", "variable"]


def _table(name: str, level: str) -> pd.DataFrame:
    """Return one wide table at 'departamentos' or 'municipios' level."""
    return pd.read_csv(INE / f"cuadro_{name}_{level}.csv")


def identities(name: str) -> list[tuple[str, list[str]]]:
    """Return every (total, run of columns) whose sum holds in all 22 departments of the printed report."""
    cols = list(_table(name, "municipios").columns[3:])
    dept = _table(name, "departamentos")
    dept = dept[~dept.iloc[:, 0].astype(str).str.contains("Total", case=False)]
    assert len(dept) == 22, name
    found = []
    for total in cols:
        for a in range(len(cols)):
            for b in range(a + 1, len(cols)):
                parts = cols[a : b + 1]
                if total in parts or dept[[total, *parts]].isna().any().any() or not dept[total].any():
                    continue
                if (dept[parts].sum(axis=1) - dept[total]).abs().max() < 0.5:
                    found.append((total, parts))
    return found


def misses(muni: pd.DataFrame, ids: list[tuple[str, list[str]]]) -> list[tuple[str, int, str, float]]:
    """Return (department, row, total, gap) for each row whose complete cells do not add up."""
    out = []
    for total, parts in ids:
        gap = muni[total] - muni[parts].sum(axis=1, skipna=False)
        for i in gap[gap.abs() > 0.5].index:
            out.append((str(muni["departamento"][i]), int(muni["fila"][i]), total, float(gap[i])))
    return out


@pytest.fixture(scope="module")
def ids() -> dict[str, list[tuple[str, list[str]]]]:
    """Return the identities of every table."""
    return {t: identities(t) for t in TABLES}


def test_the_search_still_finds_every_identity(ids) -> None:
    """A renamed or lost column would silently shrink the check, so the number of sums is pinned."""
    assert sum(len(v) for v in ids.values()) == N_IDENTITIES


def test_every_municipal_row_adds_up(ids) -> None:
    """No row of any table misses a printed total."""
    assert {t: m for t in TABLES if (m := misses(_table(t, "municipios"), ids[t]))} == {}


def test_a_swap_that_keeps_the_column_is_caught(ids) -> None:
    """Moving 3 people between two rows of one column (the error found) fails the row check."""
    muni = _table("A2", "municipios")
    column_before = muni["idioma_otro"].sum()
    muni.loc[0, "idioma_otro"] += 3
    muni.loc[1, "idioma_otro"] -= 3
    assert muni["idioma_otro"].sum() == column_before
    assert len(misses(muni, ids["A2"])) == 2


def test_wide_and_long_files_agree() -> None:
    """Every wide cell equals the long file's value."""
    long = pd.read_csv(LONG)
    for name in TABLES:
        wide = _table(name, "municipios").melt(
            id_vars=["departamento", "municipio_ocr", "fila"], var_name="variable", value_name="ancho"
        )
        both = long[long["cuadro"] == name].merge(wide, on=["departamento", "fila", "variable"], validate="one_to_one")
        assert len(both) == len(wide), name
        assert ((both["valor"] == both["ancho"]) | (both["valor"].isna() & both["ancho"].isna())).all(), name


def test_columns_still_add_up_after_the_corrections() -> None:
    """In each corrected column the municipalities still sum to the department, and the changes cancel out."""
    fixes = pd.read_csv(CORRECTIONS)
    assert len(fixes) == 15
    assert not fixes.duplicated(["cuadro", "departamento", "fila"]).any()
    assert (fixes["valor"] != fixes["valor_anterior"]).all()
    net = (fixes["valor"] - fixes["valor_anterior"]).groupby([fixes[k] for k in KEY if k != "fila"]).sum()
    assert (net == 0).all()
    for cuadro, dep, var in net.index:
        muni, dept = _table(cuadro, "municipios"), _table(cuadro, "departamentos")
        printed = dept.loc[dept.iloc[:, 0] == dep, var].item()
        assert muni.loc[muni["departamento"] == dep, var].sum() == printed


def test_corrections_are_in_the_long_file_and_marked() -> None:
    """Each corrected cell holds the new value, says it was corrected, and no other cell says so."""
    with LONG.open(encoding="utf-8", newline="") as f:
        marked = {tuple(r[k] for k in KEY): r["valor"] for r in csv.DictReader(f) if "corregido" in r["estado"]}
    with CORRECTIONS.open(encoding="utf-8", newline="") as f:
        assert marked == {tuple(r[k] for k in KEY): r["valor"] for r in csv.DictReader(f)}


def test_both_blind_readers_gave_the_corrected_value() -> None:
    """The published readings back every correction, and the control rows needed none."""
    reads = pd.read_csv(HERE / "reports/extraction/relectura_filas_2002.csv")
    assert len(reads) == 396
    fixes = pd.read_csv(CORRECTIONS).merge(reads, on=KEY, validate="one_to_one")
    assert len(fixes) == 15
    assert (fixes["valor"] == fixes["lector_a"]).all()
    assert (fixes["valor"] == fixes["lector_b"]).all()
    differ = reads[(reads["lector_a"] != reads["valor_publicado"]) | (reads["lector_b"] != reads["valor_publicado"])]
    assert (differ["grupo"] == "objetivo").sum() == 15
    assert (differ["grupo"] == "control").sum() == 1
