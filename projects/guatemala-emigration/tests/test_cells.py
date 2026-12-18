"""Acceptance tests for src/cells.py (M1 T-103, brief B-056). Synthetic rows shaped like the published long CSV."""

import csv
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from src import cells

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ["cuadro", "departamento", "municipio_ocr", "fila", "variable", "valor", "pagina_pdf", "estado", "lectores"]
PUB = [
    ["A1", "Sololá", "Nahualá", "3", "hombres", "26518", "70", "verificado: suma de municipios = departamento", ""],
    ["A1", "Sololá", "Nahualá", "3", "edad_promedio", "21.4", "70", "promedio (no se verifica)", ""],
    ["A3", "Jalapa", "Jalapa", "0", "alfabeta", "", "89", "dudoso: sin valor aceptado", "V:12 Q:13"],
    [
        "A3",
        "Jalapa",
        "Jalapa",
        "1",
        "alfabeta",
        "7051",
        "89",
        "verificado A1: dos lectores + suma (página 89, captura)",
        "V+Q",
    ],
    [
        "B3",
        "El Progreso",
        "Guastatoya",
        "0",
        "hogares",
        "4210",
        "180",
        "verificado: suma de municipios = departamento",
        "",
    ],
    [
        "D1",
        "Quiché",
        "San Andrés Sajcabajá",
        "11",
        "poblacion_colectivos",
        "0",
        "216",
        "verificado A4: identidad de fila + suma de columna",
        "V:8 Q:8",
    ],
]
BOXES = [
    {
        "cuadro": "A1",
        "departamento": "Sololá",
        "fila": 3,
        "variable": "hombres",
        "image": "page",
        "page": 71,
        "box": [0.40, 0.50, 0.45, 0.51],
        "source": "rebuilt v3 (row fit)",
    },
    {
        "cuadro": "A3",
        "departamento": "Jalapa",
        "fila": 0,
        "variable": "alfabeta",
        "image": "page89_screenshot",
        "box": [0.1, 0.2, 0.3, 0.4],
        "source": "tilt/boxes_p89.json",
    },
    {
        "cuadro": "A3",
        "departamento": "Jalapa",
        "fila": 1,
        "variable": "alfabeta",
        "image": None,
        "box": None,
        "source": "none",
    },
    {
        "cuadro": "D1",
        "departamento": "Quiché",
        "fila": 11,
        "variable": "poblacion_colectivos",
        "image": "page",
        "page": 216,
        "box": [0.8, 0.3, 0.85, 0.31],
        "source": "tilt/boxes_v2.json",
    },
]
TILT = {
    "B1|Huehuetenango|0|5": [167, 0.84, 0.55, 0.86, 0.56, "row fit"],
    "D1|Quiché|11|12": [216, 0.8, 0.3, 0.85, 0.31, "row fit"],
}


@pytest.fixture
def files(tmp_path):
    long_csv = tmp_path / "long.csv"
    with long_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        w.writerows(PUB)
    boxes = tmp_path / "boxes.jsonl"
    boxes.write_text("".join(json.dumps(b, ensure_ascii=False) + "\n" for b in BOXES), encoding="utf-8")
    tilt = tmp_path / "boxes_v2.json"
    tilt.write_text(json.dumps(TILT), encoding="utf-8")
    return long_csv, boxes, tilt, tmp_path / "out" / "index.jsonl"


def test_load_published_drops_averages_and_keeps_order(files):
    rows = cells.load_published(files[0])
    assert [(r["cuadro"], r["fila"], r["variable"]) for r in rows] == [
        ("A1", "3", "hombres"),
        ("A3", "0", "alfabeta"),
        ("A3", "1", "alfabeta"),
        ("B3", "0", "hogares"),
        ("D1", "11", "poblacion_colectivos"),
    ]
    assert rows[0]["departamento"] == "Sololá"
    assert rows[1]["valor"] == ""


def test_load_boxes_keys_by_table_department_row_variable(files):
    boxes = cells.load_boxes(files[1])
    assert set(boxes) == {
        ("A1", "Sololá", 3, "hombres"),
        ("A3", "Jalapa", 0, "alfabeta"),
        ("A3", "Jalapa", 1, "alfabeta"),
        ("D1", "Quiché", 11, "poblacion_colectivos"),
    }
    assert boxes[("A1", "Sololá", 3, "hombres")]["page"] == 71


def test_tilted_pages_are_the_first_items(files):
    assert cells.tilted_pages(files[2]) == {167, 216}


def test_cell_row_with_a_page_box_takes_the_box_page():
    row = cells.cell_row(dict(zip(FIELDS, PUB[0], strict=True)), BOXES[0], {216})
    assert row == {
        "schema_version": "1.0",
        "cell_id": "A1|Sololá|3|hombres",
        "cuadro": "A1",
        "departamento": "Sololá",
        "municipio_ocr": "Nahualá",
        "fila": 3,
        "variable": "hombres",
        "page": 71,
        "box": [0.40, 0.50, 0.45, 0.51],
        "box_missing_reason": None,
        "value": 26518,
        "estado": "verificado: suma de municipios = departamento",
        "lectores": "",
        "tilted_page": False,
        "split": "none",
    }


def test_tilted_page_uses_the_box_page():
    pub = dict(zip(FIELDS, PUB[0], strict=True))
    assert cells.cell_row(pub, BOXES[0], {71})["tilted_page"] is True
    assert cells.cell_row(pub, BOXES[0], {70})["tilted_page"] is False


def test_cell_row_reasons_for_each_missing_box():
    screenshot = cells.cell_row(dict(zip(FIELDS, PUB[2], strict=True)), BOXES[1], set())
    assert screenshot["box"] is None
    assert screenshot["box_missing_reason"] == "page 89: box is on a screenshot, not the rendered page"
    assert screenshot["page"] == 89
    assert screenshot["value"] is None
    assert screenshot["lectores"] == "V:12 Q:13"
    unparsed = cells.cell_row(dict(zip(FIELDS, PUB[3], strict=True)), BOXES[2], set())
    assert unparsed["box"] is None
    assert unparsed["box_missing_reason"] == "block not parsed by the T-102 rebuild"
    assert unparsed["value"] == 7051
    no_record = cells.cell_row(dict(zip(FIELDS, PUB[4], strict=True)), None, set())
    assert no_record["box"] is None
    assert no_record["box_missing_reason"] == "no box record"
    assert no_record["page"] == 180


def test_cell_row_zero_value_and_tilted_page():
    row = cells.cell_row(dict(zip(FIELDS, PUB[5], strict=True)), BOXES[3], {216})
    assert row["value"] == 0
    assert row["tilted_page"] is True
    assert row["box"] == [0.8, 0.3, 0.85, 0.31]
    assert row["cell_id"] == "D1|Quiché|11|poblacion_colectivos"


def test_main_writes_schema_valid_unique_rows(files, capsys):
    assert cells.main([str(p) for p in files]) == 0
    lines = files[3].read_text(encoding="utf-8").splitlines()
    rows = [json.loads(x) for x in lines]
    assert [r["cell_id"] for r in rows] == [
        "A1|Sololá|3|hombres",
        "A3|Jalapa|0|alfabeta",
        "A3|Jalapa|1|alfabeta",
        "B3|El Progreso|0|hogares",
        "D1|Quiché|11|poblacion_colectivos",
    ]
    assert "Sololá" in lines[0]  # UTF-8, not \u escapes
    schema = json.loads((ROOT / "contracts" / "cell.schema.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    assert [list(validator.iter_errors(r)) for r in rows] == [[]] * 5
    assert json.loads(capsys.readouterr().out.strip()) == {"cells": 5, "with_box": 2}


def test_main_default_paths():
    assert cells.DEFAULT_ARGS == [
        "data/ine2002/censo2002_municipios_formato_largo.csv",
        "data/work/boxes.jsonl",
        "extraction/records/tilt/boxes_v2.json",
        "data/cells/index.jsonl",
    ]
