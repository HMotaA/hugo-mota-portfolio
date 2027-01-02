"""Functions of docs/checks that no test ran, on cases worked out apart from them (planted bugs, round 2)."""

import importlib
import json
import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm
from scipy.special import expit, logit

ROOT = Path(__file__).resolve().parents[1]
Load = Callable[..., list[ModuleType]]
NO_NUMBA = "the study scripts' compiled fitter is installed on the Mac only"


@pytest.fixture
def scripts(monkeypatch: pytest.MonkeyPatch) -> Load:
    """Import scripts of one check by their short names; several checks use the same ones."""
    monkeypatch.chdir(ROOT)
    for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
        monkeypatch.setenv(name, "1")
    # urban-shape/run.py sets this on import; set here, it is undone after the test, and later fits do not write there
    monkeypatch.setenv("R_STDERR_LOG", "")
    monkeypatch.setattr(sys, "path", list(sys.path))

    def load(folder: str, *names: str) -> list[ModuleType]:
        sys.path[:0] = [str(ROOT / "docs/checks" / folder), str(ROOT)]
        for name in names:
            monkeypatch.delitem(sys.modules, name, raising=False)
        return [importlib.import_module(name) for name in names]

    return load


def test_the_spread_within_departments_is_the_one_planted(scripts: Load) -> None:
    """Means far apart between departments do not count; the noise of the counts is taken out."""
    (falsify,) = scripts("municipal-history", "falsify")
    rng = np.random.default_rng(1)
    dept = np.repeat(np.arange(40), 100)
    n = np.full(4000, 20_000)
    k = rng.binomial(n, expit(-3 + 2 * (dept % 2) + rng.normal(0, 0.5, 4000)))
    means, variance = falsify.spread(pd.Series(k), pd.Series(n), pd.Series(dept))
    assert variance == pytest.approx(0.25, abs=0.02)
    assert means[[0, 100]] == pytest.approx([-3, -1], abs=0.2)


def test_the_fold_model_has_the_interval_of_the_study(scripts: Load) -> None:
    """The half-width is 1.645 SDs of the training residuals in log-odds, with n - 1 below the line."""
    (common,) = scripts("municipal-history", "common")
    rng = np.random.default_rng(3)
    t = pd.DataFrame({"x": rng.normal(size=12), "n": 5000})
    t["y"] = rng.binomial(5000, expit(-3 + 0.4 * t["x"] + rng.normal(0, 0.3, 12)))
    got = common.glm(t, t, ["x"])
    x = sm.add_constant(t["x"])
    line = x @ sm.GLM(t[["y"]].assign(no=t["n"] - t["y"]), x, family=sm.families.Binomial()).fit().params
    rest = np.log((t["y"] + 0.5) / (t["n"] - t["y"] + 0.5)) - line
    half = 1.6448536 * np.sqrt(((rest - rest.mean()) ** 2).sum() / 11)
    low, high = (c for c in got.columns if c != "pred")
    assert logit(got["pred"]).to_numpy() == pytest.approx(line.to_numpy(), abs=1e-6)
    assert logit(got[high]).to_numpy() - line.to_numpy() == pytest.approx(half, abs=1e-5)
    assert line.to_numpy() - logit(got[low]).to_numpy() == pytest.approx(half, abs=1e-5)


def test_the_extra_gain_survives_only_over_95_percent_of_the_null(
    scripts: Load, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Null gains of 0 to 199: the 97.5% point is 194.025, so a gain of 192 does not survive and 195 does."""
    (stress,) = scripts("municipal-history", "stress")
    monkeypatch.setattr(stress, "base", lambda version: {"k": None, "y": None, "gain": version})
    monkeypatch.setattr(stress, "rng_for", lambda part, run: run)
    monkeypatch.setattr(stress, "null_world", lambda d, s, run: ("null", run))
    monkeypatch.setattr(stress, "extra", lambda d, k, y: (0.0, d["gain"] if k is None else float(y), 0.0))
    rows = [stress.beside_job((gain, "even", 0.0)) for gain in (192.0, 195.0)]
    assert [r["survives"] for r in rows] == [False, True]
    assert rows[0]["null_extra_lo"] == pytest.approx(4.975)
    assert rows[0]["null_extra_hi"] == pytest.approx(194.025)


def test_the_list_of_fits_keeps_four_decimals(scripts: Load, tmp_path: Path) -> None:
    pytest.importorskip("numba", reason=NO_NUMBA)
    (collect,) = scripts("fit-audit", "collect")
    fit = {"id": "X", "doc": "d", "script": "s", "family": "binomial", "form": "plain", "own": {}}
    fit |= {"gap": 0.0, "gap_to_printed": None, "reml": 10.123456}
    fit |= {"names": ["dep"], "sd_published": [0.123456], "sd_best": [0.123467]}
    (tmp_path / "X.json").write_text(json.dumps(fit), encoding="utf-8")
    (row,) = collect.mixed_rows(tmp_path)
    assert [row[k] for k in ("criterion_published", "sd_published", "sd_checked")] == [10.1235, 0.1235, 0.1235]
    assert row["verdict"] == "ok"


def test_matched_false_finds_are_5_percent(scripts: Load, monkeypatch: pytest.MonkeyPatch) -> None:
    """With the same 200 gains at a true gain of 0 and after, each kind of folds finds 5%: 10 of 200."""
    pytest.importorskip("numba", reason=NO_NUMBA)
    (tables,) = scripts("design-power", "tables")
    monkeypatch.setattr(tables, "load", lambda work, name: [{m: [float(i)] for m in tables.FIVE} for i in range(200)])
    t = tables.matched(Path())
    assert set(t["department"]) == set(t["random"]) == {5.0}
    assert set(t["difference"]) == {0.0}


@pytest.mark.slow
def test_the_plant_of_one_department_gives_the_published_figures(scripts: Load) -> None:
    (plant,) = scripts("part3-lean", "plant")
    written = json.loads((ROOT / "docs/checks/part3-lean/plant.json").read_text(encoding="utf-8"))
    assert plant.judged("one") == written["one_department"]


def test_the_urban_shape_coefficients_are_the_published_effects(scripts: Load, tmp_path: Path) -> None:
    """The table gives effects, the audit refits coefficients: an effect is a coefficient times the test's factor."""
    pytest.importorskip("numba", reason=NO_NUMBA)
    table = pd.read_csv(ROOT / "docs/checks/urban-shape/results.csv").set_index("test")
    (jobs,) = scripts("fit-audit", "jobs")
    shape, _ = scripts("urban-shape", "shape_lib", "run")
    knots = np.quantile(shape.load_inputs()["share"], [0.1, 0.5, 0.9])
    factor = {"A1_urban_curve": shape.mid_gap(knots)}
    found = {j.id: j for j in jobs.shape_jobs(tmp_path)}
    for test in ("A1_urban_curve", "A2_rural_town_km50"):
        for name, col in ((f"US-{test}", "estimate"), (f"US-map-{test}", "spatial_estimate")):
            (coefficient,) = found[name].published.values()
            assert coefficient * factor.get(test, 1.0) == pytest.approx(table.loc[test, col]), name


def test_the_change_of_a_fold_counts_moves_up_and_down(
    scripts: Load, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Predictions moved by 0.1 points, up in one municipality and down in the next, are 0.1 apart and not 0."""
    (audit,) = scripts("fold-graph", "audit")
    graph = audit.gf
    seen: list[pd.Series] = []
    moved = graph.published_c()
    moved["pred"] += 0.001 * (-1.0) ** np.arange(len(moved))
    for run in graph.RUNS:
        for dept in moved["departamento"].unique():
            (tmp_path / f"{run}_{dept}.csv").write_text("a\n1\n", encoding="utf-8")
            (tmp_path / f"far_{run}_{dept}.csv").write_text("a\n1\n", encoding="utf-8")
    monkeypatch.setattr(graph, "second_start", lambda run, c, work: (moved, {}))
    monkeypatch.setattr(graph, "HERE", tmp_path)
    monkeypatch.setattr(audit, "slopes_fall", lambda old, new: {})
    monkeypatch.setattr(audit, "slope_interval", lambda c: (0.0, 0.0, 0.0))
    monkeypatch.setattr(audit, "loss", lambda dev, shift: seen.append(shift) or {})
    audit.main(tmp_path)
    assert seen[0].to_numpy() == pytest.approx(np.full(18, 0.1))
