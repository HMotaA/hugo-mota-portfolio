"""A fitter's own report of success is checked (M9): convergence, collapsed variances, missing rows and values."""

import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm
from scipy.special import expit

from src import part2, part4_final, part4_folds, part4_outputs, part4_score, predict_base, predict_glmm, spatial
from src.fits import binomial_glm, finite
from src.predict_base import INPUTS
from src.rlog import run_rscript
from src.themes import load_config

ROOT = Path(__file__).resolve().parents[1]
GEO = pd.read_csv(ROOT / "data/derived/geo_2002.csv")
DEV = pd.read_csv(ROOT / "data/derived/dataset_dev.csv")
CFG = load_config(ROOT / "config/themes.json")


@pytest.fixture
def stopped_early(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every GLM stops at its first iteration, as a search that hits its limit does; statsmodels prints nothing."""
    real = sm.GLM.fit
    monkeypatch.setattr(sm.GLM, "fit", lambda self, **kw: real(self, **{**kw, "maxiter": 1}))


def _counts(n: int = 60) -> pd.DataFrame:
    rng = np.random.default_rng(3)
    x = rng.normal(0, 1, n)
    return pd.DataFrame({"x": x, "py": 5000.0, "ev": rng.binomial(5000, expit(-4 + x)).astype(float)})


def test_binomial_glm_is_the_statsmodels_fit() -> None:
    d = _counts()
    x = sm.add_constant(d["x"].to_numpy())
    want = sm.GLM(np.column_stack([d["ev"], d["py"] - d["ev"]]), x, family=sm.families.Binomial()).fit().params
    assert np.array_equal(binomial_glm(d["ev"].to_numpy(), d["py"].to_numpy(), x), want)


@pytest.mark.usefixtures("stopped_early")
def test_every_glm_stops_the_run_when_it_did_not_converge(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    d = _counts()
    p = expit(-4 + d["x"].to_numpy())
    said = "did not converge"
    with pytest.raises(RuntimeError, match=said):
        part4_score.scores(p, d["py"].to_numpy(), d["ev"].to_numpy())
    tr, te = predict_base.fold_frames(DEV, GEO, CFG, 9)
    with pytest.raises(RuntimeError, match=said):
        predict_base.model_b(tr, te)
    d.assign(mlp=p).to_parquet(tmp_path / "fold_00.parquet")
    with pytest.raises(RuntimeError, match=said):
        part4_final.pooled_map("mlp", tmp_path)
    cells = d.assign(dep=np.arange(len(d)) % 6)
    monkeypatch.setattr(part4_folds, "fit_predict", lambda name, fit, hold, *a: (expit(-4 + hold["x"].to_numpy()), []))
    with pytest.raises(RuntimeError, match=said):
        part4_folds.inner_map("mlp", cells, ["x"], 0, tmp_path)


def test_finite_counts_rows_and_missing_values() -> None:
    good = np.array([1.0, 2.0])
    assert finite(good, 2, "x") is good
    with pytest.raises(RuntimeError, match="x: 2 values for 3 rows"):
        finite(good, 3, "x")
    for bad in (np.nan, np.inf):
        with pytest.raises(RuntimeError, match="x: 1 of 2 values"):
            finite(np.array([1.0, bad]), 2, "x")


@pytest.mark.parametrize("text", ["p\n0.1\nNA\n", "p\n0.1\n"], ids=["unseen level", "lost row"])
def test_logistic_predictions_must_cover_every_cell(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, text: str) -> None:
    """R predicts NA for a level the training cells did not have, and still reports convergence."""

    def fake(cmd: list[str]) -> None:
        Path(cmd[4]).write_text(text, encoding="utf-8")
        Path(cmd[5]).write_text(json.dumps({"convergio": True}), encoding="utf-8")

    monkeypatch.setattr(part4_folds, "run_rscript", fake)
    with pytest.raises(RuntimeError, match="logistic predictions"):
        part4_folds.fit_predict("logistica", _counts(3), _counts(2), ["x"], tmp_path)


def _writes(monkeypatch: pytest.MonkeyPatch, module: object, out_at: int, table: pd.DataFrame) -> None:
    """Replace R in a module with a stand-in that writes `table` as its output file."""
    monkeypatch.setattr(module, "run_rscript", lambda cmd: table.to_csv(cmd[out_at], index=False))


def test_a_missing_number_from_r_stops_the_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    nan = float("nan")
    frame = part2.model_frame(DEV, GEO, CFG)
    spec = [("Urban", ["Urban__urbana", "m_Urban__urbana"])]
    one = pd.DataFrame({"modelo": "Urban", "termino": spec[0][1], "estimado": [1.0, nan], "ee": 1.0})
    for table in (one, one.iloc[:1]):
        _writes(monkeypatch, part2, 4, table)
        with pytest.raises(RuntimeError, match="model estimates"):
            part2.fit(frame, spec, Path("x.R"), "gam")
        _writes(monkeypatch, spatial, 5, table)
        with pytest.raises(RuntimeError, match="model estimates"):
            spatial.run_r(Path("x.R"), "sens", frame, Path("nb.csv"), spec[0][1], "Urban")
    _writes(monkeypatch, spatial, 5, pd.DataFrame({"muni_2002": frame["muni_2002"][1:], "re": 0.1}))
    with pytest.raises(RuntimeError, match="municipality effects"):
        spatial.run_r(Path("x.R"), "re", frame, Path("nb.csv"), spec[0][1])
    tr, te = predict_base.fold_frames(DEV, GEO, CFG, 9)
    _writes(monkeypatch, predict_glmm, 5, pd.DataFrame({"eta": 1.0, "var": [nan] * len(te)}))
    with pytest.raises(RuntimeError, match="model c predictions"):
        predict_glmm.model_c(tr, te, Path("x.R"), Path("nb.csv"))

    def coef(cmd: list[str]) -> None:
        pd.DataFrame({"termino": ["a"], "estimado": [1.0], "ee": [nan]}).to_csv(cmd[3], index=False)
        Path(cmd[4]).write_text(json.dumps({"convergio": True}), encoding="utf-8")

    monkeypatch.setattr(part4_outputs, "run_rscript", coef)
    with pytest.raises(RuntimeError, match="coefficients"):
        part4_outputs.coefficients(frame, ["x"], tmp_path)


def test_a_municipality_without_distances_is_not_dropped_in_silence() -> None:
    """R leaves a row with a missing input out of the fit without a word."""
    short = GEO[GEO["muni_2002"] != DEV["muni_2002"].iloc[0]]
    for build in (lambda: part2.model_frame(DEV, short, CFG), lambda: predict_base.fold_frames(DEV, short, CFG, 9)):
        with pytest.raises(ValueError, match="dist_capital_km"):
            build()


def _multilevel(sd_dep: float) -> pd.DataFrame:
    """Return 18 departments of 15 municipalities with a known department SD and a municipality SD of 0.5."""
    rng = np.random.default_rng(1)
    dep = np.repeat(np.arange(1, 19), 15)
    x = rng.normal(0, 1, len(dep))
    eta = -3 + 0.2 * x + rng.normal(0, sd_dep, 18)[dep - 1] + rng.normal(0, 0.5, len(dep))
    return pd.DataFrame(
        {
            "muni_2002": np.arange(len(dep)) + 100,
            "departamento": dep,
            "x": x,
            "n": 500,
            "y": rng.binomial(500, expit(eta)),
        }
    )


@pytest.mark.needs_r
@pytest.mark.parametrize("engine", ["gam", "bam"])
def test_r_says_when_a_variance_collapsed(monkeypatch: pytest.MonkeyPatch, engine: str) -> None:
    """The fault of docs/checks/part4-variance/: a department SD of 0 from a fit that reports convergence."""
    monkeypatch.delenv("R_STDERR_LOG", raising=False)
    with pytest.warns(RuntimeWarning, match=r"planted: random-effect SD near 0.*s\(departamento\) = 0\.0"):
        out = part2.fit(_multilevel(0.0), [("planted", ["x"])], ROOT / "src/glmm.R", engine)
    assert out["sd_dep"].iloc[0] < 0.05
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        out = part2.fit(_multilevel(0.6), [("clean", ["x"])], ROOT / "src/glmm.R", engine)
    assert out["sd_dep"].iloc[0] == pytest.approx(0.6, abs=0.2)


@pytest.mark.needs_r
def test_r_says_when_a_search_stopped_early(monkeypatch: pytest.MonkeyPatch) -> None:
    """A model cut off at its first iteration is reported; the same model run to the end is not."""
    monkeypatch.delenv("R_STDERR_LOG", raising=False)
    code = """suppressMessages(library(mgcv)); source("%s"); set.seed(1); x <- rnorm(90); g <- factor(rep(1:9, 10))
    y <- rpois(90, exp(1 + x + rnorm(9)[g]))
    fit <- gam(y ~ x + s(g, bs = "re"), family = poisson, method = "REML"); check_fit(fit, "clean")
    fit$converged <- FALSE; check_fit(fit, "cut")
    fit$converged <- TRUE; fit$outer.info$conv <- "iteration limit reached"; check_fit(fit, "outer")"""
    with pytest.warns(RuntimeWarning) as seen:
        run_rscript(["Rscript", "-e", code % (ROOT / "src/fit_check.R")])
    text = str(seen[0].message)
    assert "cut: fit did not converge (iterations)" in text
    assert "outer: fit did not converge (smoothing)" in text
    assert "clean" not in text


@pytest.mark.needs_r
def test_part4_logistic_reports_its_variances(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Both Part 4 scripts look at their variances after the fit; here no municipality differs from its department."""
    monkeypatch.delenv("R_STDERR_LOG", raising=False)
    rng = np.random.default_rng(1)
    rows = []
    for dep, effect in enumerate(rng.normal(0, 0.6, 12)):
        for m in range(3):
            x = dict(zip(INPUTS, rng.normal(0, 1, len(INPUTS)), strict=True))
            rows += [
                {
                    "dep": dep,
                    "muni_2002": dep * 100 + m,
                    "sex": s,
                    **x,
                    "py": 9000,
                    "ev": rng.binomial(9000, expit(effect - 3)),
                }
                for s in (1, 2)
            ]
    f = pd.DataFrame(rows)
    with pytest.warns(RuntimeWarning, match=r"part 4 logistic: random-effect SD near 0.*s\(muni_2002\)"):
        p, _ = part4_folds.fit_predict("logistica", f, f, ["sex"], tmp_path)
    assert len(p) == len(f)
    with pytest.warns(RuntimeWarning, match=r"part 4 logistic: random-effect SD near 0.*s\(muni_2002\)"):
        part4_outputs.coefficients(f, ["sex"], tmp_path / "c")
