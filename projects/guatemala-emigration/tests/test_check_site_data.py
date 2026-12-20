"""Plants for scripts/check_site_data.py on the real committed site data (T-804)."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "site" / "public" / "data"
SCRIPT = ROOT / "scripts" / "check_site_data.py"


def run(tmp: Path, tab: dict, yrs: dict, gap: dict | None = None) -> subprocess.CompletedProcess[str]:
    """Write the files to tmp (the committed gap map unless given) and run the check against the real reports."""
    brecha = gap if gap is not None else json.loads((DATA / "brecha.json").read_text(encoding="utf-8"))
    (tmp / "brecha.json").write_text(json.dumps(brecha), encoding="utf-8")
    (tmp / "tablero.json").write_text(json.dumps(tab), encoding="utf-8")
    (tmp / "anios.json").write_text(json.dumps(yrs), encoding="utf-8")
    cmd = [sys.executable, str(SCRIPT), str(ROOT), str(tmp)]
    return subprocess.run(cmd, capture_output=True, text=True, check=False)  # noqa: S603


@pytest.fixture
def real() -> tuple[dict, dict]:
    """The committed board and year rail."""
    tab, yrs = (json.loads((DATA / f"{n}.json").read_text(encoding="utf-8")) for n in ("tablero", "anios"))
    return tab, yrs


def test_committed_data_passes(tmp_path: Path, real: tuple[dict, dict]) -> None:
    r = run(tmp_path, *real)
    assert r.returncode == 0, r.stdout
    assert r.stdout.strip().endswith("PASS  site data, 0 problem(s)")


def test_committed_figures(real: tuple[dict, dict]) -> None:
    tab, yrs = real
    assert tab["nacional"] == {"hogares": 3213140, "hogares_emigrante": 129614, "porcentaje": 4.03}
    states = [r["estado"] for r in tab["departamentos"]]
    assert (states.count("above"), states.count("near"), states.count("below")) == (8, 6, 8)
    assert tab["departamentos"][0]["nombre"] == "Huehuetenango"
    assert tab["departamentos"][-1]["nombre"] == "Sacatepéquez"
    assert len(yrs["departamentos"]) == 22
    assert sum(v for v in yrs["nacional"] if v is not None) == 192724


def test_hidden_households_added_back_fail(tmp_path: Path, real: tuple[dict, dict]) -> None:
    tab, yrs = copy.deepcopy(real[0]), real[1]
    tab["departamentos"][0]["hogares"] += 1500  # a suppressed municipality's base counted in
    r = run(tmp_path, tab, yrs)
    assert r.returncode == 1
    assert "differ from published" in r.stdout


def test_wrong_status_fails(tmp_path: Path, real: tuple[dict, dict]) -> None:
    tab, yrs = copy.deepcopy(real[0]), real[1]
    near = next(r for r in tab["departamentos"] if r["estado"] == "near")
    near["estado"] = "above"
    assert run(tmp_path, tab, yrs).returncode == 1


def test_order_fails(tmp_path: Path, real: tuple[dict, dict]) -> None:
    tab, yrs = copy.deepcopy(real[0]), real[1]
    tab["departamentos"][0], tab["departamentos"][1] = tab["departamentos"][1], tab["departamentos"][0]
    r = run(tmp_path, tab, yrs)
    assert "not ordered" in r.stdout


def test_small_year_cell_fails_the_schema(tmp_path: Path, real: tuple[dict, dict]) -> None:
    tab, yrs = real[0], copy.deepcopy(real[1])
    yrs["departamentos"][0]["conteos"][1] = 9
    r = run(tmp_path, tab, yrs)
    assert r.returncode == 1
    assert "anios:" in r.stdout


def test_national_year_changed_fails(tmp_path: Path, real: tuple[dict, dict]) -> None:
    tab, yrs = real[0], copy.deepcopy(real[1])
    yrs["nacional"][0] += 1
    assert run(tmp_path, tab, yrs).returncode == 1


def test_extra_field_fails_the_schema(tmp_path: Path, real: tuple[dict, dict]) -> None:
    tab, yrs = copy.deepcopy(real[0]), real[1]
    tab["departamentos"][0]["municipios"] = [1301]
    assert "tablero:" in run(tmp_path, tab, yrs).stdout


def test_wrong_argument_count() -> None:
    r = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True, check=False)  # noqa: S603
    assert r.returncode == 2
    assert "usage" in r.stderr


def test_gap_counts_and_hidden_classes(real: tuple[dict, dict]) -> None:
    gap = json.loads((DATA / "brecha.json").read_text(encoding="utf-8"))
    assert gap["conteos"] == {"more": 15, "less": 10, "none": 289, "hidden": 17}
    assert sum(m["prueba"] for m in gap["municipios"]) == 65


def test_suppressed_class_shown_fails(tmp_path: Path, real: tuple[dict, dict]) -> None:
    gap = json.loads((DATA / "brecha.json").read_text(encoding="utf-8"))
    hidden = next(m for m in gap["municipios"] if m["clase"] is None)
    hidden["clase"] = "less"
    r = run(tmp_path, *real, gap)
    assert r.returncode == 1
    assert f"municipality {hidden['id']}" in r.stdout


def test_test_flag_dropped_fails(tmp_path: Path, real: tuple[dict, dict]) -> None:
    gap = json.loads((DATA / "brecha.json").read_text(encoding="utf-8"))
    for m in gap["municipios"]:
        m["prueba"] = False
    assert run(tmp_path, *real, gap).returncode == 1
