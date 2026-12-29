"""Tests for src/publish_aggregates.py (M6 T-602): the agent's DuckDB holds only allow-listed published tables."""

import json
from pathlib import Path

import duckdb
import pandas as pd
import pytest
import yaml

from src import publish_aggregates as pa

FILAS_COLS = "cuadro,departamento,fila,municipio_ocr,muni_2002,nota\n"
LONG_COLS = "cuadro,departamento,municipio_ocr,fila,variable,valor,pagina_pdf,estado,lectores\n"


def _filas(tmp: Path) -> str:
    p = tmp / "filas.csv"
    p.write_text(
        FILAS_COLS
        + "A1,Zacapa,1,Gualán,1903,\nA1,Zacapa,0,Zacapa,1901,\nA2,Zacapa,0,Zacapa,1901,\n"
        + "A2,Zacapa,1,Gualán,1903,\nA1,Petén,0,Flores,1701,\n",
        encoding="utf-8",
    )
    return str(p)


def _long(tmp: Path) -> str:
    p = tmp / "long.csv"
    p.write_text(
        LONG_COLS
        + "A1,Zacapa,Zacapa,0,poblacion_total,1000,10,verificado: suma de municipios = departamento,\n"
        + "A1,Zacapa,Gualán,1,poblacion_total,500,10,verificado A1: dos lectores + suma,\n"
        + "A2,Zacapa,Zacapa,0,menores,,11,dudoso: sin valor aceptado,\n"
        + "A2,Zacapa,Gualán,1,menores,40,11,dudoso: sin valor aceptado,\n"
        + "A2,Zacapa,Gualán,1,promedio_x,5.47,11,promedio: no verificable por suma,\n"
        + "A2,Zacapa,Gualán,1,hombres,250,11,verificado: suma de municipios = departamento,\n",
        encoding="utf-8",
    )
    return str(p)


def test_municipios_one_row_per_code_from_a1(tmp_path: Path) -> None:
    out = pa.municipios(_filas(tmp_path))
    assert list(out.columns) == ["muni_2002", "municipio", "departamento"]
    assert out["muni_2002"].tolist() == [1701, 1901, 1903]
    assert out["municipio"].tolist() == ["Flores", "Zacapa", "Gualán"]
    assert out.index.tolist() == [0, 1, 2]


def test_censo2002_keeps_only_accepted_values(tmp_path: Path) -> None:
    out = pa.censo2002(_long(tmp_path), _filas(tmp_path))
    assert list(out.columns) == ["muni_2002", "cuadro", "variable", "valor", "pagina_pdf", "estado"]
    assert out["muni_2002"].tolist() == [1901, 1903, 1903]
    assert out["variable"].tolist() == ["poblacion_total", "poblacion_total", "hombres"]
    assert out["valor"].tolist() == [1000.0, 500.0, 250.0]
    assert str(out["muni_2002"].dtype) == "int64"
    assert out.index.tolist() == [0, 1, 2]


def test_censo2002_refuses_a_row_without_code(tmp_path: Path) -> None:
    long = Path(_long(tmp_path))
    long.write_text(long.read_text(encoding="utf-8") + "A1,Zacapa,Nadie,7,hombres,3,10,verificado: x,\n")
    with pytest.raises(ValueError, match="without muni_2002"):
        pa.censo2002(str(long), _filas(tmp_path))


def _csv(tmp: Path, name: str, text: str) -> str:
    p = tmp / name
    p.write_text(text, encoding="utf-8")
    return str(p)


def test_build_writes_each_table_and_counts(tmp_path: Path) -> None:
    a = _csv(tmp_path, "a.csv", "x,y\n1,2\n3,\n")
    b = _csv(tmp_path, "b.csv", "k\nuno\ndos\ntres\n")
    db = tmp_path / "sub" / "agg.duckdb"
    counts = pa.build([{"name": "tabla_a", "path": a}, {"name": "tabla_b", "path": b}], str(db))
    assert counts == {"tabla_a": 2, "tabla_b": 3}
    con = duckdb.connect(str(db), read_only=True)
    names = sorted(r[0] for r in con.execute("SELECT table_name FROM information_schema.tables").fetchall())
    assert names == ["tabla_a", "tabla_b"]
    assert con.execute("SELECT count(*) FROM tabla_a WHERE y IS NULL").fetchone() == (1,)
    con.close()


def test_build_replaces_an_existing_file(tmp_path: Path) -> None:
    a = _csv(tmp_path, "a.csv", "x\n1\n")
    db = tmp_path / "agg.duckdb"
    pa.build([{"name": "vieja", "path": a}], str(db))
    pa.build([{"name": "nueva", "path": a}], str(db))
    con = duckdb.connect(str(db), read_only=True)
    names = [r[0] for r in con.execute("SELECT table_name FROM information_schema.tables").fetchall()]
    con.close()
    assert names == ["nueva"]


@pytest.mark.parametrize("name", ["Tabla", "t; DROP TABLE x", "1t", "t-a", ""])
def test_build_refuses_bad_names(tmp_path: Path, name: str) -> None:
    a = _csv(tmp_path, "a.csv", "x\n1\n")
    db = tmp_path / "agg.duckdb"
    with pytest.raises(ValueError, match="bad table name"):
        pa.build([{"name": name, "path": a}], str(db))
    assert not db.exists()


def test_build_refuses_a_missing_file(tmp_path: Path) -> None:
    db = tmp_path / "agg.duckdb"
    with pytest.raises(ValueError, match="missing table file"):
        pa.build([{"name": "t", "path": str(tmp_path / "no.csv")}], str(db))
    assert not db.exists()


def test_main_on_the_real_allow_list(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    db = tmp_path / "agg.duckdb"
    assert pa.main(["config/agent.yaml", str(db)]) == 0
    counts = json.loads(capsys.readouterr().out)
    allowed = yaml.safe_load(Path("config/agent.yaml").read_text(encoding="utf-8"))["allowed_tables"]
    assert sorted(counts) == sorted(t["name"] for t in allowed)
    assert counts["municipios"] == 331
    assert counts["gap_map"] == 331
    assert counts["censo2002"] == 77123 - 74 - 1655
    con = duckdb.connect(str(db), read_only=True)
    assert con.execute("SELECT count(*) FROM gap_map WHERE y IS NULL").fetchone() == (17,)
    assert con.execute("SELECT count(*) FROM gap_map WHERE y IS NOT NULL AND (y < 10 OR n < 1000)").fetchone() == (0,)
    shown = con.execute("SELECT count(*) FROM remesas_municipio WHERE NOT mostrado AND si IS NOT NULL").fetchone()
    assert shown == (0,)
    name = con.execute("SELECT municipio FROM municipios WHERE muni_2002 = 101").fetchone()
    assert name == ("Guatemala",)
    con.close()
    assert pd.read_csv("reports/gap_map.csv")["y"].isna().sum() == 17
