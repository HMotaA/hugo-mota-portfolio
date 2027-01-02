"""Acceptance tests for src/budget_run.py (M4 T-403): the error budget's refit runner. No R is run: spies stand in."""

from __future__ import annotations

import csv
import json
import os
from pathlib import Path

import pytest

from src import budget_run as br

THEMES = {"themes": {"X": {"shares": {"s": {"num": ["d5__tierra"], "den": "d5__total_viviendas"}}}}}


def _draws(folder: Path, changes: dict[int, dict[str, int]]) -> Path:
    folder.mkdir(parents=True)
    for d in range(1, 201):
        (folder / f"draw_{d}.json").write_text(json.dumps({"draw": d, "changed": changes.get(d, {})}))
    return folder


def test_constants() -> None:
    assert (br.N_DRAWS, br.LIMIT_S) == (200, 36000)
    assert Path("data/derived/vecinos_2002.csv") == br.NEIGHBOURS
    assert Path("data/derived/dataset_dev.csv") == br.PUBLISHED
    assert br.RESULTS == ("part2_models.csv", "comparacion.csv")


def test_draws_to_refit(tmp_path: Path) -> None:
    changes = {
        3: {"D5|Zacapa|1|tierra": 5},  # input, development department
        4: {"D5|San Marcos|1|tierra": 5},  # input, test department
        5: {"D4|Zacapa|1|teja": 5},  # not an input
        6: {"A3|Zacapa|1|nieto": 9, "D5|Zacapa|2|total_viviendas": 7},  # second cell is an input
    }
    draws = _draws(tmp_path / "draws", changes)
    assert br.draws_to_refit(draws, THEMES, {"San Marcos"}) == [3, 6]


def test_the_first_and_the_last_draw_are_looked_at(tmp_path: Path) -> None:
    change = {"D5|Zacapa|1|tierra": 5}
    draws = _draws(tmp_path / "draws", {1: change, 200: change})
    assert br.draws_to_refit(draws, THEMES, set()) == [1, 200]


def _long(path: Path) -> None:
    rows = [
        {
            "cuadro": "D5",
            "departamento": "Zacapa",
            "municipio_ocr": "Zacapa",
            "fila": "0",
            "variable": "tierra",
            "valor": "10",
            "pagina_pdf": "1",
            "estado": "ok",
            "lectores": "",
        },
        {
            "cuadro": "D5",
            "departamento": "Zacapa",
            "municipio_ocr": "Gualán",
            "fila": "1",
            "variable": "tierra",
            "valor": "20",
            "pagina_pdf": "1",
            "estado": 'ok, "quoted"',
            "lectores": "",
        },
    ]
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def test_patch_long_replaces_only_changed_cells(tmp_path: Path) -> None:
    _long(tmp_path / "long.csv")
    br.patch_long(tmp_path / "long.csv", {"D5|Zacapa|1|tierra": 23}, tmp_path / "out.csv")
    with (tmp_path / "out.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert [r["valor"] for r in rows] == ["10", "23"]
    assert rows[1]["municipio_ocr"] == "Gualán"
    assert rows[1]["estado"] == 'ok, "quoted"'


def test_patch_long_unchanged_is_identical(tmp_path: Path) -> None:
    _long(tmp_path / "long.csv")
    br.patch_long(tmp_path / "long.csv", {}, tmp_path / "out.csv")
    assert (tmp_path / "out.csv").read_bytes() == (tmp_path / "long.csv").read_bytes()


def test_patch_long_refuses_a_missing_cell(tmp_path: Path) -> None:
    _long(tmp_path / "long.csv")
    with pytest.raises(ValueError, match="not in the long table"):
        br.patch_long(tmp_path / "long.csv", {"D5|Zacapa|9|tierra": 1}, tmp_path / "out.csv")


def test_real_long_table_round_trips(tmp_path: Path) -> None:
    br.patch_long(br.LONG, {}, tmp_path / "long.csv")
    assert (tmp_path / "long.csv").read_bytes() == br.LONG.read_bytes()


class Spy:
    """Record the calls the runner makes to part2, compare and dataset, and write their output files."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, list[str]]] = []

    def part2(self, argv: list[str]) -> int:
        self.calls.append(("part2", argv))
        Path(argv[4]).write_text("part2\n")
        return 0

    def compare(self, argv: list[str]) -> int:
        self.calls.append(("compare", argv))
        (Path(argv[5]) / "comparacion.csv").write_text("compare\n")
        return 0

    def dataset(self, argv: list[str]) -> int:
        self.calls.append(("dataset", argv))
        Path(argv[5]).write_text("dataset\n")
        return 0


@pytest.fixture
def spy(monkeypatch: pytest.MonkeyPatch) -> Spy:
    s = Spy()
    monkeypatch.setattr(br.part2, "main", s.part2)
    monkeypatch.setattr(br.compare, "main", s.compare)
    monkeypatch.setattr(br.dataset, "main", s.dataset)
    monkeypatch.delenv("R_STDERR_LOG", raising=False)
    return s


def test_refit_runs_part2_then_compare(tmp_path: Path, spy: Spy) -> None:
    seconds = br.refit(Path("d.csv"), tmp_path / "out")
    assert seconds >= 0
    assert spy.calls == [
        (
            "part2",
            [
                "d.csv",
                "data/derived/geo_2002.csv",
                "config/themes.json",
                "src/glmm.R",
                str(tmp_path / "out" / "part2_models.csv"),
            ],
        ),
        (
            "compare",
            [
                "d.csv",
                "data/derived/geo_2002.csv",
                "config/themes.json",
                "src/glmm_pred.R",
                "data/derived/vecinos_2002.csv",
                str(tmp_path / "out"),
            ],
        ),
    ]


def test_main_no_draw_to_refit(tmp_path: Path, spy: Spy) -> None:
    draws = _draws(tmp_path / "draws", {7: {"A3|Zacapa|1|nieto": 9}})
    refits = tmp_path / "refits"
    (refits / "5").mkdir(parents=True)
    (refits / "5" / "stale.csv").write_text("old")
    assert br.main(["abc1234", str(draws), str(refits)]) == 0
    assert not (refits / "5").exists()
    assert [c[0] for c in spy.calls] == ["part2", "compare"]
    assert spy.calls[0][1][0] == "data/derived/dataset_dev.csv"
    for name in br.RESULTS:
        assert (refits / "0" / f"{name}.rule").read_text() == "abc1234\n"
    timing = json.loads((refits / "timing.json").read_text())
    assert timing["refit_draws"] == []
    assert timing["stopped_by_timing_rule"] is False
    assert timing["rule_commit"] == "abc1234"
    assert os.environ["R_STDERR_LOG"] == str(refits / "r_stderr.log")


def test_main_refits_a_draw_that_changes_an_input(tmp_path: Path, spy: Spy) -> None:
    cell = "D5|Zacapa|3|tierra"
    draws = _draws(tmp_path / "draws", {9: {cell: 2050}})
    refits = tmp_path / "refits"
    assert br.main(["abc1234", str(draws), str(refits)]) == 0
    assert [c[0] for c in spy.calls] == ["part2", "compare", "dataset", "part2", "compare"]
    ds = spy.calls[2][1]
    assert ds == [
        str(refits / "9" / "long.csv"),
        "data/crosswalk/filas_2002_a_codigo.csv",
        "data/ine2002/cuadro_16_hogares_con_emigrante_1992_2002_departamentos.csv",
        "data/derived/target_2018_dev.csv",
        "config/test_departments.json",
        str(refits / "9" / "dataset.csv"),
    ]
    with (refits / "9" / "long.csv").open(encoding="utf-8", newline="") as f:
        values = {
            f"{r['cuadro']}|{r['departamento']}|{r['fila']}|{r['variable']}": r["valor"] for r in csv.DictReader(f)
        }
    assert values[cell] == "2050"
    assert spy.calls[3][1][0] == str(refits / "9" / "dataset.csv")
    assert json.loads((refits / "timing.json").read_text())["refit_draws"] == [9]


def test_main_stops_on_the_timing_rule(tmp_path: Path, spy: Spy, monkeypatch: pytest.MonkeyPatch) -> None:
    draws = _draws(tmp_path / "draws", {d: {"D5|Zacapa|3|tierra": 2050} for d in range(1, 11)})
    monkeypatch.setattr(br, "LIMIT_S", -1.0)  # any positive time for 10 draws exceeds it
    refits = tmp_path / "refits"
    assert br.main(["abc1234", str(draws), str(refits)]) == 3
    assert [c[0] for c in spy.calls] == ["part2", "compare"]
    timing = json.loads((refits / "timing.json").read_text())
    assert timing["stopped_by_timing_rule"] is True
    assert timing["refit_draws"] == list(range(1, 11))
    assert not (refits / "1").exists()
