"""Small published tables, made again from the public files by the script that wrote them (planted bugs, round 2).

Each of these scripts was run by no test: a wrong column or base in one of them went unseen on 1 January 2027.
"""

import csv
import importlib
import json
import re
import sys
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType
from typing import Any

import numpy as np
import pandas as pd
import pytest
from scipy.stats import binom
from threadpoolctl import threadpool_limits

from tests.test_study_checks import ROOT, load

CHECKS = ROOT / "docs/checks"


@pytest.fixture(autouse=True)
def one_thread() -> Iterator[None]:
    """Small matrices on many threads only wait for each other."""
    with threadpool_limits(1):
        yield


def as_imported(monkeypatch: pytest.MonkeyPatch, folder: str, *names: str) -> list[ModuleType]:
    """Import scripts of one check by their short names; several checks use the same ones."""
    monkeypatch.chdir(ROOT)
    monkeypatch.setattr(sys, "path", [str(CHECKS / folder), str(ROOT), *sys.path])
    for name in names:
        monkeypatch.delitem(sys.modules, name, raising=False)
    return [importlib.import_module(name) for name in names]


def test_the_intervals_of_the_extraction_page(monkeypatch: pytest.MonkeyPatch) -> None:
    made = load(monkeypatch, "scripts/m1_intervals.py").rows()
    with (ROOT / "reports/extraction/intervals.csv").open(encoding="utf-8", newline="") as f:
        assert [{k: str(v) for k, v in r.items()} for r in made] == list(csv.DictReader(f))


def test_the_intervals_of_the_reader_page(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    script = load(monkeypatch, "scripts/m2_intervals.py")
    given = tmp_path / "results/reader/run_result.json"
    given.parent.mkdir(parents=True)
    given.write_bytes((ROOT / "results/reader/run_result.json").read_bytes())
    (tmp_path / "reports/reader").mkdir(parents=True)
    monkeypatch.setattr(script, "ROOT", tmp_path)
    assert script.main() == 0
    name = "reports/reader/intervals.csv"
    assert (tmp_path / name).read_bytes() == (ROOT / name).read_bytes()


def test_the_minutes_of_the_sheet_readers(monkeypatch: pytest.MonkeyPatch) -> None:
    script = load(monkeypatch, "scripts/m1_score.py")

    class Read:
        """What speeds() asks of the scorer."""

        reads = ("vision_ocr", "qwen", "row_qwen")
        sheets = True

    want = json.loads((ROOT / "results/extraction/run_result.json").read_text(encoding="utf-8"))
    for key, value in script.speeds(Read()).items():
        assert value == want[key], key


def test_the_band_of_moving_draws(monkeypatch: pytest.MonkeyPatch) -> None:
    """The rule of 18 December quotes a chance of 0.195446; the cells corrected on 25 December move it to 0.195236."""
    script = load(monkeypatch, "scripts/m4_inventory.py")
    index = script.m1.jl("data/cells/index.jsonl")
    chances = script.moving_chance(index, script.recorded(index), script.reader_rates(index))
    chance = 1 - float(np.prod([1 - p for p in chances]))
    assert chance == pytest.approx(0.195446, abs=5e-4)
    score = (ROOT / "scripts/m4_score.py").read_text(encoding="utf-8")
    band = tuple(int(n) for n in binom.ppf([0.0005, 0.9995], 200, chance))
    assert f"MOVING_BAND = {band}" in score


def test_the_gains_and_the_yardstick_of_finding_3(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    common, fixed = as_imported(monkeypatch, "finding3", "common", "fixed")
    x = common.wide(pd.read_csv("reports/prediccion/predicciones.csv"))
    w17, w18 = common.weights(17), common.weights(18)
    published = pd.read_csv("reports/prediccion/comparacion.csv").set_index("modelo")
    for model in common.OTHERS:
        g = common.gain(*common.sums(x, model), w18)
        want = published.loc[model, ["mejora_vs_b", "ic_inf", "ic_sup"]].tolist()
        assert [round(g[k], 2) for k in ("gain", "lo", "hi")] == want, model
    monkeypatch.setattr(common, "HERE", tmp_path)
    fixed.yardstick(x, w17, w18)
    assert (tmp_path / "yardstick.csv").read_bytes() == (CHECKS / "finding3/yardstick.csv").read_bytes()


def test_the_chance_of_a_winner_on_four_departments(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _, common, run = as_imported(monkeypatch, "committee", "fitter", "common", "run")
    made: dict[str, pd.DataFrame] = {}
    monkeypatch.setattr(common, "save", made.__setitem__)
    run.chance()
    made["chance.csv"].to_csv(tmp_path / "chance.csv", index=False)
    pd.testing.assert_frame_equal(pd.read_csv(tmp_path / "chance.csv"), pd.read_csv(CHECKS / "committee/chance.csv"))


def test_the_rows_of_the_urban_shape_tests(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each test keeps its municipalities: a town with a rural majority is a town, not a rural place."""
    pytest.importorskip("numba", reason="the study scripts' compiled fitter is installed on the Mac only")
    (shape,) = as_imported(monkeypatch, "urban-shape", "shape_lib")
    _, tests, _ = shape.new_tests(shape.load_inputs())
    table = pd.read_csv(CHECKS / "urban-shape/results.csv")
    assert {t.name: int(t.rows.sum()) for t in tests} == dict(zip(table["test"], table["municipalities"], strict=True))


def test_the_western_highlands_of_the_gap_map(monkeypatch: pytest.MonkeyPatch) -> None:
    """The check of a finding that leans on one department counts the three departments that the page names."""
    report: Any = load(monkeypatch, "docs/checks/part3-lean/report.py")
    got = report.flags(0)
    page = " ".join((ROOT / "docs/results-part3-municipios.md").read_text(encoding="utf-8").split())
    said = re.search(r"Sololá \((\d+)\), Quiché \((\d+)\) and Quetzaltenango \((\d+)\) hold (\d+)", page)
    assert said is not None
    *each, total = (int(n) for n in said.groups())
    assert sum(each) == total == round(got["west"] * got["more"])
