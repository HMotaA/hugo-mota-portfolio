"""Tests for the M1 read scripts: the page-89 row mapping and the Vision OCR value rule."""

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize(
    ("dept", "fila", "row"),
    [
        ("Izabal", 0, 1),
        ("Izabal", 4, 5),
        ("Zacapa", 0, 7),
        ("Chiquimula", 10, 28),
        ("Jalapa", 0, 30),
        ("Jutiapa", 16, 54),
    ],
)
def test_p89_row(dept, fila, row):
    assert _load("m1_read_list").p89_row(dept, fila) == row


def test_p89_row_refuses_unknown():
    mod = _load("m1_read_list")
    with pytest.raises(ValueError, match="not on page 89"):
        mod.p89_row("Petén", 0)
    with pytest.raises(ValueError, match="outside"):
        mod.p89_row("Izabal", 5)


@pytest.mark.parametrize(
    ("text", "ink", "value"),
    [
        ("8,794", 145, 8794),
        ("8.794", 145, 8794),
        (" 1 203 ", 90, 1203),
        ("942,348|", 300, 942348),
        ("12•", 50, 12),
        ("0", 20, 0),
        ("", 39, 0),
        ("", 40, None),
        ("", 0, 0),
        ("8,7g", 100, None),
        ("1,2345", 100, None),
        ("1,203 4,510", 300, None),
        ("-5", 30, None),
        ("8.79", 100, None),
    ],
)
def test_vision_value_rule(text, ink, value):
    assert _load("m1_read_vision").to_value(text, ink) == value
