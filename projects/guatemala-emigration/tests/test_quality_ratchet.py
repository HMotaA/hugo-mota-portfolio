"""Tests for scripts/quality_ratchet.py: the code-audit baseline may only tighten."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import quality_ratchet as qr  # noqa: E402

BASE = {"src/a.py": {"ANN001": 2, "T201": 1}, "tests/t.py": {"PT018": 3}}


def test_equal_counts_pass() -> None:
    assert qr.compare("ruff", BASE, json.loads(json.dumps(BASE))) == []


@pytest.mark.parametrize(
    ("now", "want"),
    [
        (
            {"src/a.py": {"ANN001": 3, "T201": 1}, "tests/t.py": {"PT018": 3}},
            "FAIL  ruff: src/a.py ANN001: 3 (baseline 2)",
        ),
        ({**BASE, "src/new.py": {"D103": 1}}, "FAIL  ruff: src/new.py D103: 1 (baseline 0)"),
        ({"src/a.py": {"ANN001": 2, "T201": 1, "S608": 1}, "tests/t.py": {"PT018": 3}}, "FAIL  ruff: src/a.py S608: 1"),
        (
            {"src/a.py": {"ANN001": 1, "T201": 1}, "tests/t.py": {"PT018": 3}},
            "STALE ruff: src/a.py ANN001: 1 (baseline 2)",
        ),
        ({"src/a.py": {"ANN001": 2, "T201": 1}}, "STALE ruff: tests/t.py PT018: 0 (baseline 3)"),
    ],
)
def test_any_difference_is_reported(now: dict, want: str) -> None:
    lines = qr.compare("ruff", BASE, now)
    assert len(lines) == 1
    assert lines[0].startswith(want)


def test_format_lists() -> None:
    assert qr.compare("format", ["src/a.py"], ["src/a.py"]) == []
    assert qr.compare("format", ["src/a.py"], ["src/a.py", "src/b.py"]) == [
        "FAIL  format: src/b.py needs formatting (not in the baseline)"
    ]
    assert qr.compare("format", ["src/a.py"], [])[0].startswith("STALE format: src/a.py")


def _project(tmp_path: Path, body: str) -> Path:
    """A tiny project with this repo's pyproject.toml and one source file."""
    shutil.copy(ROOT / "pyproject.toml", tmp_path / "pyproject.toml")
    for folder in qr.FOLDERS:
        (tmp_path / folder).mkdir()
    (tmp_path / "config").mkdir()
    (tmp_path / "src/mod.py").write_text(body, encoding="utf-8")
    return tmp_path


CLEAN = 'def double(x: int) -> int:\n    """Return twice x."""\n    return 2 * x\n'


def test_end_to_end_ruff_and_format(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Update writes the baseline; a planted print and a planted formatting slip fail; fixing them is STALE."""
    root = _project(tmp_path, CLEAN)
    tools = ["--tools", "ruff,format", "--root", str(root)]
    assert qr.main(["--update", *tools]) == 0
    assert qr.main(tools) == 0
    (root / "src/mod.py").write_text(
        CLEAN + '\n\ndef show(x: int) -> None:\n    """Print x."""\n    print( x )\n', encoding="utf-8"
    )
    capsys.readouterr()
    assert qr.main(tools) == 1
    out = capsys.readouterr().out
    assert "FAIL  ruff: src/mod.py T201: 1 (baseline 0)" in out
    assert "FAIL  format: src/mod.py needs formatting" in out
    assert qr.main(["--update", *tools]) == 0
    (root / "src/mod.py").write_text(CLEAN, encoding="utf-8")
    assert qr.main(tools) == 1
    assert "STALE ruff: src/mod.py T201: 0 (baseline 1)" in capsys.readouterr().out


def test_end_to_end_mypy(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A planted missing annotation is a new mypy finding."""
    pytest.importorskip("mypy")
    root = _project(tmp_path, CLEAN)
    tools = ["--tools", "mypy", "--root", str(root)]
    assert qr.main(["--update", *tools]) == 0
    (root / "src/mod.py").write_text(
        CLEAN + '\n\ndef half(x):\n    """Return half of x."""\n    return x / 2\n', encoding="utf-8"
    )
    capsys.readouterr()
    assert qr.main(tools) == 1
    assert "FAIL  mypy: src/mod.py no-untyped-def: 1 (baseline 0)" in capsys.readouterr().out


def test_unknown_tool_is_refused() -> None:
    with pytest.raises(SystemExit):
        qr.main(["--tools", "pylint"])


def test_this_repo_matches_its_baseline_for_ruff_and_format() -> None:
    """The committed baseline equals the tree (mypy runs in the gate, not here, to keep the suite quick)."""
    assert qr.main(["--tools", "ruff,format", "--root", str(ROOT)]) == 0


def test_a_tool_that_is_not_installed_is_an_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """`python -m mypy` without mypy exits 1 with nothing on stdout; that read as zero findings and passed."""
    gone = subprocess.CompletedProcess(["x"], 1, stdout="", stderr="No module named mypy")
    monkeypatch.setattr(qr.subprocess, "run", lambda *a, **k: gone)
    with pytest.raises(RuntimeError, match="mypy failed with exit 1: No module named mypy"):
        qr.collect("mypy", _project(tmp_path, CLEAN))


def test_a_tool_that_crashes_is_an_error(tmp_path: Path) -> None:
    """A broken configuration makes ruff exit 2; that must raise, never read as zero findings."""
    root = _project(tmp_path, CLEAN)
    (root / "pyproject.toml").write_text("[tool.ruff.lint]\nselect = [\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="ruff failed with exit 2"):
        qr.collect("ruff", root)
