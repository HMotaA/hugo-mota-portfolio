"""Tests for src/blind_sheets.py (T-110): sheet plans, decoy spread, keys outside the sheets folder. Synthetic."""

import json

import numpy as np
import pytest
from PIL import Image

from src import blind_sheets as bs


def test_plan_sheets_spreads_decoys_and_keeps_every_cell():
    cells = [f"c{i:03d}" for i in range(209)]
    decoys = [f"d{i:02d}" for i in range(21)]
    sheets = bs.plan_sheets(cells, decoys, np.random.default_rng(0))
    assert len(sheets) == 10
    assert [len(s) for s in sheets] == [24] * 9 + [14]
    per = [sum(x.startswith("d") for x in s) for s in sheets]
    assert per == [3] + [2] * 9
    assert sorted(x for s in sheets for x in s) == sorted(cells + decoys)


def test_plan_sheets_is_seeded_and_shuffled():
    cells = [f"c{i:02d}" for i in range(46)]
    a = bs.plan_sheets(cells, ["d1", "d2"], np.random.default_rng(5))
    b = bs.plan_sheets(cells, ["d1", "d2"], np.random.default_rng(5))
    assert a == b
    assert a[0] != ["d1", *cells[:23]]  # the unshuffled fill order
    assert sorted(a[0]) == sorted(["d1", *cells[:23]])
    assert bs.plan_sheets([], [], np.random.default_rng(0)) == []


def test_plan_sheets_small_batch():
    sheets = bs.plan_sheets(["a", "b", "c"], ["x"], np.random.default_rng(1), batch=2)
    assert sorted(len(s) for s in sheets) == [2, 2]
    assert sum("x" in s for s in sheets) == 1


def _write(path, rows):
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


@pytest.fixture
def evaldir(tmp_path):
    e, crops = tmp_path / "eval", tmp_path / "crops"
    e.mkdir()
    (crops / "s44").mkdir(parents=True)
    ids = [f"A1|D|{i}|v" for i in range(40)]
    for i in range(len(ids)):
        Image.fromarray(np.full((30 + i % 3, 80), 255, np.uint8)).save(crops / "s44" / f"{i}.png")
    _write(
        e / "read_list.jsonl", [{"cell_id": c, "crop": f"s44/{i}.png", "crop_sha256": "x"} for i, c in enumerate(ids)]
    )
    _write(e / "hard_set.jsonl", [{"cell_id": c} for c in ids[:5]])
    _write(e / "representative.jsonl", [{"cell_id": c} for c in ids[5:25]])
    _write(e / "columns_test.jsonl", [{"cell_ids": ids[20:30]}])
    _write(e / "columns_validation.jsonl", [{"cell_ids": ids[30:36]}])
    _write(
        e / "decoys.jsonl",
        [
            {"set": "hard", "cell_id": ids[36]},
            {"set": "representative", "cell_id": ids[37]},
            {"set": "representative", "cell_id": ids[38]},
            {"set": "columns_test", "cell_id": ids[39]},
        ],
    )
    return e, crops, ids


def test_set_members_reads_column_cells_once(evaldir):
    e, _, ids = evaldir
    m = bs.set_members(e)
    assert m["hard"] == (sorted(ids[:5]), [ids[36]])
    assert m["representative"] == (sorted(ids[5:25]), sorted(ids[37:39]))
    assert m["columns_test"] == (sorted(ids[25:30]), [ids[39]])
    assert m["columns_validation"] == (sorted(ids[30:36]), [])


def test_make_writes_sheets_and_keys_apart(evaldir, tmp_path):
    e, crops, _ = evaldir
    sheets, keys = tmp_path / "sheets", tmp_path / "keys"
    manifest = bs.make(e, crops, sheets, keys)
    assert [m["sheet"] for m in manifest] == [
        "hard-001",
        "representative-001",
        "columns_test-001",
        "columns_validation-001",
    ]
    assert [(m["n"], m["decoys"]) for m in manifest] == [(6, 1), (22, 2), (6, 1), (6, 0)]
    assert not list(sheets.glob("*.json"))
    key = json.loads((keys / "representative-001.key.json").read_text(encoding="utf-8"))
    assert sorted(key, key=int) == [str(i) for i in range(1, 23)]
    assert sum(v["decoy"] for v in key.values()) == 2
    im = Image.open(sheets / "hard-001.png")
    assert im.size == (bs.GRID_COLS * (bs.TILE_W + bs.GAP) + bs.GAP, bs.GRID_ROWS * (bs.TILE_H + bs.GAP) + bs.GAP)


def test_main_needs_make():
    with pytest.raises(SystemExit, match="usage"):
        bs.main([])
