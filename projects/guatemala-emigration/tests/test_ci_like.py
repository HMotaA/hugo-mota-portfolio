"""The check that runs the tests as GitHub's machine would (scripts/ci_like.py)."""

import os
from pathlib import Path

import pytest

from scripts import ci_like

PINS = "numpy==2.4.0 \\\n    --hash=sha256:00\nPyYAML==6.0.3\n"
OWNERS = {"numpy": ["numpy"], "yaml": ["PyYAML"], "numba": ["numba"], "pypdfium2": ["pypdfium2"], "pip": ["pip"]}


def test_only_packages_without_a_pin_are_hidden() -> None:
    assert ci_like.hidden(PINS, OWNERS) == {"numba", "pypdfium2"}


def test_a_requirements_file_without_pins_stops() -> None:
    with pytest.raises(ValueError, match="no pinned package"):
        ci_like.hidden("# nothing\n", OWNERS)


def test_a_hidden_package_cannot_be_imported_and_others_can() -> None:
    hook = ci_like.Hide({"numba"})
    with pytest.raises(ModuleNotFoundError, match="hidden"):
        hook.find_spec("numba.core")
    assert hook.find_spec("numpy") is None


def test_the_path_loses_only_the_folder_with_r(tmp_path: Path) -> None:
    (tmp_path / "r").mkdir()
    (tmp_path / "bin").mkdir()
    (tmp_path / "r" / "Rscript").touch()
    path = os.pathsep.join([str(tmp_path / "r"), str(tmp_path / "bin")])
    assert ci_like.without_r(path) == str(tmp_path / "bin")


def test_the_pins_of_this_project_hide_what_broke_ci() -> None:
    found = ci_like.hidden(Path("requirements.txt").read_text(encoding="utf-8"), OWNERS)
    assert found == {"numba", "pypdfium2"}
