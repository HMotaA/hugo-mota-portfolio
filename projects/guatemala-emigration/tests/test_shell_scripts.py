"""The shell scripts stop on a failed step, a bad download or the wrong folder (code review 2026-12-26)."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def executable(path: Path, body: str) -> None:
    """Write a small shell program."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!/bin/bash\n{body}\n", encoding="utf-8")
    path.chmod(0o755)


def project(tmp: Path, script: str) -> Path:
    """A throwaway project folder holding one script, at the depth the scripts expect."""
    root = tmp / "a" / "b" / "project"
    (root / "scripts").mkdir(parents=True)
    shutil.copy(SCRIPTS / script, root / "scripts" / script)
    return root


def run(root: Path, script: str, cwd: Path, first: Path) -> subprocess.CompletedProcess[str]:
    """Run the script from cwd with the folder `first` ahead on the PATH."""
    path = os.pathsep.join([str(first), str(Path(sys.executable).parent), os.environ["PATH"]])
    cmd = ["bash", str(root / "scripts" / script)]
    return subprocess.run(cmd, cwd=cwd, env=os.environ | {"PATH": path}, capture_output=True, text=True, check=False)  # noqa: S603


def test_a_wrong_download_is_not_kept(tmp_path: Path) -> None:
    """The bad file used to stay in place, so every later run failed on it without fetching again."""
    root = project(tmp_path, "fetch_geo.sh")
    (root / "data" / "geo").mkdir(parents=True)
    executable(tmp_path / "bin" / "curl", 'while [ $# -gt 0 ]; do [ "$1" = -o ] && echo wrong > "$2"; shift; done')
    out = run(root, "fetch_geo.sh", root, tmp_path / "bin")
    assert (out.returncode, "hash mismatch" in out.stderr) == (1, True)
    assert list((root / "data" / "geo").iterdir()) == []


def test_training_stops_when_any_seed_fails(tmp_path: Path) -> None:
    """`wait a b c` returns the status of c only: a failed seed1 went on to the next runs."""
    root = project(tmp_path, "m2_train_all.sh")
    check = tmp_path / "studio" / "skills" / "pre-registration" / "scripts" / "rule_check.py"
    check.parent.mkdir(parents=True)
    check.write_text("", encoding="utf-8")
    calls = tmp_path / "calls"
    executable(root / ".venv" / "bin" / "python", f'echo "$*" >> {calls}\n[[ "$*" != *models/reader/seed1" "* ]]')
    out = run(root, "m2_train_all.sh", root, tmp_path)
    ran = calls.read_text(encoding="utf-8")
    assert out.returncode == 1
    assert all(f"models/reader/seed{i} " in ran for i in (1, 2, 3))
    assert "seed1_repeat" not in ran
    assert "a training run failed" in out.stderr
    assert not (root / "run" / "heavy.lock").exists()


def test_addback_finds_its_project_from_any_folder(tmp_path: Path) -> None:
    """It read the lock and the config from the current folder, so from elsewhere it missed the heavy lock."""
    root = project(tmp_path, "m7_addback.sh")
    (root / "config").mkdir()
    (root / "config" / "paths.yaml").write_text("microdata_2018: {dir: nowhere}\n", encoding="utf-8")
    (root / "run").mkdir()
    (root / "run" / "heavy.lock").write_text(f"another job\n{os.getpid()}\n", encoding="utf-8")
    out = run(root, "m7_addback.sh", tmp_path, tmp_path)
    assert (out.returncode, "refused: " in out.stdout, "is held by another job" in out.stdout) == (2, True, True)
