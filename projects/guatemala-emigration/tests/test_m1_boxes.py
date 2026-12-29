"""Tests for the M1 T-102 box scripts (synthetic inputs; no page images needed)."""

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


boxes = _load("m1_boxes")
box_test = _load("m1_box_test")

CELL = {
    "cuadro": "A1",
    "departamento": "Sololá",
    "fila": "3",
    "municipio_ocr": "Nahualá",
    "variable": "hombres",
    "pagina_pdf": "70",
    "estado": "verificado: suma de municipios = departamento",
}
ROW = {"page": 70, "yc": 0.5, "slope": 0.0, "cols": [0.30, 0.40, 0.50]}


def test_recorded_box_wins_over_rebuilt():
    special = {
        "A1|Sololá|3|1": {"image": "page", "page": 71, "box": [0.1, 0.2, 0.3, 0.4], "source": "tilt/boxes_v2.json"}
    }
    rec = boxes.cell_record(CELL, 1, {"page": 70, "box": [0, 0, 1, 1], "source": "rebuilt"}, (special, {}), False)
    assert rec["source"] == "tilt/boxes_v2.json"
    assert rec["page"] == 71
    assert rec["box"] == [0.1, 0.2, 0.3, 0.4]
    assert rec["cell"] == "A1|Sololá|3|1"


def test_recovered_row_takes_its_lost_row_box():
    lost = {"A1|Sololá|Nahualá": [[0.0, 0.1, 0.2, 0.3], [0.5, 0.6, 0.7, 0.8]]}
    rec = boxes.cell_record(CELL, 1, None, ({}, lost), True)
    assert rec["source"] == "lost_rows_boxes.json"
    assert rec["box"] == [0.5, 0.6, 0.7, 0.8]
    assert rec["page"] == 70


def test_rebuilt_box_falls_back_to_the_export_box():
    rec = boxes.cell_record(CELL, 1, boxes.rebuilt_box(None, ("A1", "Sololá", 3, 1), ROW), ({}, {}), False)
    assert rec["source"] == "rebuilt export box"
    assert rec["page"] == 70
    left, top, right, bottom = rec["box"]
    assert abs(left - 0.35) < 1e-9  # cols[1] - 0.05, wider than cols[0] + 0.004
    assert abs(right - 0.404) < 1e-9
    assert abs(top - (0.5 - 0.0092)) < 1e-9
    assert abs(bottom - (0.5 + 0.0092)) < 1e-9


def test_rebuilt_box_prefers_the_method_row_fit():
    def boxer(code, dept, i, j):
        assert (code, dept, i, j) == ("A1", "Sololá", 3, 1)
        return [72, 0.31, 0.49, 0.36, 0.5, "row fit"]

    got = boxes.rebuilt_box(boxer, ("A1", "Sololá", 3, 1), ROW)
    assert got == {"page": 72, "box": [0.31, 0.49, 0.36, 0.5], "source": "rebuilt v3 (row fit)"}


def test_no_row_label_falls_back_to_the_export_box():
    got = boxes.rebuilt_box(lambda *k: None, ("A1", "Sololá", 3, 1), ROW)
    assert got["source"] == "rebuilt export box"


def test_no_geometry_gives_no_box():
    rec = boxes.cell_record(CELL, 1, None, ({}, {}), False)
    assert rec["source"] == "none"
    assert rec["box"] is None


def _word(x, r, yc, t):
    return {"x": x, "r": r, "yc": yc, "t": t}


def test_numbers_in_reads_only_numbers_centred_in_the_box():
    words = [
        _word(0.36, 0.40, 0.50, "12,345"),  # inside
        _word(0.36, 0.40, 0.53, "999"),  # below the box
        _word(0.20, 0.25, 0.50, "777"),  # left of the box
        _word(0.36, 0.40, 0.495, "Total"),  # not a number
    ]
    assert box_test.numbers_in(words, [0.35, 0.49, 0.41, 0.51]) == [12345]


def test_classify_each_verdict():
    assert box_test.classify([], 5, [4, 6]) == "no number"
    assert box_test.classify([5], 5, [4, 6]) == "right"
    assert box_test.classify([6], 5, [4, 6]) == "one row off"
    assert box_test.classify([7], 5, [4, 6]) == "wrong"
    assert box_test.classify([5, 6], 5, [4, 6]) == "wrong"
