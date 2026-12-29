"""Checks inside docs/checks that could pass without comparing anything, or vanish under `python -O` (2026-12-26)."""

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
SETS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "R_STDERR_LOG")


def load(monkeypatch: pytest.MonkeyPatch, path: str) -> ModuleType:
    """Import a study script by path, from the project root, without leaving traces for other tests."""
    monkeypatch.chdir(ROOT)
    monkeypatch.setattr(sys, "path", [str(ROOT / path).rsplit("/", 1)[0], str(ROOT), *sys.path])
    spec = importlib.util.spec_from_file_location("study_script", ROOT / path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    for name in SETS:  # the scripts write these at import; monkeypatch puts them back
        monkeypatch.setenv(name, "1")
    before = set(sys.modules)
    spec.loader.exec_module(module)
    for name in set(sys.modules) - before:
        if "docs/checks" in str(getattr(sys.modules[name], "__file__", "")):
            del sys.modules[name]  # two folders have a script of the same name
    return module


@pytest.mark.parametrize(("calls", "code"), [(0, 1), (3, 1), (4, 0)])
def test_the_warning_count_needs_calls_from_every_run(tmp_path: Path, calls: int, code: int) -> None:
    (tmp_path / "r.log").write_text("=== Rscript src/glmm.R\n" * calls, encoding="utf-8")
    (tmp_path / "py.log").write_text("", encoding="utf-8")
    script = str(ROOT / "docs/checks/sensibilidad/warnings.py")
    done = subprocess.run(  # noqa: S603 - our own script
        [sys.executable, script, str(tmp_path / "r.log"), str(tmp_path / "py.log")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == code, done.stderr
    assert "Traceback" not in done.stderr


def test_the_published_models_must_be_there_and_match_on_every_municipality(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    m = load(monkeypatch, "docs/checks/municipal-history/predict.py")
    monkeypatch.setattr(m.c, "WORK", tmp_path)
    pub = pd.DataFrame({"modelo": "c", "departamento": 1, "muni_2002": [101, 102], "pred": [0.1, 0.2]})
    (tmp_path / "folds").mkdir()
    with pytest.raises(ValueError, match="no refitted published model"):
        m.check_published(pub)
    pub.iloc[:1].to_csv(tmp_path / "folds" / "c_01_published.csv", index=False)
    with pytest.raises(ValueError, match="does not come back"):
        m.check_published(pub)
    pub.to_csv(tmp_path / "folds" / "c_01_published.csv", index=False)
    m.check_published(pub)


def test_a_locked_department_stops_the_urban_shape_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """An `assert` guarded the locked departments; `python -O` drops asserts."""
    pytest.importorskip("numba", reason="the study scripts' compiled fitter is installed on the Mac only")
    m = load(monkeypatch, "docs/checks/urban-shape/run.py")
    monkeypatch.setattr(m.sl, "load_inputs", lambda: pd.DataFrame({"departamento": [1, 99]}))
    monkeypatch.setattr(m.sl, "test_department_codes", lambda: {99})
    monkeypatch.setattr(sys, "argv", ["run.py", str(tmp_path)])
    with pytest.raises(ValueError, match="locked test department"):
        m.main()


def test_the_fit_audit_runs_from_a_clone_without_the_microdata_table(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    gp = load(monkeypatch, "docs/checks/fit-audit/gp.py")
    monkeypatch.setattr(gp.jb, "HISTORY", tmp_path)
    assert set(gp.frames()) == {"PRED", "SENS-sin_divididos", "SENS-ventana_2009", "SENS-cota_superior", "STEP9"}
    assert "municipal-history fits left out" in capsys.readouterr().err


def test_the_fit_audit_lists_every_other_model_from_a_clone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pytest.importorskip("numba")  # not in requirements.txt; docs/checks/fit-audit/README.md says so
    jobs = load(monkeypatch, "docs/checks/fit-audit/jobs.py")
    monkeypatch.setattr(jobs, "HISTORY", tmp_path)
    ids = [j.id for j in jobs.all_jobs(tmp_path)]
    assert not [i for i in ids if i.startswith("MH-")]
    assert {i.split("-")[0] for i in ids} == {"CI", "P2", "PRED", "PT", "US", "SENS", "STEP9"}


def test_the_table_of_fits_is_not_rewritten_without_the_microdata_table(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    collect = load(monkeypatch, "docs/checks/fit-audit/collect.py")
    monkeypatch.setattr(collect, "has_history", lambda: False)
    monkeypatch.setattr(collect, "HERE", tmp_path)
    monkeypatch.setattr(sys, "argv", ["collect.py", str(tmp_path)])
    with pytest.raises(SystemExit, match="not written"):
        collect.main()
    assert not list(tmp_path.iterdir())


def test_a_repeated_model_needs_no_undocumented_setting(monkeypatch: pytest.MonkeyPatch) -> None:
    mixed = load(monkeypatch, "docs/checks/fit-audit/mixed.py")
    monkeypatch.delenv("AUDIT_TMP", raising=False)

    def fake(cmd: list[str], **_: object) -> subprocess.CompletedProcess[str]:
        Path(cmd[3]).write_text("what,value,se\nb:x,0.5,0.1\nsd:dep,0.6,\n", encoding="utf-8")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(mixed.subprocess, "run", fake)
    data = pd.DataFrame({"muni_2002": [101], "departamento": 1, "y": 1, "n": 10, "x": 0.0})
    got = mixed.repeat(mixed.jb.Job("T", "", "", data, ["x"]))
    assert (got["b:x"], got["se:x"], got["messages"]) == (0.5, 0.1, 0)


HOMES = ((101, 1, 1, 1), (101, 2, 1, 2), (1301, 3, 1, 2))  # municipality, dwelling, household, area (1 urban, 2 rural)
STAYED = ((1, 1, 2, 30, 1), (2, 1, 1, 25, 1), (2, 1, 1, 50, 1), (2, 1, 1, 40, 15), (3, 1, 1, 40, 1))
LEFT = ((1, 1, 2, 24, 2015), (2, 1, 1, 17, 2010), (2, 1, 1, 33, 2016), (2, 1, 1, 35, 2018), (3, 1, 1, 33, 2016))


def person_years() -> pd.DataFrame:
    """Return the made-up people's cells: one row per person and year from 2008 to 2017 (code 15 is not a person)."""
    home = {(v, h): (m // 100, a) for m, v, h, a in HOMES}
    rows = [(*home[v, h], sex, t, age - (2018 - t), 1, 0) for v, h, sex, age, kin in STAYED for t in range(2008, 2018)
            if kin != 15]  # fmt: skip
    rows += [(*home[v, h], sex, t, age - (year - t), 1, int(t == year)) for v, h, sex, age, year in LEFT
             for t in range(2008, 2018) if t <= year]  # fmt: skip
    return pd.DataFrame(rows, columns=["dep", "area", "sex", "t", "age_b", "py", "ev"])


def hand_check(tmp_path: Path, cells: pd.DataFrame) -> subprocess.CompletedProcess[str]:
    """Run the Part 4 hand check on made-up people under a home and a project folder of their own."""
    raw, project = tmp_path / "Documents/Datos Guatemala/db_csv_", tmp_path / "project"
    raw.mkdir(parents=True)
    (project / "config").mkdir(parents=True)
    (project / "sealed/person_years").mkdir(parents=True)
    (project / "src").symlink_to(ROOT / "src")
    where = {v: m for m, v, _, _ in HOMES}
    tables = {
        "HOGAR_BDP": (["MUNICIPIO", "NUM_VIVIENDA", "NUM_HOGAR", "AREA"], HOMES),
        "PERSONA - BDP": (
            ["MUNICIPIO", "NUM_VIVIENDA", "NUM_HOGAR", "PCP6", "PCP7", "PCP5"],
            [(where[p[0]], *p) for p in STAYED],
        ),
        "MIGRACION_BDP": (
            ["MUNICIPIO", "NUM_VIVIENDA", "NUM_HOGAR", "PEI3", "PEI4", "PEI5"],
            [(where[p[0]], *p) for p in LEFT],
        ),
    }
    for name, (columns, rows) in tables.items():
        pd.DataFrame(rows, columns=columns).to_csv(raw / f"{name}.csv", index=False)
    (project / "config/test_departments.json").write_text(
        json.dumps({"test_departments": ["Huehuetenango"]}), encoding="utf-8"
    )
    cells.to_parquet(project / "sealed/person_years/cells_a.parquet", index=False)
    return subprocess.run(  # noqa: S603 - this Python, a fixed script
        [sys.executable, str(ROOT / "docs/checks/part4_hand_check.py"), str(project)],
        env=os.environ | {"HOME": str(tmp_path)},
        capture_output=True,
        text=True,
        check=False,
    )


def test_the_hand_check_passes_when_the_cells_match(tmp_path: Path) -> None:
    done = hand_check(tmp_path, person_years())
    assert done.returncode == 0, done.stderr
    table = done.stdout.splitlines()[1:]
    assert [line.split()[-1] for line in table] == ["True"] * 3
    assert all(int(line.split()[-5]) > 0 for line in table)  # each cell holds person-years, so it compares something


@pytest.mark.parametrize("column", ["py", "ev"])
def test_the_hand_check_exits_1_on_one_planted_difference(tmp_path: Path, column: str) -> None:
    """It printed "coincide False" and ended with exit 0 until 2026-12-26."""
    cells = person_years()
    one = cells[(cells["sex"] == 1) & (cells["area"] == 2) & (cells["dep"] == 1) & cells["age_b"].between(30, 44)]
    cells.loc[one.index[0], column] += 1
    done = hand_check(tmp_path, cells)
    assert done.returncode == 1
    assert "the hand check found a difference" in done.stderr
    assert [line.split()[-1] for line in done.stdout.splitlines()[1:]] == ["True", "True", "False"]
