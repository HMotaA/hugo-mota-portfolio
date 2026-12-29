"""Tests for the M1 read scripts: the page-89 row mapping and the Vision OCR value rule."""

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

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


def test_qwen_body_equals_vision_reader_ask(monkeypatch):
    mod = _load("m1_read_qwen")
    sent = {}

    class Reply:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return b'{"choices": [{"message": {"content": "12"}}]}'

    def fake_open(req, timeout):
        sent["body"] = json.loads(req.data)
        return Reply()

    monkeypatch.setattr(mod.vr.urllib.request, "urlopen", fake_open)
    assert mod.vr.ask(b"png-bytes") == "12"
    assert mod.body(b"png-bytes") == sent["body"]


def test_qwen_check_server(monkeypatch):
    mod = _load("m1_read_qwen")
    monkeypatch.setattr(mod, "loaded_models", lambda: [{"identifier": "reelsaver-judge"}, {"identifier": mod.MODEL}])
    with pytest.raises(SystemExit) as e:
        mod.check_server()
    assert e.value.code == 4
    monkeypatch.setattr(mod, "loaded_models", lambda: [{"identifier": "other"}])
    with pytest.raises(SystemExit) as e:
        mod.check_server()
    assert e.value.code == 3
    monkeypatch.setattr(mod, "loaded_models", lambda: [{"identifier": "x", "modelKey": mod.MODEL, "path": "p"}])
    assert mod.check_server()["path"] == "p"


def test_qwen_crop_hash_checked(tmp_path, monkeypatch):

    mod = _load("m1_read_qwen")
    monkeypatch.setattr(mod, "CROPS", tmp_path)
    Image.fromarray(np.full((10, 20), 255, np.uint8)).save(tmp_path / "a.png")
    digest = hashlib.sha256((tmp_path / "a.png").read_bytes()).hexdigest()
    assert mod.gray({"crop": "a.png", "crop_sha256": digest}).shape == (10, 20)
    with pytest.raises(ValueError, match="differs"):
        mod.gray({"crop": "a.png", "crop_sha256": "0" * 64})
