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


@pytest.mark.needs_r
def test_a_normal_outcome_passes_and_its_sds_are_those_of_mgcv(fits: pd.DataFrame) -> None:
    assert fits.loc["normal", "said"] == "passed"
    assert bool(fits.loc["normal", "converged"])  # here: the SDs it prints equal gam.vcomp's


@pytest.mark.needs_r
def test_a_refit_that_ignores_sp_and_a_fit_without_reml_are_refused(fits: pd.DataFrame) -> None:
    assert "never changes" in fits.loc["deaf", "said"]
    assert "fit with REML, ML or fREML" in fits.loc["gcv", "said"]


FORMULA = """
a <- commandArgs(TRUE); source(a[1])
well <- function(sd) 100 + 9 * sum(log(sd / c(0.6, 0.8))^2)
said <- function(code) tryCatch({ code; "passed" }, error = conditionMessage)
start <- function(d, m) c(dep = d, muni = m)
hole <- function(p) said(check_variances(  # a better answer at one point only: the grid must go there
  function(sd) if (isTRUE(all.equal(unname(sd), p))) 90 else well(sd), start(0.6, 0.8)))
one <- function(sd) 100 + 9 * log(sd[[1]] / 0.6)^2
seen <- 0
count <- function(sd) { seen <<- seen + 1; well(sd) }
table <- check_variances(count, start(0.6, 0.8))
out <- c(best = said(check_variances(well, start(0.6, 0.8))),
         lost = said(check_variances(well, start(0.02, 0.8))),
         second = said(check_variances(well, start(0.6, 0.01))),
         unnamed = said(check_variances(well, c(0.6, 0.8))),
         zero = said(check_variances(well, start(0, 0.8))),
         silent = said(check_variances(function(sd) if (sd[[1]] == 0.6) 100 else NaN, start(0.6, 0.8))),
         blind = said(check_variances(function(sd) NA_real_, start(0.6, 0.8))),
         ignores = said(check_variances(function(sd) 100, start(0.02, 0.8))),
         ignores_one = said(check_variances(one, start(0.6, 0.8))),
         ignores_only = said(check_variances(function(sd) 100, c(dep = 0.02))),
         short_1 = said(check_variances(function(sd) well(sd) - (sd[[1]] == 0.4) * (9 * log(0.4 / 0.6)^2 + 0.7),
                                        start(0.6, 0.8))),
         noise = said(check_variances(function(sd) well(sd) - (sd[[1]] == 0.4) * (9 * log(0.4 / 0.6)^2 + 0.3),
                                      start(0.6, 0.8))),
         strict = said(check_variances(function(sd) well(sd) - (sd[[1]] == 0.4) * (9 * log(0.4 / 0.6)^2 + 0.3),
                                       start(0.6, 0.8), tolerance = 0.1)),
         low = hole(c(0.1, 0.8)), high = hole(c(1.6, 0.8)), half = hole(c(0.3, 0.8)), twice = hole(c(1.2, 0.8)),
         together = hole(c(0.2, 0.2)), other = hole(c(0.6, 0.1)),
         points = paste(nrow(table), seen), table = paste(names(table), collapse = " "))
write.csv(data.frame(name = names(out), said = out), a[2], row.names = FALSE)
"""
WANT = {
    "best": "passed",
    "lost": "SDs dep = 0.4, muni = 0.8 score",
    "second": "not at its best answer",
    "unnamed": "names(sd)",
    "zero": "sd > 0",
    "silent": "no criterion at SDs",
    "blind": "is not a number",
    "ignores": "never changes when the SD of dep",
    "ignores_one": "never changes when the SD of muni",
    "ignores_only": "never changes when the SD of dep",
    "short_1": "score 0.70 better",
    "noise": "passed",
    "strict": "score 0.30 better",
    "low": "dep = 0.1, muni = 0.8 score",
    "high": "dep = 1.6, muni = 0.8 score",
    "half": "dep = 0.3, muni = 0.8 score",
    "twice": "dep = 1.2, muni = 0.8 score",
    "together": "dep = 0.2, muni = 0.2 score",
    "other": "dep = 0.6, muni = 0.1 score",
    "points": "19 20",
    "table": "dep muni score fitted",
}


@pytest.mark.needs_r
def test_the_check_works_for_any_tool_and_never_passes_in_silence(tmp_path: Path) -> None:
    """A criterion known by formula: only its minimum passes; no answer, or one that never moves, is an error."""
    script, out = tmp_path / "core.R", tmp_path / "said.csv"
    script.write_text(FORMULA, encoding="utf-8")
    run_rscript(["Rscript", str(script), str(ROOT / "src/variance_check.R"), str(out)])
    said = pd.read_csv(out).set_index("name")["said"].astype(str)
    assert {k: said[k] for k, text in WANT.items() if text not in said[k]} == {}
