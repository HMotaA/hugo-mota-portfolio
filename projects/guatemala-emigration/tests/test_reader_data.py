"""Acceptance tests for src/reader_data.py (M2 T-202, brief B-059). Synthetic index rows and crops only."""

import hashlib
import json

import numpy as np
import pytest
import yaml
from PIL import Image

from src import reader_data as rd

PAGES = {"10": "train", "11": "train", "12": "validation", "13": "test"}


def _row(cell_id, page, value=5, estado="verificado: suma de municipios = departamento", box=(0.1, 0.1, 0.2, 0.12)):
    return {"cell_id": cell_id, "page": page, "box": list(box) if box else None, "value": value, "estado": estado}


def _index():
    return [
        _row("B|x|1|v", 10, 1234567),
        _row("A|x|0|v", 10, 0),
        _row("A|x|1|v", 11, 42, estado="verificado A1: dos lectores + suma (fila)"),
        _row("A|x|2|v", 11, 7, estado="dudoso: no cuadra"),
        _row("A|x|3|v", 11, 8, box=None),
        _row("A|x|4|v", 11, None),
        _row("A|x|5|v", 12, 999),
        _row("A|x|6|v", 13, 1000),
        _row("A|x|7|v", 12, 31, estado="verificado A4: identidad de fila + suma de columna"),
    ]


def _sets(**extra):
    base = {"representative": {"A|x|6|v"}, "hard_set": set(), "columns_test": set(), "columns_validation": set()}
    base.update(extra)
    return base


def test_constants_match_the_config():
    with open("config/reader.yaml", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    assert rd.ALPHABET == cfg["alphabet"] == "0123456789,"
    assert (rd.HEIGHT, rd.WIDTH) == (cfg["input"]["height"], cfg["input"]["width"]) == (32, 160)
    assert cfg["train"]["weights"] == rd.WEIGHTS
    assert rd.IMAGE_NDIM == 2
    assert rd.SET_FILES == ("representative", "hard_set", "columns_test", "columns_validation")


@pytest.mark.parametrize(
    ("value", "text"),
    [(0, "0"), (7, "7"), (999, "999"), (1000, "1,000"), (942348, "942,348"), (1234567, "1,234,567")],
)
def test_label_text(value, text):
    assert rd.label_text(value) == text


@pytest.mark.parametrize("bad", [-1, 3.0, "12", None, True])
def test_label_text_rejects(bad):
    with pytest.raises(ValueError, match="non-negative int"):
        rd.label_text(bad)


def test_encode():
    assert rd.encode("9,0") == [10, 11, 1]
    assert rd.encode("0123456789,") == list(range(1, 12))
    assert rd.encode("") == []
    with pytest.raises(ValueError, match="not in the alphabet"):
        rd.encode("1.5")
    with pytest.raises(ValueError, match="not in the alphabet"):
        rd.encode("-")


def test_prepare_resizes_right_aligns_and_scales():
    rng = np.random.default_rng(3)
    crop = rng.integers(0, 256, (33, 69), dtype=np.uint8)
    out = rd.prepare(crop)
    assert out.shape == (32, 160)
    assert out.dtype == np.float32
    new_w = round(69 * 32 / 33)
    assert new_w == 67
    expected = np.asarray(Image.fromarray(crop, mode="L").resize((67, 32), Image.Resampling.BILINEAR)) / 255.0
    np.testing.assert_array_equal(out[:, :93], 1.0)
    np.testing.assert_allclose(out[:, 93:], expected, rtol=0, atol=1e-7)
    assert out.min() >= 0.0
    assert out.max() <= 1.0


def test_prepare_caps_width_and_handles_tiny_crops():
    wide = np.zeros((33, 400), dtype=np.uint8)
    out = rd.prepare(wide)
    assert out.shape == (32, 160)
    np.testing.assert_array_equal(out, 0.0)
    tall = np.zeros((64, 1), dtype=np.uint8)
    out2 = rd.prepare(tall)
    np.testing.assert_array_equal(out2[:, :159], 1.0)
    np.testing.assert_array_equal(out2[:, 159], 0.0)


@pytest.mark.parametrize("shape", [(0, 5), (5, 0), (4, 4, 3)])
def test_prepare_rejects_bad_shapes(shape):
    with pytest.raises(ValueError, match="non-empty 2-D"):
        rd.prepare(np.zeros(shape, dtype=np.uint8))


def test_load_cells_train():
    cells = rd.load_cells(_index(), PAGES, _sets(), "train")
    assert [c["cell_id"] for c in cells] == ["A|x|0|v", "A|x|1|v", "B|x|1|v"]
    first = cells[0]
    name = hashlib.sha256(b"A|x|0|v").hexdigest()[:20]
    assert first == {"cell_id": "A|x|0|v", "page": 10, "crop": f"s44/p010/{name}.png", "text": "0", "weight": 1.0}
    assert cells[2]["text"] == "1,234,567"
    assert cells[1]["text"] == "42"


def test_load_cells_validation_and_a1_drop():
    val = rd.load_cells(_index(), PAGES, _sets(), "validation")
    assert [c["cell_id"] for c in val] == ["A|x|5|v", "A|x|7|v"]
    assert val[0]["crop"].startswith("s44/p012/")
    no_a1 = rd.load_cells(_index(), PAGES, _sets(), "train", drop_a1=True)
    assert [c["cell_id"] for c in no_a1] == ["A|x|0|v", "B|x|1|v"]


def test_load_cells_weights_follow_estado():
    weights = dict(rd.WEIGHTS)
    try:
        rd.WEIGHTS["verificado A1"] = 0.5
        cells = rd.load_cells(_index(), PAGES, _sets(), "train")
        assert {c["cell_id"]: c["weight"] for c in cells} == {"A|x|0|v": 1.0, "A|x|1|v": 0.5, "B|x|1|v": 1.0}
    finally:
        rd.WEIGHTS.clear()
        rd.WEIGHTS.update(weights)


@pytest.mark.parametrize("split", ["test", "none", "Train", ""])
def test_load_cells_refuses_other_splits(split):
    with pytest.raises(ValueError, match="'train' or 'validation'"):
        rd.load_cells(_index(), PAGES, _sets(), split)


@pytest.mark.parametrize("name", ["representative", "hard_set", "columns_test", "columns_validation"])
def test_guard_no_evaluation_cell_on_a_train_page(name):
    sets = _sets(**{name: {"A|x|3|v"}})
    with pytest.raises(ValueError, match=f"page 11 holds {name} cell A\\|x\\|3\\|v and is a train page"):
        rd.load_cells(_index(), PAGES, sets, "train")


@pytest.mark.parametrize("name", ["representative", "hard_set", "columns_test"])
def test_guard_no_test_set_cell_on_a_validation_page(name):
    with pytest.raises(ValueError, match="is a validation page"):
        rd.load_cells(_index(), PAGES, _sets(**{name: {"A|x|5|v"}}), "validation")


def test_validation_column_set_may_sit_on_validation_pages():
    cells = rd.load_cells(_index(), PAGES, _sets(columns_validation={"A|x|5|v"}), "validation")
    assert len(cells) == 2


def test_guard_ignores_set_cells_missing_from_the_index():
    assert len(rd.load_cells(_index(), PAGES, _sets(hard_set={"Z|gone|0|v"}), "train")) == 3


def test_unknown_verified_estado_fails_loudly():
    index = [*_index(), _row("C|x|0|v", 10, 3, estado="verificado A9: nuevo")]
    with pytest.raises(ValueError, match="unknown estado"):
        rd.load_cells(index, PAGES, _sets(), "train")


def test_main_prints_counts_and_hashes(tmp_path, capsys):
    (tmp_path / "index.jsonl").write_text("\n".join(json.dumps(r) for r in _index()) + "\n", encoding="utf-8")
    (tmp_path / "split.json").write_text(json.dumps({"pages": PAGES}), encoding="utf-8")
    ev = tmp_path / "eval"
    ev.mkdir()
    (ev / "representative.jsonl").write_text(json.dumps({"cell_id": "A|x|6|v", "stratum": "s"}) + "\n")
    (ev / "hard_set.jsonl").write_text(json.dumps({"cell_id": "A|x|6|v", "truth": 1000}) + "\n")
    (ev / "columns_test.jsonl").write_text(json.dumps({"cell_ids": ["A|x|6|v"], "printed_check": 1}) + "\n")
    (ev / "columns_validation.jsonl").write_text(json.dumps({"cell_ids": ["A|x|5|v"], "printed_check": 1}) + "\n")
    assert rd.main([str(tmp_path / "index.jsonl"), str(tmp_path / "split.json"), str(ev)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["train"] == 3
    assert out["validation"] == 2
    assert out["train_sha256"] == hashlib.sha256(b"A|x|0|v\nA|x|1|v\nB|x|1|v").hexdigest()
    assert out["validation_sha256"] == hashlib.sha256(b"A|x|5|v\nA|x|7|v").hexdigest()
    (ev / "columns_validation.jsonl").write_text(json.dumps({"cell_ids": ["A|x|0|v"], "printed_check": 1}) + "\n")
    with pytest.raises(ValueError, match="page 10 holds columns_validation"):
        rd.main([str(tmp_path / "index.jsonl"), str(tmp_path / "split.json"), str(ev)])


@pytest.mark.parametrize("estado", ["inconcluso: revisar", "promedio", "corregido por Hugo", "Verificado: mayúscula"])
def test_only_verified_estados_are_loaded(estado):
    index = [*_index(), _row("C|x|0|v", 10, 3, estado=estado)]
    assert "C|x|0|v" not in {c["cell_id"] for c in rd.load_cells(index, PAGES, _sets(), "train")}
