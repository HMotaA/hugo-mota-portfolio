"""Acceptance tests for src/crops.py (M1 T-104, brief B-057). Synthetic pages; the method's crop is the reference."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from src import crops

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "extraction" / "method"))
from export_cells import crop as method_crop  # noqa: E402


def _page(width: int, height: int, seed: int) -> Image.Image:
    rng = np.random.default_rng(seed)
    return Image.fromarray(rng.integers(0, 256, (height, width), dtype=np.uint8), mode="L")


def test_crop_box_widens_right_and_clamps():
    assert crops.crop_box([0.1, 0.2, 0.3, 0.4]) == pytest.approx((0.1, 0.2, 0.304, 0.4))
    assert crops.crop_box([0.9, 0.2, 0.998, 0.4])[2] == 1.0
    assert crops.RIGHT_MARGIN == 0.004


@pytest.mark.parametrize(
    "box",
    [
        (0.40, 0.50, 0.45, 0.51),  # a typical cell, fits the canvas
        (0.10, 0.10, 0.30, 0.20),  # wider than 150 px and taller than 64 px: cut, right part kept
        (0.95, 0.98, 1.00, 1.00),  # at the page corner
        (0.33, 0.25, 0.3301, 0.2501),  # under one pixel
    ],
)
def test_crop_22_equals_the_method_crop(box):
    im = _page(1347, 1742, 1)
    got = crops.crop_22(im, box)
    assert got.dtype == np.uint8
    assert got.shape == (64, 150)
    assert np.array_equal(got, method_crop(im, box))


def test_crop_22_is_right_aligned_and_centred():
    im = Image.new("L", (1000, 1000), 255)
    im.putpixel((449, 505), 0)  # the box's last column, its middle row
    got = crops.crop_22(im, (0.40, 0.50, 0.45, 0.51))
    assert np.argwhere(got == 0).tolist() == [[(64 - 10) // 2 + 5, 149]]
    assert (got[:, :100] == 255).all()


def test_crop_44_is_the_plain_slice():
    im = _page(2694, 3484, 2)
    b = (0.40, 0.50, 0.45, 0.51)
    got = crops.crop_44(im, b)
    expected = np.asarray(im)[int(0.50 * 3484) : int(0.51 * 3484), int(0.40 * 2694) : int(0.45 * 2694)]
    assert got.dtype == np.uint8
    assert np.array_equal(got, expected)


def test_crop_name_is_a_hash_of_the_utf8_id():
    assert crops.crop_name("A1|Sololá|3|hombres") == "b2a9265a1cbf17c03576"
    assert crops.crop_name("A1|Solola|3|hombres") != crops.crop_name("A1|Sololá|3|hombres")


@pytest.fixture
def project(tmp_path):
    for sub, size, seed in (("png22", (1347, 1742), 3), ("png44", (2694, 3484), 4)):
        (tmp_path / sub).mkdir()
        for page in (70, 216):
            _page(*size, seed + page).save(tmp_path / sub / f"p{page:03d}.png")
    rows = [
        {"cell_id": "A1|Sololá|3|hombres", "page": 70, "box": [0.40, 0.50, 0.45, 0.51]},
        {"cell_id": "A3|Jalapa|1|alfabeta", "page": 89, "box": None},
        {"cell_id": "D1|Quiché|11|poblacion_colectivos", "page": 216, "box": [0.80, 0.30, 0.85, 0.31]},
        {"cell_id": "A1|Sololá|4|hombres", "page": 70, "box": [0.40, 0.52, 0.45, 0.53]},
    ]
    index = tmp_path / "index.jsonl"
    index.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return tmp_path, index


def test_main_writes_both_scales_and_sorted_hashes(project, capsys):
    tmp, index = project
    out = tmp / "cells" / "crops"
    assert crops.main([str(index), str(tmp / "png22"), str(tmp / "png44"), str(out)]) == 0
    assert json.loads(capsys.readouterr().out.strip()) == {"cells": 3, "files": 6}
    lines = (tmp / "cells" / "crops.sha256").read_text(encoding="utf-8").splitlines()
    rels = [x.split("  ", 1)[1] for x in lines]
    assert rels == sorted(rels)
    assert len(rels) == 6
    for line in lines:
        digest, rel = line.split("  ", 1)
        assert hashlib.sha256((out / rel).read_bytes()).hexdigest() == digest
    name = crops.crop_name("A1|Sololá|3|hombres")
    s22 = np.asarray(Image.open(out / "s22" / "p070" / f"{name}.png"))
    expected = crops.crop_22(Image.open(tmp / "png22" / "p070.png"), crops.crop_box([0.40, 0.50, 0.45, 0.51]))
    assert np.array_equal(s22, expected)
    s44 = np.asarray(Image.open(out / "s44" / "p070" / f"{name}.png"))
    b = crops.crop_box([0.40, 0.50, 0.45, 0.51])
    assert s44.shape == (int(b[3] * 3484) - int(b[1] * 3484), int(b[2] * 2694) - int(b[0] * 2694))
    assert not any("p089" in r for r in rels)


def test_main_default_paths():
    assert crops.DEFAULT_ARGS == [
        "data/cells/index.jsonl",
        "data/work/mh/png",
        "data/work/mh/png44",
        "data/cells/crops",
    ]
