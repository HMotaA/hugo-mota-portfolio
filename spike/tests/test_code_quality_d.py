"""Judge-written quality checks for the simulator package (after B-013c)."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_no_unused_type_ignores_in_the_simulator():
    done = subprocess.run([sys.executable, "-m", "mypy", "--warn-unused-ignores", "spike/src/simulator"],
                          check=False, cwd=ROOT, capture_output=True, text=True)
    assert done.returncode == 0, done.stdout


def test_engine_docstrings_name_the_real_quantities():
    source = (ROOT / "spike" / "src" / "simulator" / "engine.py").read_text()
    assert "segment" not in source and "baseline B" not in source   # S is yes-when-opened, B is call-back
    assert "call-back" in source or "callback" in source.split('"""')[1]
