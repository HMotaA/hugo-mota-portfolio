"""Checks inside docs/checks that could pass without comparing anything, or vanish under `python -O` (2026-12-26)."""

import importlib.util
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
