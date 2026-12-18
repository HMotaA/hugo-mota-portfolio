"""Tests for src/eval_svm_baseline.py (judge-written): the POC's SVM reader, fitted and read on synthetic crops."""

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from src import eval_svm_baseline as sb


def _crop(value: int, path) -> None:
    img = Image.new("L", (90, 33), 255)
    ImageDraw.Draw(img).text((6, 6), f"{value:,}", fill=0, font=ImageFont.load_default(size=18))
    img.save(path)


def test_load_reader_is_the_poc_reader():
    reader = sb.load_reader()
    assert reader.FEATURE_SIZE == (12, 16)
    assert callable(reader.read_cell)


def test_fit_and_read(tmp_path):
    values = [int(v) for v in np.random.default_rng(4).integers(0, 1000, 120)]
    cells = []
    for i, v in enumerate(values):
        _crop(v, tmp_path / f"c{i}.png")
        cells.append({"cell_id": f"id{i}", "crop": f"c{i}.png", "text": f"{v:,}"})
    reader = sb.load_reader()
    model, record = sb.fit(reader, cells, tmp_path)
    assert record["train_cells"] == 120
    assert record["digit_samples"] >= 100
    assert record["fit_seconds"] >= 0
    rows = sb.read(reader, model, [{"cell_id": c["cell_id"], "crop": c["crop"]} for c in cells], tmp_path)
    assert [r["cell_id"] for r in rows] == [c["cell_id"] for c in cells]
    right = sum(r["value"] == v for r, v in zip(rows, values, strict=True))
    assert right >= 100
    for r in rows:
        assert r["text"] == (f"{r['value']:,}" if r["value"] is not None else "")


def test_read_gives_none_on_a_blank_crop(tmp_path):
    Image.new("L", (90, 33), 255).save(tmp_path / "blank.png")
    _crop(78, tmp_path / "c.png")
    reader = sb.load_reader()
    model, _ = sb.fit(reader, [{"crop": "c.png", "text": "78"}], tmp_path)
    assert sb.read(reader, model, [{"cell_id": "b", "crop": "blank.png"}], tmp_path) == [
        {"cell_id": "b", "text": "", "value": None}
    ]
