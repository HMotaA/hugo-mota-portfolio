"""The commands of docs/REPRODUCE.md that read INE's 2018 files: closed departments, and the folder of the folds."""

import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

import pandas as pd

from src import part4_final, rebuild
from src.dataset import DEPT_CODES, locked_codes

ROOT = Path(__file__).resolve().parents[1]
NAMES = ROOT / "config/test_departments.json"


def commands() -> list[list[str]]:
    """Every `python ...` command of the page's section on the 2018 files, in order, split into words."""
    page = (ROOT / "docs/REPRODUCE.md").read_text(encoding="utf-8").split("## The 2018 files from INE")[1]
    return [shlex.split(c) for c in re.findall(r"`(python -[mc] [^`]+)`", page)]


def call(module: str) -> list[str]:
    """Words after `python -m module` in the page's only such command."""
    found = [c[3:] for c in commands() if c[:3] == ["python", "-m", module]]
    assert len(found) == 1, module
    return found[0]


def test_the_types_command_gets_development_rows_only(tmp_path: Path) -> None:
    before = commands()[: [c[2] for c in commands()].index("src.household_types_run")]
    full, given = call("src.rebuild")[-1], call("src.household_types_run")[0]
    row = dict.fromkeys(rebuild.COLUMNS, "1") | {"version": "2008", "size_b": "1-2"}
    written = pd.DataFrame([row | {"dep": str(d)} for d in sorted(DEPT_CODES.values())])
    place = {full: str(tmp_path / "all.csv"), "N": str(NAMES)}
    place[given] = place.get(given, str(tmp_path / "given.csv"))
    written.to_csv(place[full], index=False)
    for c in before:
        if c[1] == "-c":
            subprocess.run([sys.executable, "-c", *(place.get(w, w) for w in c[2:])], cwd=ROOT, check=True)  # noqa: S603 - the page's own command
    got = pd.read_csv(place[given], dtype=str)
    closed = locked_codes(str(NAMES))
    assert len(json.loads(NAMES.read_text(encoding="utf-8"))["test_departments"]) == len(closed) > 0
    assert set(got["dep"].astype(int)) == set(DEPT_CODES.values()) - closed
    pd.testing.assert_frame_equal(got, written[~written["dep"].astype(int).isin(closed)].reset_index(drop=True))


def test_the_bakeoff_keeps_its_folds_where_the_final_map_reads_them() -> None:
    assert Path(call("src.part4_bakeoff")[-2]) == part4_final.FOLDS_DIR
