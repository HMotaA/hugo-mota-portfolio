"""The R scripts find fit_check.R beside them, also in a folder with a space (Rscript writes that space as "~+~")."""

import shutil
import subprocess
from pathlib import Path

import pandas as pd
import pytest

from src import part2, rlog
from src.themes import load_config

ROOT = Path(__file__).resolve().parents[1]
USES_CHECK = sorted(p.name for p in (ROOT / "src").glob("*.R") if '"fit_check.R"))' in p.read_text(encoding="utf-8"))


@pytest.fixture
def spaced(tmp_path: Path) -> Path:
    """Copy the R scripts into a folder whose name has a space."""
    folder = tmp_path / "with a space"
    folder.mkdir()
    for f in (ROOT / "src").glob("*.R"):
        shutil.copy(f, folder)
    return folder


def test_the_scripts_that_source_the_check() -> None:
    assert USES_CHECK == ["glmm.R", "glmm_pred.R", "part4_coef.R", "part4_glm.R", "spatial.R"]


@pytest.mark.needs_r
@pytest.mark.parametrize("name", USES_CHECK)
def test_the_check_is_found_in_a_folder_with_a_space(spaced: Path, name: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """Without data the script must stop, but after it has read fit_check.R."""
    monkeypatch.delenv(rlog.LOG_VAR, raising=False)  # a check loaded by another test may have set it
    (spaced / "fit_check.R").write_text('stop("the check was read")\n', encoding="utf-8")
    with pytest.raises(subprocess.CalledProcessError) as stopped, pytest.warns(RuntimeWarning):
        rlog.run_rscript(["Rscript", str(spaced / name)])
    assert "the check was read" in stopped.value.stderr


@pytest.mark.needs_r
def test_a_fit_from_a_folder_with_a_space_is_the_same(spaced: Path) -> None:
    """The urban share model of Part 2, fitted from both folders."""
    frame = part2.model_frame(
        pd.read_csv(ROOT / "data/derived/dataset_dev.csv"),
        pd.read_csv(ROOT / "data/derived/geo_2002.csv"),
        load_config(ROOT / "config/themes.json"),
    )
    here, there = (part2.fit(frame, part2.model_specs()[2:3], f / "glmm.R", "gam") for f in (ROOT / "src", spaced))
    assert set(here["modelo"]) == {"Urban"}
    pd.testing.assert_frame_equal(here, there, check_exact=True)
