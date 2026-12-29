"""Checks in scripts/ that could pass, or go quiet, without having checked anything (code review 2026-12-26)."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import card_gate  # noqa: E402
import flag_reads  # noqa: E402
import m1_box_test  # noqa: E402
import m1_boxes  # noqa: E402
import m1_read_vision as vision  # noqa: E402
import m3_explain  # noqa: E402
import m4_subset_check  # noqa: E402
import m8_geo_check as geo  # noqa: E402

SQUARE = [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0], [0.0, 0.0]]
HOLE = [[0.4, 0.4], [0.6, 0.4], [0.6, 0.6], [0.4, 0.6], [0.4, 0.4]]


def geo_files(tmp: Path, lon: float | None) -> list[str]:
    """Write one square municipality and its centre at (lon, 0.5); return the check's arguments."""
    shape = {"properties": {"shapeID": "s"}, "geometry": {"type": "Polygon", "coordinates": [SQUARE]}}
    (tmp / "g.json").write_text(json.dumps({"features": [shape]}), encoding="utf-8")
    match = {"muni_2002": [101, 101], "tipo": ["2002", "nuevo"], "shape_id": ["s", "s"], "shape_name": ["Uno", "Dos"]}
    pd.DataFrame(match).to_csv(tmp / "m.csv", index=False)
    pd.DataFrame({"muni_2002": [101], "lon_lugares": [lon], "lat_lugares": [0.5]}).to_csv(tmp / "c.csv", index=False)
    return [str(tmp / n) for n in ("g.json", "m.csv", "c.csv")]


def test_a_centre_without_coordinates_fails_the_geo_check(tmp_path: Path) -> None:
    """NaN > 5 is False, so a missing centre used to pass."""
    assert geo.main(geo_files(tmp_path, 0.5)) == 0
    assert geo.main(geo_files(tmp_path, None)) == 1


def test_the_distance_from_a_hole_is_to_the_edge_of_the_hole() -> None:
    """The centre of the hole is 0.1 degrees from its edge (11.06 km), not 0.5 from the outer one."""
    km = geo.distance_km(0.5, 0.5, {"type": "Polygon", "coordinates": [SQUARE, HOLE]})
    assert km == pytest.approx(0.1 * geo.KM_LAT, abs=0.01)


def test_an_unreadable_ink_count_is_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """Read as 0 ink with no text, it would have become the value 0 ("printed blank")."""
    for line, want in (("c0\t12\t345\n", ("a", 12, "345")), ("c0\tx\t\n", None)):
        done = subprocess.CompletedProcess(["x"], 0, stdout=line, stderr="")
        monkeypatch.setattr(vision.subprocess, "run", lambda *a, _done=done, **k: _done)
        if want:
            assert vision.read_image("p.png", [("a", (0.0, 0.0, 1.0, 1.0))])[0][:3] == want
        else:
            with pytest.raises(RuntimeError, match="without an ink count"):
                vision.read_image("p.png", [("a", (0.0, 0.0, 1.0, 1.0))])


def test_flagging_no_reader_at_all_is_not_a_success(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(flag_reads, "READS", tmp_path)
    assert flag_reads.main([]) == 1


@pytest.mark.parametrize(
    ("main", "argv"),
    [
        (card_gate.main, ["card.md"]),
        (m4_subset_check.main, ["scratch"]),
    ],
)
def test_wrong_arguments_print_the_usage(main, argv: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    assert main(argv) == 2
    assert "usage: " in capsys.readouterr().err


@pytest.mark.parametrize("argv", [["report.pdf"], ["no-such-report.pdf", "out"]])
def test_row_sheets_prints_its_usage(argv: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    pytest.importorskip("pypdfium2", reason="pypdfium2 is installed on the Mac only")
    import row_sheets  # noqa: PLC0415 - it needs pypdfium2, which CI does not have

    assert row_sheets.main(argv) == 2
    assert "usage: " in capsys.readouterr().err


def test_a_subset_fit_that_is_not_finite_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The list of non-finite fits was printed and the script still ended in success."""

    class Serial:
        """A stand-in for the process pool."""

        def __init__(self, max_workers: int) -> None:
            self.max_workers = max_workers

        def __enter__(self) -> "Serial":
            return self

        def __exit__(self, *_: object) -> None:
            return None

        map = staticmethod(map)

    monkeypatch.setattr(m4_subset_check, "ProcessPoolExecutor", Serial)
    monkeypatch.setattr(m4_subset_check, "frame", lambda: pd.DataFrame({"departamento": np.arange(1, 19)}))
    for finite, code in ((True, 0), (False, 1)):
        row = {"warned_nans_dev_resids": False, "all_finite": finite}
        monkeypatch.setattr(m4_subset_check, "one", lambda job, _row=row: {"subset": job[0], **_row})
        assert m4_subset_check.main([str(tmp_path / "s"), str(tmp_path / "out.json")]) == code


@pytest.mark.parametrize(
    ("models", "code", "says"),
    [([], 3, "is not loaded"), ([{"identifier": "reelsaver-x"}], 4, "ReelSaver is working")],
)
def test_the_explainer_says_why_it_did_not_start(
    models: list[dict], code: int, says: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    done = subprocess.CompletedProcess(["x"], 0, stdout=json.dumps(models), stderr="")
    monkeypatch.setattr(m3_explain.subprocess, "run", lambda *a, **k: done)
    with pytest.raises(SystemExit) as stop:
        m3_explain.loaded_model()
    assert stop.value.code == code
    assert says in capsys.readouterr().err


def test_no_box_to_test_is_named(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(m1_box_test, "OUT", tmp_path / "box_test.csv")  # never the published file
    (tmp_path / "boxes.jsonl").write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="holds no box of a confirmed cell"):
        m1_box_test.main([str(tmp_path)])


def test_a_relative_work_folder_is_where_the_boxes_go(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Loading the method's boxer changes the working folder, so a relative path no longer named the same place."""
    (tmp_path / "work").mkdir()
    monkeypatch.chdir(tmp_path)

    def build(_work: Path) -> tuple[list, dict]:
        monkeypatch.chdir("/")
        return [{"cell": "x"}], {"cells": 1, "unmatched_blocks": []}

    monkeypatch.setattr(m1_boxes, "build", build)
    assert m1_boxes.main(["work"]) == 0
    assert (tmp_path / "work" / "boxes.jsonl").read_text(encoding="utf-8") == '{"cell": "x"}\n'
