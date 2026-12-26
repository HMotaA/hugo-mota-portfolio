"""Acceptance tests for src/dataset.py (brief B-002). Do not edit."""

import json
import math
from pathlib import Path

import pandas as pd
import pytest

from src import dataset as d

HERE = Path(__file__).resolve().parent.parent

LONG = """cuadro,departamento,municipio_ocr,fila,variable,valor,pagina_pdf,estado,lectores
A1,Santa Rosa,Cuilapa,0,poblacion_total,1000,80,verificado: suma de municipios = departamento,
A1,Santa Rosa,Guazacapan,1,poblacion_total,300,80,verificado: suma de municipios = departamento,
A1,Santa Rosa,Santa Maria Ixhuatan,2,poblacion_total,500,80,verificado: suma de municipios = departamento,
A2,Santa Rosa,Cuilapa,0,indigena,10,85,verificado A1: dos lectores + suma,"Vision, Qwen4"
A2,Santa Rosa,Santa Maria Ixhuatan,1,indigena,50,85,verificado: suma de municipios = departamento,
A2,Santa Rosa,Guazacapan,2,indigena,,85,dudoso: sin valor aceptado,
C1,Santa Rosa,Cuilapa,0,promedio_personas_hogar_total,511,200,promedio: no verificable por suma,
C1,Santa Rosa,Cuilapa,0,hogares_con_discapacidad,40,200,verificado: suma de municipios = departamento,
A1,San Marcos,Ocos,0,poblacion_total,900,90,verificado: suma de municipios = departamento,
"""
KEYS = """cuadro,departamento,fila,municipio_ocr,muni_2002,nota
A1,Santa Rosa,0,Cuilapa,601,
A1,Santa Rosa,1,Guazacapan,611,
A1,Santa Rosa,2,Santa Maria Ixhuatan,610,
A2,Santa Rosa,0,Cuilapa,601,
A2,Santa Rosa,1,Santa Maria Ixhuatan,610,orden inverso
A2,Santa Rosa,2,Guazacapan,611,orden inverso
C1,Santa Rosa,0,Cuilapa,601,
A1,San Marcos,0,Ocos,1218,
"""
C16 = (
    "departamento,pct_total,pct_urbana,pct_rural,hogares_con_emigrante_aprox,total_hogares_C2,"
    "tasa_hogares_con_emigrante_pct,estado\n"
    "Santa Rosa,2.1,1.3,2.8,2777,58000,4.79,verificado\n"
    "San Marcos,8.6,3.5,13.6,11372,160000,7.11,verificado\n"
)
TARGET = (
    "muni_2002,departamento,hogares,hogares_pei1,hogares_emig_2008_2018,hogares_emig_2009_2018,"
    "hogares_emig_cota_sup,emigrantes_2008_2018,emigrantes_9999,emigrantes_sin_detalle\n"
    "601,6,900,60,40,35,50,45,3,4\n"
    "610,6,450,20,10,9,15,11,1,2\n"
    "611,6,280,9,5,5,8,6,0,1\n"
)
ARGS = ("long", "keys", "c16", "target", "test", "out")


@pytest.fixture()
def files(tmp_path: Path) -> dict[str, Path]:
    """Small files shaped like the real ones: a swapped A2 order, a doubtful cell, an average, a test department."""
    paths = {}
    for name, text in {"long": LONG, "keys": KEYS, "c16": C16, "target": TARGET}.items():
        paths[name] = tmp_path / f"{name}.csv"
        paths[name].write_text(text, encoding="utf-8")
    paths["test"] = tmp_path / "test.json"
    paths["test"].write_text(json.dumps({"test_departments": ["San Marcos"]}), encoding="utf-8")
    paths["out"] = tmp_path / "out" / "dataset_dev.csv"
    return paths


def test_load_inputs_codes_and_drops_averages(files: dict[str, Path]) -> None:
    """Rows get their code through the key (swap respected); 'promedio' cells are dropped; doubtful stays NaN."""
    x = d.load_inputs(files["long"], files["keys"])
    assert list(x.columns) == ["muni_2002", "cuadro", "variable", "valor"]
    assert str(x["muni_2002"].dtype) == "int64" and str(x["valor"].dtype) == "float64"
    assert "promedio_personas_hogar_total" not in set(x["variable"])
    a2 = x[x.cuadro == "A2"].set_index("muni_2002")["valor"]
    assert a2[610] == 50 and math.isnan(a2[611]) and a2[601] == 10


def test_load_inputs_refuses_unkeyed_row(files: dict[str, Path], tmp_path: Path) -> None:
    """A 2002 row with no key is an error, never silently dropped."""
    bad = tmp_path / "keys_bad.csv"
    bad.write_text("\n".join(KEYS.strip().splitlines()[:-1]) + "\n", encoding="utf-8")
    with pytest.raises(ValueError):
        d.load_inputs(files["long"], bad)


def test_to_wide_names_and_order(files: dict[str, Path]) -> None:
    """One row per municipality, columns '<cuadro>__<variable>' lower-case and sorted, after muni_2002."""
    w = d.to_wide(d.load_inputs(files["long"], files["keys"]))
    assert list(w.columns) == ["muni_2002", "a1__poblacion_total", "a2__indigena", "c1__hogares_con_discapacidad"]
    assert w["muni_2002"].tolist() == [601, 610, 611, 1218]
    assert w.set_index("muni_2002").loc[611, "a1__poblacion_total"] == 300


def test_earlier_rate(files: dict[str, Path]) -> None:
    """Department names become codes; the rate column is renamed."""
    r = d.earlier_rate(files["c16"])
    assert list(r.columns) == ["departamento", "emig_previa_1992_2002_pct"]
    assert r.set_index("departamento").loc[6, "emig_previa_1992_2002_pct"] == 4.79


def test_main_builds_development_rows_only(files: dict[str, Path], capsys: pytest.CaptureFixture[str]) -> None:
    """The output has the target rows only (no test department), the earlier rate and the 2002 columns."""
    assert d.main([str(files[k]) for k in ARGS]) == 0
    assert json.loads(capsys.readouterr().out) == {"rows": 3, "columns": 14}
    out = pd.read_csv(files["out"])
    assert out["muni_2002"].tolist() == [601, 610, 611]
    assert out.columns[10] == "emig_previa_1992_2002_pct"
    assert out["emig_previa_1992_2002_pct"].tolist() == [4.79, 4.79, 4.79]
    assert out.set_index("muni_2002").loc[610, "a2__indigena"] == 50


def test_main_refuses_target_with_test_rows(files: dict[str, Path]) -> None:
    """A target file that holds a test department's row stops the build."""
    files["target"].write_text(TARGET + "1218,12,100,5,4,4,5,4,0,0\n", encoding="utf-8")
    with pytest.raises(ValueError):
        d.main([str(files[k]) for k in ARGS])


def test_real_data_shape() -> None:
    """On the committed files: 331 keyed 2002 municipalities, 266 development rows, no test department."""
    w = d.to_wide(d.load_inputs(HERE / "data/ine2002/censo2002_municipios_formato_largo.csv",
                                HERE / "data/crosswalk/filas_2002_a_codigo.csv"))
    assert len(w) == 331
    rate = d.earlier_rate(HERE / "data/ine2002/cuadro_16_hogares_con_emigrante_1992_2002_departamentos.csv")
    out = d.build(w, rate, pd.read_csv(HERE / "data/derived/target_2018_dev.csv"))
    assert len(out) == 266 and not out["departamento"].isin([2, 10, 12, 15]).any()
    assert (out["a1__poblacion_total"] > 0).all()


def test_department_codes_agree_with_the_municipality_codes() -> None:
    """Catches two swapped department codes: a municipality's code starts with its department's official code."""
    keys = pd.read_csv(HERE / "data/crosswalk/filas_2002_a_codigo.csv").dropna(subset=["muni_2002"])
    pairs = set(zip(keys["departamento"], (keys["muni_2002"] // 100).astype(int), strict=True))
    assert pairs == set(d.DEPT_CODES.items())


def test_load_inputs_refuses_a_row_keyed_to_two_municipalities(files: dict[str, Path]) -> None:
    """Catches one census row counted in two municipalities because the key file lists it twice."""
    files["keys"].write_text(KEYS + "A1,Santa Rosa,1,Guazacapan,612,\n", encoding="utf-8")
    with pytest.raises(ValueError, match="many-to-one"):
        d.load_inputs(files["long"], files["keys"])


def test_build_sorts_by_municipality() -> None:
    """Catches an output left in the target's order."""
    target = pd.DataFrame({"muni_2002": [610, 601], "departamento": [6, 6]})
    rate = pd.DataFrame({"departamento": [6], "emig_previa_1992_2002_pct": [4.79]})
    out = d.build(pd.DataFrame({"muni_2002": [601, 610]}), rate, target)
    assert out["muni_2002"].tolist() == [601, 610]


def test_build_refuses_a_municipality_without_a_2002_row() -> None:
    """Catches a municipality joined to no 2002 row, whose inputs would all be blank; one blank cell is allowed."""
    target = pd.DataFrame({"muni_2002": [601, 610], "departamento": [6, 6]})
    rate = pd.DataFrame({"departamento": [6], "emig_previa_1992_2002_pct": [4.79]})
    blank = pd.DataFrame({"muni_2002": [601, 610], "a1__poblacion_total": [1000.0, None]})
    assert len(d.build(blank, rate, target)) == 2
    with pytest.raises(ValueError, match=r"no 2002 row for municipality: \[610\]"):
        d.build(blank.iloc[:1], rate, target)


def test_build_refuses_a_department_without_an_earlier_rate() -> None:
    """Catches a department missing from the 1992-2002 table, whose earlier rate would be blank."""
    target = pd.DataFrame({"muni_2002": [601, 1218], "departamento": [6, 12]})
    rate = pd.DataFrame({"departamento": [6], "emig_previa_1992_2002_pct": [4.79]})
    with pytest.raises(ValueError, match=r"no earlier rate for department: \[12\]"):
        d.build(pd.DataFrame({"muni_2002": [601, 1218]}), rate, target)
