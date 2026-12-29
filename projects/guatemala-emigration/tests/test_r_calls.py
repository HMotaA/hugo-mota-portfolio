"""Acceptance tests for brief B-020: every R call in src/ goes through src/rlog.run_rscript."""

from pathlib import Path

import pandas as pd
import pytest

from src import part2, predict_glmm, spatial
from src import predict_base as pb
from src.themes import load_config

ROOT = Path(__file__).resolve().parents[1]
DEV = ROOT / "data/derived/dataset_dev.csv"
GEO = ROOT / "data/derived/geo_2002.csv"
NB = ROOT / "data/derived/vecinos_2002.csv"
CFG = ROOT / "config/themes.json"


def test_no_direct_subprocess() -> None:
    """No module in src/ calls subprocess itself, except src/rlog.py."""
    for f in sorted((ROOT / "src").glob("*.py")):
        if f.name != "rlog.py":
            assert "subprocess" not in f.read_text(encoding="utf-8"), f.name


def _frame() -> pd.DataFrame:
    """Build the Part 2 model frame of the development data."""
    return part2.model_frame(pd.read_csv(DEV), pd.read_csv(GEO), load_config(CFG))


@pytest.mark.needs_r
def test_part2_fit_logs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """part2.fit runs R through run_rscript: the named log gets its header."""
    log = tmp_path / "r.log"
    monkeypatch.setenv("R_STDERR_LOG", str(log))
    out = part2.fit(_frame(), part2.model_specs()[2:3], ROOT / "src/glmm.R", "gam")
    assert set(out["modelo"]) == {"Urban"}
    assert log.read_text(encoding="utf-8").startswith(f"=== Rscript {ROOT / 'src/glmm.R'} ")


@pytest.mark.needs_r
def test_spatial_run_r_logs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """spatial.run_r runs R through run_rscript."""
    log = tmp_path / "r.log"
    monkeypatch.setenv("R_STDERR_LOG", str(log))
    out = spatial.run_r(ROOT / "src/spatial.R", "re", _frame(), NB, ["Urban__urbana"])
    assert len(out) == 266
    assert log.read_text(encoding="utf-8").startswith(f"=== Rscript {ROOT / 'src/spatial.R'} re\n")


@pytest.mark.slow
@pytest.mark.needs_r
def test_model_c_logs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """predict_glmm.model_c runs R through run_rscript."""
    log = tmp_path / "r.log"
    monkeypatch.setenv("R_STDERR_LOG", str(log))
    tr, te = pb.fold_frames(pd.read_csv(DEV), pd.read_csv(GEO), load_config(CFG), 9)
    out = predict_glmm.model_c(tr, te, ROOT / "src/glmm_pred.R", NB)
    assert len(out) == len(te)
    assert log.read_text(encoding="utf-8").startswith(f"=== Rscript {ROOT / 'src/glmm_pred.R'} ")
