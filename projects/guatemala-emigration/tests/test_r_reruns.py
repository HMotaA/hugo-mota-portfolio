"""R scripts of docs/checks that read only published tables, run again in a scratch folder: same numbers."""

import os
import shutil
from pathlib import Path

import pandas as pd
import pytest

from src.rlog import run_rscript

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = ("replication", "replication-2", "theme-gains")


@pytest.fixture
def copy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Copy the scripts without their tables beside links to the public data, and go there."""
    for name in FOLDERS:
        shutil.copytree(
            ROOT / "docs/checks" / name, tmp_path / "docs/checks" / name, ignore=shutil.ignore_patterns("*.csv")
        )
    for name in ("data", "config", ".venv"):
        (tmp_path / name).symlink_to(ROOT / name)
    for name in ("OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OMP_NUM_THREADS"):
        monkeypatch.setenv(name, "1")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _same(copy: Path, table: str, within: float) -> None:
    """Compare a table just written with the published one."""
    new, old = (pd.read_csv(base / "docs/checks" / table) for base in (copy, ROOT))
    pd.testing.assert_frame_equal(new, old, check_exact=False, rtol=0, atol=within)


@pytest.mark.needs_r
def test_theme_gains(copy: Path) -> None:
    """theme-gains/recompute.R: each model's error, as in the published scores."""
    said = run_rscript(["Rscript", "docs/checks/theme-gains/recompute.R"]).stdout.split()
    got = dict(zip(said[::2], map(float, said[1::2]), strict=True))
    want = pd.read_csv(ROOT / "docs/checks/theme-gains/scores.csv").set_index("modelo")["mae_municipio"]
    both = [m for m in got if m in want.index]
    assert len(both) >= 20
    assert [got[m] for m in both] == pytest.approx(want[both].tolist(), abs=0.00501)


@pytest.mark.needs_r
def test_replication_2(copy: Path) -> None:
    """replication-2/diagram.R and residuals.R, with base.R and replication/laml.R behind them."""
    os.chdir(copy / "docs/checks/replication-2")  # the fixture's chdir is undone at the end
    for script in ("diagram.R", "residuals.R"):
        run_rscript(["Rscript", script])
    _same(copy, "replication-2/diagram.csv", 1e-6)
    for table in ("moran.csv", "curvature.csv", "deciles.csv"):
        _same(copy, f"replication-2/{table}", 2e-4)


@pytest.mark.needs_r
def test_types(copy: Path) -> None:
    """replication/types.R and common.R: the groups' criterion, sizes and shares. Two processes, so the draws differ."""
    folder = copy / "docs/checks/replication"
    text = (folder / "types.R").read_text(encoding="utf-8")
    assert "mc.cores=5" in text
    (folder / "types.R").write_text(text.replace("mc.cores=5", "mc.cores=2"), encoding="utf-8")
    os.chdir(folder)
    run_rscript(["Rscript", "types.R"])
    new, old = (pd.read_csv(base / "docs/checks/replication/types_k_rule.csv") for base in (copy, ROOT))
    assert new["bic"][:4].tolist() == pytest.approx(old["bic"][:4].tolist(), abs=0.2)
    assert new["min_size"][:4].tolist() == old["min_size"][:4].tolist()
    assert new["median_ari"][2:4].tolist() == pytest.approx(old["median_ari"][2:4].tolist(), abs=0.12)
    shares = [pd.read_csv(base / "docs/checks/replication/types_shares.csv")["share"] for base in (copy, ROOT)]
    assert shares[0].tolist() == pytest.approx(shares[1].tolist(), abs=1e-9)
