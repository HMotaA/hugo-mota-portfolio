"""Tests for src/eval_svm_baseline.py (judge-written): the POC's SVM reader, fitted and read on synthetic crops."""

import hashlib
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFont

from src import eval_svm_baseline as sb
from src import reader_data as rd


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


def _project(root: Path) -> tuple[dict[str, int], list[str]]:
    """Draw a small project: 120 training cells and 20 test cells; return the values and the cells to read."""
    values = [int(v) for v in np.random.default_rng(4).integers(0, 1000, 143)]
    index, truth = [], {}
    for i, value in enumerate(values):
        page = 1 if i < 120 else 2 if i < 140 else 3  # train, test, validation
        cell = f"A1|X|{i}|v"
        name = hashlib.sha256(cell.encode()).hexdigest()[:20]
        path = root / f"data/cells/crops/s44/p{page:03d}/{name}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        _crop(value, path)
        status = "dudoso" if i == 139 else "verificado: suma"  # one test cell is not verified, so nobody reads it
        index.append({"cell_id": cell, "page": page, "box": [0, 0, 1, 1], "value": value, "estado": status})
        truth[cell] = value
    (root / "data/eval").mkdir()
    for file in rd.SET_FILES:
        (root / f"data/eval/{file}.jsonl").write_text("", encoding="utf-8")
    listed = root / "data/cells/crops/p89/listed.png"  # a crop named by the read list, of a cell no index page has
    listed.parent.mkdir()
    _crop(507, listed)
    truth["A3|Y|1|v"] = 507
    row = {"cell_id": "A3|Y|1|v", "crop": "p89/listed.png"}
    (root / "data/eval/read_list.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    pages = {"pages": {"1": "train", "2": "test", "3": "validation"}}
    (root / "data/eval/page_split.json").write_text(json.dumps(pages), encoding="utf-8")
    lines = "".join(json.dumps(r) + "\n" for r in index)
    (root / "data/cells/index.jsonl").write_text(lines, encoding="utf-8")
    (root / "scripts").mkdir()
    shutil.copy(sb.ROOT / "scripts/m2_predict.py", root / "scripts")
    return truth, sorted(["A3|Y|1|v", *(r["cell_id"] for r in index[120:139])])


def test_main_trains_on_train_pages_and_reads_the_scored_cells(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The whole command on drawn crops: it had only ever run by hand, on crops that are not in the repository."""
    pytest.importorskip("torch", reason="scripts/m2_predict.py imports torch, installed on the Mac only")
    truth, to_read = _project(tmp_path)
    monkeypatch.setattr(sys, "path", list(sys.path))  # m2_predict.py adds its own folder
    monkeypatch.setattr(sb, "ROOT", tmp_path)
    assert sb.main([str(tmp_path / "out")]) == 0
    rows = [json.loads(x) for x in (tmp_path / "out/preds.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["cell_id"] for r in rows] == to_read
    assert sum(r["value"] == truth[r["cell_id"]] for r in rows) >= 17
    card = json.loads((tmp_path / "out/card.json").read_text(encoding="utf-8"))
    assert (card["train_cells"], card["read_cells"]) == (120, 20)
    assert sb.main([]) == 0
    default = tmp_path / "models/reader/svm/preds.jsonl"
    assert default.read_bytes() == (tmp_path / "out/preds.jsonl").read_bytes()
