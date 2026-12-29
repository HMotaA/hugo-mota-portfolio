"""Acceptance tests for src/budget_draws.py (M4 T-402): the error budget's sampler (docs/prereg-error-budget.md)."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from src import budget_draws as bd
from src.eval_sets import printed_checks

ROOT = Path(__file__).resolve().parents[1]


def test_constants() -> None:
    assert bd.RUN_SEED == 20261219
    assert bd.N_DRAWS == 200
    assert bd.MAX_TRIES == 1000
    assert bd.CAP == 0.5
    assert bd.RATES["V"]["C"] == (42, 309)
    assert bd.RATES["Q"]["A"] == (3, 901)
    assert bd.RATES["E"]["D"] == (1, 564)
    assert bd.RATES["R"]["B"] == (0, 487)


def test_candidates_weights_sum_readers_of_each_value() -> None:
    values, weights = bd.candidates("B3|Zacapa|2|x", 100, [["V", 103], ["Q", 103], ["E", 90], ["V", 100]])
    assert values == [100, 90, 103]
    w90 = 1 / 655
    w103 = 55 / 645 + 2 / 677
    assert weights[1] == pytest.approx(w90)
    assert weights[2] == pytest.approx(w103)
    assert weights[0] == pytest.approx(1 - w90 - w103)


def test_candidates_splits_a_readers_rate_over_its_values() -> None:
    values, weights = bd.candidates("D1|Zacapa|14|x", 50, [["V", 34], ["V", 36], ["V", 93], ["Q", 36]])
    assert values == [50, 34, 36, 93]
    v = 44 / 528 / 3
    assert weights[1:] == pytest.approx([v, v + 3 / 563, v])
    assert sum(weights) == pytest.approx(1.0)


def test_candidates_no_other_value() -> None:
    assert bd.candidates("A1|Zacapa|2|x", 7, [["V", 7], ["Q", 7]]) == ([7], [1.0])


def test_candidates_cap_scales_to_half(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(bd.RATES, "V", {"A": (4, 10), "B": (4, 10), "C": (4, 10), "D": (4, 10)})
    monkeypatch.setitem(bd.RATES, "Q", {"A": (3, 10), "B": (3, 10), "C": (3, 10), "D": (3, 10)})
    values, weights = bd.candidates("C2|Zacapa|0|x", 9, [["V", 1], ["Q", 2]])
    assert values == [9, 1, 2]
    assert weights == pytest.approx([0.5, 0.5 * 4 / 7, 0.5 * 3 / 7])


def _cell(cuadro: str, dept: str, fila: int, var: str, value: int | None) -> dict[str, Any]:
    return {
        "cell_id": f"{cuadro}|{dept}|{fila}|{var}",
        "cuadro": cuadro,
        "departamento": dept,
        "fila": fila,
        "variable": var,
        "value": value,
    }


def test_columns_order_and_rows() -> None:
    index = [
        _cell("A1", "Z", 1, "b", 1),
        _cell("A1", "Z", 0, "a", 2),
        _cell("A1", "Z", 0, "b", 3),
        _cell("A2", "Z", 0, "a", 4),
    ]
    cols = bd.columns(index)
    assert [k for k, _ in cols] == [("A1", "Z", "b"), ("A1", "Z", "a"), ("A2", "Z", "a")]
    assert [c["fila"] for c in cols[0][1]] == [0, 1]


class SpyRng:
    """A generator that fails the test if the sampler draws from it."""

    def choice(self, *a: Any, **k: Any) -> int:
        raise AssertionError("drew for a column with nothing to draw")

    def multinomial(self, *a: Any, **k: Any) -> np.ndarray:
        raise AssertionError("drew for a column with nothing to draw")


def test_draw_column_nothing_to_draw_uses_no_randomness() -> None:
    cells = [_cell("A1", "Z", 0, "a", 5), _cell("A1", "Z", 1, "a", 6)]
    got, kept = bd.draw_column(SpyRng(), cells, {}, 11)  # type: ignore[arg-type]
    assert got == {}
    assert kept is False


def test_draw_column_single_alternative_never_moves() -> None:
    cells = [_cell("A1", "Z", 0, "a", 5), _cell("A1", "Z", 1, "a", 6)]
    cand = {"A1|Z|0|a": bd.candidates("A1|Z|0|a", 5, [["V", 8]])}
    for seed in range(50):
        got, kept = bd.draw_column(np.random.default_rng(seed), cells, cand, 11)
        assert got == {"A1|Z|0|a": 5}
        assert kept is False


def test_draw_column_compensating_pair_moves_and_sums() -> None:
    cells = [_cell("D4", "Z", 0, "a", 5), _cell("D4", "Z", 1, "a", 6), _cell("D4", "Z", 2, "a", 4)]
    cand = {"D4|Z|0|a": ([5, 8], [0.5, 0.5]), "D4|Z|1|a": ([6, 3], [0.5, 0.5])}
    moved = 0
    for seed in range(200):
        got, _ = bd.draw_column(np.random.default_rng(seed), cells, cand, 15)
        assert got["D4|Z|0|a"] + got["D4|Z|1|a"] + 4 == 15
        moved += got["D4|Z|0|a"] == 8
    assert 60 < moved < 140  # both sums are equally likely: 8+3 and 5+6


def test_draw_column_gives_up_after_max_tries() -> None:
    cells = [_cell("A1", "Z", 0, "a", 5), _cell("A1", "Z", 1, "a", 6)]
    cand = {"A1|Z|0|a": ([5, 9], [0.0, 1.0])}  # the only draw breaks the total
    got, kept = bd.draw_column(np.random.default_rng(1), cells, cand, 11)
    assert got == {"A1|Z|0|a": 5}
    assert kept is True


def test_draw_column_empty_cells_take_the_residual() -> None:
    cells = [
        _cell("A3", "Z", 0, "a", 100),
        _cell("A3", "Z", 1, "a", None),
        _cell("A3", "Z", 2, "a", None),
        _cell("A3", "Z", 3, "a", None),
    ]
    got, kept = bd.draw_column(np.random.default_rng(3), cells, {}, 400)
    assert sum(got.values()) == 300
    assert set(got) == {"A3|Z|1|a", "A3|Z|2|a", "A3|Z|3|a"}
    assert kept is False
    one = [_cell("A3", "Z", 0, "a", 100), _cell("A3", "Z", 1, "a", None)]
    assert bd.draw_column(np.random.default_rng(3), one, {}, 400)[0] == {"A3|Z|1|a": 300}


def test_draw_column_empty_residual_is_equal_weight_multinomial() -> None:
    cells = [_cell("A3", "Z", 0, "a", None), _cell("A3", "Z", 1, "a", None)]
    got, _ = bd.draw_column(np.random.default_rng(11), cells, {}, 1000)
    expected = np.random.default_rng(11).multinomial(1000, [0.5, 0.5])
    assert [got["A3|Z|0|a"], got["A3|Z|1|a"]] == expected.tolist()


def test_make_draw_seed_stream_and_changes_only() -> None:
    index = [_cell("A3", "Z", 0, "a", 10), _cell("A3", "Z", 1, "a", None), _cell("A1", "Z", 0, "b", 7)]
    cols = bd.columns(index)
    checks = {("A3", "Z", "a"): 50, ("A1", "Z", "b"): 7}
    d5 = bd.make_draw(5, cols, {}, checks)
    assert d5 == bd.make_draw(5, cols, {}, checks)
    assert d5["changed"] == {"A3|Z|1|a": 40}
    assert d5["columns_kept_published"] == 0
    assert d5["draw"] == 5


def test_make_draw_uses_stream_d() -> None:
    index = [_cell("A3", "Z", 0, "a", None), _cell("A3", "Z", 1, "a", None)]
    cols = bd.columns(index)
    got = bd.make_draw(7, cols, {}, {("A3", "Z", "a"): 999})["changed"]
    rng = np.random.default_rng(np.random.SeedSequence(20261219).spawn(201)[7])
    assert [got["A3|Z|0|a"], got["A3|Z|1|a"]] == rng.multinomial(999, [0.5, 0.5]).tolist()


def _fixture(tmp: Path) -> tuple[Path, Path, Path]:
    index = [
        _cell("A1", "Zacapa", 0, "a", 5),
        _cell("A1", "Zacapa", 1, "a", 6),
        _cell("A1", "Zacapa", 2, "a", 4),
        _cell("A1", "Zacapa", 0, "b", None),
        _cell("A1", "Zacapa", 1, "b", 3),
    ]
    ip = tmp / "index.jsonl"
    ip.write_text("".join(json.dumps(r) + "\n" for r in index), encoding="utf-8")
    cp = tmp / "candidates.jsonl"
    cp.write_text(
        json.dumps({"cell_id": "A1|Zacapa|0|a", "class": "one_reader", "published": 5, "others": [["V", 8]]})
        + "\n"
        + json.dumps({"cell_id": "A1|Zacapa|1|a", "class": "one_reader", "published": 6, "others": [["V", 3]]})
        + "\n"
        + json.dumps({"cell_id": "A1|Zacapa|0|b", "class": "empty", "published": None, "others": [["V", 2]]})
        + "\n",
        encoding="utf-8",
    )
    ine = tmp / "ine"
    ine.mkdir()
    (ine / "cuadro_A1_departamentos.csv").write_text("departamento,a,b\nZacapa,15,20\n", encoding="utf-8")
    return ip, cp, ine


def test_main_writes_draws_and_manifest(tmp_path: Path) -> None:
    ip, cp, ine = _fixture(tmp_path)
    out = tmp_path / "draws"
    assert bd.main([str(ip), str(cp), str(ine), str(out)]) == 0
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["run_seed"] == 20261219
    assert [m["draw"] for m in manifest["draws"]] == list(range(1, 201))
    for m in manifest["draws"]:
        raw = (out / f"draw_{m['draw']}.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest() == m["sha256"]
        draw = json.loads(raw)
        assert draw["changed"]["A1|Zacapa|0|b"] == 17
        a = {"A1|Zacapa|0|a": 5, "A1|Zacapa|1|a": 6} | {k: v for k, v in draw["changed"].items() if k.endswith("|a")}
        assert sum(a.values()) + 4 == 15
    again = tmp_path / "again"
    bd.main([str(ip), str(cp), str(ine), str(again)])
    assert (again / "manifest.json").read_bytes() == (out / "manifest.json").read_bytes()


def test_real_report_first_draws_keep_every_total() -> None:
    index = [json.loads(x) for x in (ROOT / "data/cells/index.jsonl").read_text(encoding="utf-8").splitlines()]
    spec = importlib.util.spec_from_file_location("m4_inventory", ROOT / "scripts" / "m4_inventory.py")
    assert spec is not None
    assert spec.loader is not None
    inv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inv)
    recorded = inv.recorded(index)
    cand = {
        r["cell_id"]: bd.candidates(r["cell_id"], r["value"], [list(x) for x in sorted(recorded[r["cell_id"]])])
        for r in index
        if r["value"] is not None and r["cell_id"] in recorded
    }
    assert sum(len(v[0]) > 1 for v in cand.values()) == 960  # 961 before D-41 corrected 15 cells
    cols, checks = bd.columns(index), printed_checks(ROOT / "data/ine2002")
    published = {r["cell_id"]: r["value"] for r in index}
    for d in (1, 2, 3):
        draw = bd.make_draw(d, cols, cand, checks)
        values = published | draw["changed"]
        sums: dict[tuple[str, str, str], int] = defaultdict(int)
        for r in index:
            sums[(r["cuadro"], r["departamento"], r["variable"])] += values[r["cell_id"]]
        assert all(total == checks[k] for k, total in sums.items())
        assert sum(v is None for v in values.values()) == 0


@pytest.mark.parametrize("movable", [True, False])
def test_a_nan_published_value_is_refused_by_name(movable: bool) -> None:
    """An empty cell is null in the index. A NaN is damage: drawing over it hides it, and make_draw calls it changed."""
    cells = [_cell("A1", "Z", 0, "a", 5), _cell("A1", "Z", 1, "a", 6), _cell("A1", "Z", 2, "a", None)]
    cells[0]["value"] = float("nan")
    cand = {"A1|Z|0|a": ([5, 8], [0.5, 0.5])} if movable else {}
    with pytest.raises(ValueError, match=r"^A1\|Z\|0\|a: the published value is NaN"):
        bd.draw_column(np.random.default_rng(1), cells, cand, 11)


def test_a_column_with_nothing_to_draw_is_never_counted_as_kept() -> None:
    """Its cells miss the printed total, but no draw was tried and given up."""
    cells = [_cell("A1", "Z", 0, "a", 5), _cell("A1", "Z", 1, "a", 6)]
    assert bd.draw_column(np.random.default_rng(1), cells, {}, 12) == ({}, False)
