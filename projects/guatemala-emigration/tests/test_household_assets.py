"""Acceptance tests for src/household_assets.py (brief B-042): housing and appliances per household type (D-32)."""

import itertools
import json
from pathlib import Path

import duckdb
import pandas as pd
import pytest

from src import household_assets as ha

H_HEAD = ("﻿DEPARTAMENTO,MUNICIPIO,NUM_VIVIENDA,NUM_HOGAR,AREA,"
          + ",".join(f"PCH9_{c}" for c in "ABCDEFGHIJKLM") + ",PCH4,PCH8,PCH14,PCH15,PEI1,PEI2,PEI2_E")
V_HEAD = "﻿DEPARTAMENTO,MUNICIPIO,NUM_VIVIENDA,AREA,PCV1,PCV5"
P_HEAD = "DEPARTAMENTO,MUNICIPIO,NUM_VIVIENDA,NUM_HOGAR,PCP5,PCP6,PCP7,PCP12,PCP15,PCP17_A"
M_HEAD = "DEPARTAMENTO,MUNICIPIO,NUM_VIVIENDA,NUM_HOGAR,PEI3,PEI4,PEI5"
# (mun, viv, hog, area, radio..carro as 13 codes, PCH4, PCH8, PCH14, PCH15)
HOUSEHOLDS = [
    (101, 1, 1, 1, "1" * 13, "1", "1", "2", "1"),
    (101, 1, 2, 1, "2" * 13, "10", "3", "7", "2"),
    (101, 2, 1, 2, "9" * 12 + "1", "99", "6", "8", ""),
    (101, 3, 1, 2, "1" * 6 + "2" * 7, "4", "5", "1", "1"),
    (201, 1, 1, 1, "1" * 13, "1", "1", "3", "1"),
]
DWELLINGS = [(101, 1, "7"), (101, 2, "3"), (101, 3, "9")]


def _write(path: Path, head: str, rows: list[str]) -> None:
    """Write a CSV with CRLF line ends, like the raw files."""
    path.write_text("\r\n".join([head, *rows]) + "\r\n", encoding="utf-8")


def _raw(tmp_path: Path) -> None:
    """Household and dwelling files, plus one adult head per household for the rebuild."""
    _write(tmp_path / "HOGAR_BDP.csv", H_HEAD,
           [f"{m // 100},{m},{v},{h},{ar}," + ",".join(items) + f",{w},{e},{c},{r},2,0,0"
            for m, v, h, ar, items, w, e, c, r in HOUSEHOLDS])
    _write(tmp_path / "VIVIENDA_BDP.csv", V_HEAD, [f"{m // 100},{m},{v},1,1,{f}" for m, v, f in DWELLINGS])
    _write(tmp_path / "PERSONA - BDP.csv", P_HEAD,
           [f"{m // 100},{m},{v},{h},1,1,{40 + i},1,1,4" for i, (m, v, h, *_) in enumerate(HOUSEHOLDS)])
    _write(tmp_path / "MIGRACION_BDP.csv", M_HEAD, [])


def test_constants() -> None:
    """The 18 indicators of D-32, in order, and the pattern keys."""
    assert ha.INDICATORS == ["radio", "estufa", "televisor", "cable", "refrigeradora", "tanque_agua", "lavadora",
                             "computadora", "internet", "temazcal", "agua_caliente", "moto", "carro", "remesas",
                             "electricidad_red", "agua_dentro", "cocina_lena", "piso_tierra"]
    assert [ha.ITEMS[k] for k in ("radio", "carro", "remesas")] == ["PCH9_A", "PCH9_M", "PCH15"]
    assert ha.CODED == {"electricidad_red": ("PCH8", 1, 5), "agua_dentro": ("PCH4", 1, 10),
                        "cocina_lena": ("PCH14", 2, 7)}
    assert ha.FLOOR == ("piso_tierra", "PCV5", 7, 8) and ha.PATTERN == ["area", "ident", "size_b", "kids_b", "old_b"]


def test_assets(tmp_path: Path) -> None:
    """Yes, no and outside-the-base per household; the floor shared by a dwelling's households; no dwelling row."""
    _raw(tmp_path)
    con = duckdb.connect()
    ha.assets(con, tmp_path)
    got = con.execute("""SELECT mun, viv, hog, radio, carro, remesas, electricidad_red, agua_dentro, cocina_lena,
        piso_tierra FROM a ORDER BY ALL""").fetchall()
    assert got == [(101, 1, 1, 1, 1, 1, 1, 1, 1, 1), (101, 1, 2, 0, 0, 0, 0, 0, 0, 1),
                   (101, 2, 1, None, 1, None, None, None, None, 0), (101, 3, 1, 1, 0, 1, 0, 0, 0, None),
                   (201, 1, 1, 1, 1, 1, 1, 1, 0, None)]
    assert con.execute("SELECT estufa, temazcal FROM a WHERE viv = 3").fetchone() == (1, 0)


def test_asset_counts() -> None:
    """Grouped by department and 2008 pattern; a household absent in 2008 gets size '0'; NULLs leave the base."""
    con = duckdb.connect()
    con.execute("""CREATE TABLE ht AS SELECT * FROM (VALUES (101, 1, 1, 1, 1, 3), (101, 2, 1, 1, 1, 3),
        (101, 3, 1, 1, 2, 1), (201, 1, 1, 2, 1, 3)) t(mun, viv, hog, dep, area, ident)""")
    con.execute("""CREATE TABLE hy AS SELECT * FROM (VALUES (101, 1, 1, 2008, 3, 1, 0), (101, 2, 1, 2008, 4, 2, 0),
        (101, 1, 1, 2009, 9, 9, 9), (201, 1, 1, 2008, 8, 3, 1)) t(mun, viv, hog, t, size, kids, old)""")
    cols = ", ".join(f"{v} {n}" for n, v in zip(ha.INDICATORS, ["1"] * 17 + ["NULL"], strict=True))
    con.execute(f"""CREATE TABLE a AS SELECT mun, viv, hog, {cols} FROM ht""")
    con.execute("UPDATE a SET radio = 0 WHERE viv = 2 AND mun = 101")
    con.execute("UPDATE a SET carro = NULL WHERE viv = 1 AND mun = 101")
    got = ha.asset_counts(con)
    assert got[["dep", "area", "ident", "size_b", "kids_b", "old_b", "hogares"]].values.tolist() == [
        [1, 1, 3, "3-4", "1-2", "0", 2], [1, 2, 1, "0", "0", "0", 1], [2, 1, 3, "7+", "3+", "1+", 1]]
    assert got["radio_si"].tolist() == [1, 1, 1] and got["radio_base"].tolist() == [2, 1, 1]
    assert got["carro_si"].tolist() == [1, 1, 1] and got["carro_base"].tolist() == [1, 1, 1]
    assert got["piso_tierra_si"].tolist() == [0, 0, 0] and got["piso_tierra_base"].tolist() == [0, 0, 0]
    assert list(got.columns[:7]) == ["dep", "area", "ident", "size_b", "kids_b", "old_b", "hogares"]
    assert list(got.columns[7:9]) == ["radio_si", "radio_base"] and len(got.columns) == 7 + 36


def _counts() -> pd.DataFrame:
    """Build counts for three patterns in departments 1 (development) and 9 (test)."""
    rows = [(1, 1, 3, "1-2", "0", "0", 10, 4, 8), (1, 2, 1, "7+", "3+", "0", 20, 15, 20),
            (9, 1, 3, "1-2", "0", "0", 50, 50, 50), (1, 1, 3, "0", "0", "0", 7, 7, 7)]
    df = pd.DataFrame(rows, columns=["dep", "area", "ident", "size_b", "kids_b", "old_b", "hogares", "si", "base"])
    for n in ha.INDICATORS:
        df[f"{n}_si"], df[f"{n}_base"] = df["si"], df["base"]
    df.loc[0, "carro_si"] = 2
    return df.drop(columns=["si", "base"])


def _patterns() -> pd.DataFrame:
    """All 192 patterns read back from CSV text (kids '0' becomes a number); type 1 for size 1-2, else 2."""
    grid = itertools.product([1, 2], [1, 2, 3, 4], ["1-2", "3-4", "5-6", "7+"], ["0", "1-2", "3+"], ["0", "1+"])
    df = pd.DataFrame(list(grid), columns=ha.PATTERN)
    df["tipo"] = (df["size_b"] != "1-2").astype(int) + 1
    df["prob_tipo"] = 0.9
    return df.assign(kids_b=df["kids_b"].replace({"0": 0}))


def test_by_type() -> None:
    """Development only, size '0' out; shares per type and for all; patterns matched as text."""
    got = ha.by_type(_counts(), _patterns(), {1})
    assert got["tipo"].unique().tolist() == ["1", "2", "todos"] and len(got) == 3 * 18
    radio = got[got["indicador"] == "radio"].set_index("tipo")
    assert radio[["hogares", "si", "base"]].values.tolist() == [[10, 4, 8], [20, 15, 20], [30, 19, 28]]
    assert radio["cuota"].tolist() == pytest.approx([0.5, 0.75, 19 / 28])
    assert got.query("tipo == '1' and indicador == 'carro'")["cuota"].iloc[0] == pytest.approx(0.25)
    assert list(got.columns) == ["tipo", "hogares", "indicador", "si", "base", "cuota"]
    with pytest.raises(ValueError, match="no type"):
        pats = _patterns()
        ha.by_type(_counts(), pats[~((pats["ident"] == 3) & (pats["size_b"] == "1-2") & (pats["area"] == 1))], {1})


def test_main(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """End to end on the fixture: department 2 is the test department and stays out."""
    _raw(tmp_path)
    xw = tmp_path / "xw.csv"
    xw.write_text("cod_2018,municipio_2018,cod_padre_2018\n514,Sipacate,507\n", encoding="utf-8")
    pats = tmp_path / "pat.csv"
    _patterns().to_csv(pats, index=False)
    tj = tmp_path / "t.json"
    tj.write_text(json.dumps({"test_departments": ["El Progreso"]}), encoding="utf-8")
    assert ha.main([str(tmp_path), str(xw), str(pats), str(tj), str(tmp_path / "o/bienes.csv")]) == 0
    assert json.loads(capsys.readouterr().out) == {"hogares": 5, "desarrollo": 4}
    got = pd.read_csv(tmp_path / "o/bienes.csv", dtype={"tipo": str})
    floor = got.query("tipo == 'todos' and indicador == 'piso_tierra'").iloc[0]
    assert (floor["si"], floor["base"]) == (2, 3)
    lena = got.query("tipo == 'todos' and indicador == 'cocina_lena'").iloc[0]
    assert (lena["si"], lena["base"]) == (1, 3)


def test_main_stops_on_duplicate_dwelling(tmp_path: Path) -> None:
    """A dwelling listed twice would double its households: the run stops."""
    _raw(tmp_path)
    _write(tmp_path / "VIVIENDA_BDP.csv", V_HEAD,
           [f"{m // 100},{m},{v},1,1,{f}" for m, v, f in [*DWELLINGS, DWELLINGS[0]]])
    xw = tmp_path / "xw.csv"
    xw.write_text("cod_2018,municipio_2018,cod_padre_2018\n514,Sipacate,507\n", encoding="utf-8")
    pats = tmp_path / "pat.csv"
    _patterns().to_csv(pats, index=False)
    tj = tmp_path / "t.json"
    tj.write_text(json.dumps({"test_departments": []}), encoding="utf-8")
    with pytest.raises(ValueError, match="7 asset rows for 5 households"):
        ha.main([str(tmp_path), str(xw), str(pats), str(tj), str(tmp_path / "o.csv")])
