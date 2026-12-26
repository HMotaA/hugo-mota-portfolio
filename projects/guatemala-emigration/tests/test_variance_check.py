"""Part 4's fault, made again on simulated data: bam loses a planted SD, says "converged", and our check stops."""

from pathlib import Path

import pandas as pd
import pytest

from src.rlog import run_rscript

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def fits(tmp_path_factory: pytest.TempPathFactory) -> pd.DataFrame:
    """Run the three fits once (about 20 seconds): the same events in few rows, in many rows, and a dishonest refit."""
    out = tmp_path_factory.mktemp("variance") / "fits.csv"
    run_rscript(["Rscript", str(ROOT / "tests/r/variance_fault.R"), str(ROOT / "src/variance_check.R"), str(out)])
    return pd.read_csv(out).set_index("name")


@pytest.mark.needs_r
def test_a_sound_fit_finds_the_planted_sd_and_passes(fits: pd.DataFrame) -> None:
    few = fits.loc["few"]
    assert few["sd_dep"] == pytest.approx(0.6, abs=0.15)
    assert few["sd_muni"] == pytest.approx(0.8, abs=0.15)
    assert few["said"] == "passed"


@pytest.mark.needs_r
def test_many_sparse_rows_lose_the_sd_and_the_check_stops(fits: pd.DataFrame) -> None:
    """If a later mgcv finds the SD here, this test fails: the fault is fixed there, so renew the plant."""
    many = fits.loc["many"]
    assert many["rows"] > 1_000_000
    assert many["sd_dep"] < 0.02
    assert bool(many["converged"])
    assert "not at its best answer" in many["said"]


@pytest.mark.needs_r
def test_a_refit_of_another_model_is_refused(fits: pd.DataFrame) -> None:
    assert "not the same model" in fits.loc["lied", "said"]


CORE = """
source("{helper}")
well <- function(sd) 100 + 9 * sum(log(sd / c(0.6, 0.8))^2)
said <- function(code) tryCatch({{ code; "passed" }}, error = conditionMessage)
start <- function(d, m) c(dep = d, muni = m)
out <- c(best = said(check_variances(well, start(0.6, 0.8))),
         lost = said(check_variances(well, start(0.02, 0.8))),
         second = said(check_variances(well, start(0.6, 0.01))),
         unnamed = said(check_variances(well, c(0.6, 0.8))),
         zero = said(check_variances(well, start(0, 0.8))),
         silent = said(check_variances(function(sd) if (sd[[1]] == 0.6) 100 else NaN, start(0.6, 0.8))),
         blind = said(check_variances(function(sd) NA_real_, start(0.6, 0.8))))
write.csv(data.frame(name = names(out), said = out), "{out}", row.names = FALSE)
"""


@pytest.mark.needs_r
def test_the_check_works_for_any_tool_and_never_passes_in_silence(tmp_path: Path) -> None:
    """A criterion known by formula: only the fit at its minimum passes; a score that is not a number is an error."""
    script, out = tmp_path / "core.R", tmp_path / "said.csv"
    script.write_text(CORE.format(helper=ROOT / "src/variance_check.R", out=out), encoding="utf-8")
    run_rscript(["Rscript", str(script)])
    said = pd.read_csv(out).set_index("name")["said"]
    assert said["best"] == "passed"
    assert "SDs dep = 0.4, muni = 0.8 score" in said["lost"]
    assert "not at its best answer" in said["second"]
    assert "names(sd)" in said["unnamed"]
    assert "sd > 0" in said["zero"]
    assert "no criterion at SDs" in said["silent"]
    assert "is not a number" in said["blind"]
