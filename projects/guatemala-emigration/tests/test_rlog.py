"""Acceptance tests for src/rlog.py (brief B-019): R runs in English and its stderr is never lost."""

import subprocess
import warnings
from pathlib import Path

import pytest

from src import rlog

WARN = ["Rscript", "-e", 'warning("planted")']
CLEAN = ["Rscript", "-e", "invisible(1)"]


def test_constant() -> None:
    """The environment variable that names the log."""
    assert rlog.LOG_VAR == "R_STDERR_LOG"


@pytest.mark.needs_r
def test_log_appends_english(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """With the log named: stderr is appended under a header, in English even if the shell asks for Spanish."""
    log = tmp_path / "r.log"
    log.write_text("before\n", encoding="utf-8")
    monkeypatch.setenv("R_STDERR_LOG", str(log))
    monkeypatch.setenv("LANGUAGE", "es")
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        rlog.run_rscript(WARN)
        rlog.run_rscript(CLEAN)
    text = log.read_text(encoding="utf-8")
    assert text.startswith("before\n=== Rscript -e warning(\"planted\")\n")
    assert "Warning message" in text and "planted" in text and "Aviso" not in text
    assert text.count("=== ") == 2 and "=== Rscript -e invisible(1)\n" in text


@pytest.mark.needs_r
def test_warns_without_log(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without the log: R's stderr becomes a Python RuntimeWarning (so run logs and fit_warnings.py see it)."""
    monkeypatch.delenv("R_STDERR_LOG", raising=False)
    with pytest.warns(RuntimeWarning, match=r"-e: Warning message:\s+planted"):
        rlog.run_rscript(WARN)


@pytest.mark.needs_r
def test_clean_run_is_silent(monkeypatch: pytest.MonkeyPatch) -> None:
    """No stderr, no warning; the completed process is returned with its output as text."""
    monkeypatch.delenv("R_STDERR_LOG", raising=False)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        r = rlog.run_rscript(["Rscript", "-e", "cat('ok')"])
    assert r.stdout == "ok" and r.returncode == 0


@pytest.mark.needs_r
def test_failure_raises_with_stderr(monkeypatch: pytest.MonkeyPatch) -> None:
    """A failing script raises CalledProcessError carrying the exit code and R's message."""
    monkeypatch.delenv("R_STDERR_LOG", raising=False)
    with pytest.raises(subprocess.CalledProcessError) as err, pytest.warns(RuntimeWarning):
        rlog.run_rscript(["Rscript", "-e", 'stop("boom")'])
    assert err.value.returncode == 1 and "boom" in err.value.stderr


@pytest.mark.needs_r
def test_environment_kept(monkeypatch: pytest.MonkeyPatch) -> None:
    """Other environment variables reach R (thread limits must)."""
    monkeypatch.delenv("R_STDERR_LOG", raising=False)
    monkeypatch.setenv("OMP_NUM_THREADS", "1")
    r = rlog.run_rscript(["Rscript", "-e", "cat(Sys.getenv('OMP_NUM_THREADS'), Sys.getenv('LANGUAGE'))"])
    assert r.stdout == "1 en"
