"""docs/checks/fold-graph: the two readings of model (c)'s graph, and what the pages say about them."""

import json
from pathlib import Path
from types import ModuleType

import numpy as np
import pandas as pd
import pytest

from src.rlog import run_rscript
from tests.test_study_checks import load

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "docs/checks/fold-graph"


@pytest.fixture
def study(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """Import the study's script."""
    return load(monkeypatch, "docs/checks/fold-graph/graph_fits.py")


def test_both_graphs_keep_to_the_training_set_and_only_one_closes_the_holes(study: ModuleType) -> None:
    d = study.data_of("base")
    ids = set(d.loc[d["departamento"] != d["departamento"].iloc[0], "muni_2002"])
    kept, new = study.dropped(ids), study.again(ids)
    for e in (kept, new):
        assert set(e["muni_a"]) | set(e["muni_b"]) <= ids
    pairs = [set(zip(e["muni_a"], e["muni_b"], strict=True)) for e in (kept, new)]
    assert pairs[1] - pairs[0]  # new edges
    everyone = set(pd.read_csv(ROOT / "data/derived/geo_2002.csv")["muni_2002"])
    full = study.study_graph()
    pd.testing.assert_frame_equal(study.again(everyone), full)  # the study's own triangulation


def test_a_lone_municipality_counts_as_losing_all(study: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    line = pd.DataFrame({"muni_a": [1, 2, 3, 4], "muni_b": [2, 3, 4, 5], "km": [1.0] * 4})
    monkeypatch.setattr(study, "study_graph", lambda: line)
    monkeypatch.setattr(study, "again", lambda _: line.iloc[:1])
    got = study.losses({1, 2, 4})  # 1 keeps its neighbour, 2 loses one of two, 4 loses both
    assert (got["lose_all"], got["edges_dropped"]) == (1, 1)
    assert got["lose_any_percent"] == pytest.approx(200 / 3)
    assert got["lose_over_half_percent"] == pytest.approx(100 / 3)


def test_the_gap_map_counts_who_changes_class(study: ModuleType) -> None:
    old = pd.DataFrame({"muni_2002": [1, 2], "departamento": 1, "y": [50, 50], "n": 1000, "pred": 0.02,
                        "lo": 0.01, "hi": 0.03})  # fmt: skip
    new = old.assign(hi=[0.03, 0.08])
    t = study.flags(new, old).set_index(["level", "published", "triangulated_again"])["municipalities"]
    assert (t[90, "mas", "mas"], t[90, "mas", "ninguno"], t.sum()) == (1, 1, 4)


@pytest.mark.parametrize("better", [True, False])
def test_the_lower_criterion_wins_where_the_starts_part(study: ModuleType, tmp_path: Path, better: bool) -> None:
    c = pd.DataFrame({"muni_2002": [1, 2], "departamento": [7, 8], "pred": 0.02, "lo": 0.01, "hi": 0.03})
    row = {"lo": 0.0, "hi": 0.1, "reml": 10.0}
    pd.DataFrame([{"muni_2002": 1, "pred": 0.02} | row]).to_csv(tmp_path / "far_base_7.csv", index=False)
    pd.DataFrame([{"muni_2002": 2, "pred": 0.05} | row]).to_csv(tmp_path / "far_base_8.csv", index=False)
    pd.DataFrame({"reml": [11.0 if better else 9.0]}).to_csv(tmp_path / "usual_base_8.csv", index=False)
    out, found = study.second_start("base", c, tmp_path)
    assert out["pred"].tolist() == [0.02, 0.05 if better else 0.02]
    assert (found["folds_that_part"], found["folds_where_far_start_is_better"]) == (1, int(better))
    assert out["departamento"].tolist() == [7, 8]


@pytest.mark.needs_r
def test_both_starts_reach_one_answer_on_made_up_data(tmp_path: Path) -> None:
    rng = np.random.default_rng(4)
    d = pd.DataFrame({"muni_2002": range(1, 81), "departamento": np.repeat(range(8), 10), "x": rng.normal(size=80)})
    d["n"] = 5000
    effects = rng.normal(0, 0.4, 8)[d["departamento"]] + rng.normal(0, 0.3, 80) + 0.02 * np.arange(80)
    d["y"] = rng.binomial(5000, 1 / (1 + np.exp(4 - 0.5 * d["x"] - effects)))
    d.iloc[:70].to_csv(tmp_path / "tr.csv", index=False)
    d.iloc[70:].to_csv(tmp_path / "te.csv", index=False)
    pd.DataFrame({"muni_a": range(1, 80), "muni_b": range(2, 81), "km": 1}).to_csv(tmp_path / "nb.csv", index=False)
    got = {}
    for start in ("far", "usual"):
        files = [str(tmp_path / f"{n}.csv") for n in ("tr", "te", "nb", start)]
        run_rscript(["Rscript", str(HERE / "second_start.R"), *files, "x", start])
        got[start] = pd.read_csv(tmp_path / f"{start}.csv")
    assert len(got["far"]) == 10
    assert not got["far"].equals(got["usual"])  # another way there
    assert np.allclose(got["far"], got["usual"], atol=0.02)
    study = ["Rscript", str(ROOT / "src/glmm_pred.R"), *files[:3], str(tmp_path / "study.csv"), "x"]
    run_rscript(study)
    assert np.allclose(pd.read_csv(tmp_path / "study.csv")[["eta", "var"]], got["usual"][["eta", "var"]], atol=1e-9)


def test_the_pages_give_both_rows_and_what_depends_on_them() -> None:
    s = pd.read_csv(HERE / "scores.csv")
    again = s["graph"].str.startswith("triangulated")
    assert not s["supera_b"].any()
    assert s.loc[again, "calibrado"].all()
    assert not s.loc[~again, "calibrado"].any()
    known = pd.read_csv(ROOT / "reports/prediccion/puntajes.csv").set_index("modelo").loc["c"]
    assert s.loc[0, ["mae_municipio", "pendiente"]].tolist() == [known["mae_municipio"], known["pendiente"]]
    prediction = (ROOT / "docs/results-prediction.md").read_text(encoding="utf-8")
    page = (HERE / "README.md").read_text(encoding="utf-8")
    for r in s.itertuples():
        gain = f"{r.mejora_vs_b:+.2f} ({r.ic_inf:+.2f} to {r.ic_sup:+.2f})".replace("-", "\u2212")
        assert gain in prediction, gain
        row = f"| {r.mae_municipio:.2f} | {r.mae_hogar:.2f} | {gain.replace('+', '')}"
        assert row in page, row


def test_the_gap_map_pages_count_the_changes() -> None:
    t = pd.read_csv(HERE / "gap_map.csv")
    n = t[t["published"] != t["triangulated_again"]].groupby("level")["municipalities"].sum()
    assert t.groupby("level")["municipalities"].sum().tolist() == [266, 266]
    assert (
        f"**On the gap map, {n[90]} of the 266 development municipalities change class** at the 90% level, and {n[95]}"
        in (HERE / "README.md").read_text(encoding="utf-8")
    )
    assert f"{n[90]} of the 266 development municipalities change class at 90%" in (
        ROOT / "docs/results-part3-municipios.md"
    ).read_text(encoding="utf-8")


def test_the_folds_carry_no_code() -> None:
    f = pd.read_csv(HERE / "folds.csv")
    assert f["fold"].tolist() == list(range(1, 19))
    assert f["lose_any_percent"].is_monotonic_decreasing
    assert f["lose_all"].sum() == 0


def test_the_public_pages_say_both_readings() -> None:
    """The published reading stays the answer; the other is said beside it, with its own main run."""
    again = pd.read_csv(HERE / "scores.csv").query("graph != 'edges dropped (published)'").set_index("run")
    assert again["calibrado"].all()
    assert not again["supera_b"].any()
    main = "{:.2f} points, \u2212{:.2f} to {:.2f}".format(*again.loc["base", ["mejora_vs_b", "ic_inf", "ic_sup"]].abs())
    root = HERE.parents[2]
    for name in ("README.md", "docs/model-card.md", "site/src/map/FigureTables.tsx"):
        text = " ".join((root / name).read_text(encoding="utf-8").split())
        assert "stays the answer" in text
        assert main in text
        assert f"in {len(again)} of {len(again)} runs and still beats" in text
        said = "comes from one fold; over the others together it is slightly worse"  # audit.json, below
        if name.startswith("site/"):  # the same in plain words, with the folds counted
            n = len(pd.read_csv(HERE / "folds.csv"))
            said = f"from one of the {n} rounds, each with one department left out; over the other {n - 1} together"
        assert said in text


@pytest.fixture
def audit(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """Import the script of the cold audit's figures."""
    return load(monkeypatch, "docs/checks/fold-graph/audit.py")


def test_the_slopes_come_back_from_a_fold_or_are_refused(audit: ModuleType) -> None:
    x = np.random.default_rng(1).normal(size=(6, 3))
    x[:, 1] = 2.0  # constant inside the department
    pred = 1 / (1 + np.exp(-(-3 + x @ [0.5, 9.0, -0.2] - 18)))
    got = audit.recovered(x, pred)
    assert np.allclose(got[[0, 2]], [0.5, -0.2])
    assert np.isnan(got[1])
    assert audit.recovered(x[:2], pred[:2]) is None  # too few rows
    with pytest.raises(ValueError, match="straight line"):
        audit.recovered(x, pred * np.array([1, 1.1, 1, 1, 1, 1]))


@pytest.mark.parametrize(("others", "more", "worse"), [(-1.0, True, True), (1.0, False, False)])
def test_one_fold_and_the_others(audit: ModuleType, others: float, more: bool, worse: bool) -> None:
    got = audit.one_fold(pd.Series([3.0, 2.0, others]), pd.Series([1, 1, 2]))
    assert got == {"one_fold_holds_more_than_all": more, "others_are_worse": worse}


def test_the_slope_interval_resamples_departments(audit: ModuleType) -> None:
    c = pd.DataFrame({"departamento": np.repeat(range(6), 5), "muni_2002": range(30), "n": 10**6})
    c["pred"] = np.linspace(0.02, 0.2, 30)
    c["y"] = c["n"] * c["pred"]
    assert audit.slope_interval(c) == pytest.approx((1, 1, 1), abs=1e-3)
    c.loc[c["departamento"] == 5, "y"] /= 2
    slope, low, high = audit.slope_interval(c)
    assert low < slope < high


def test_the_pages_give_the_figures_of_the_cold_audit() -> None:
    a = json.loads((HERE / "audit.json").read_text(encoding="utf-8"))
    page = (HERE / "README.md").read_text(encoding="utf-8")
    prediction = (ROOT / "docs/results-prediction.md").read_text(encoding="utf-8")
    s = pd.read_csv(HERE / "scores.csv")
    new = s[s["graph"].str.startswith("triangulated")].set_index("run")["pendiente"]
    t = pd.read_csv(HERE / "audit_intervals.csv")
    slopes = t[t["figure"].str.startswith("calibration slope")].set_index("run")
    assert slopes["estimate"].to_dict() == new.to_dict()
    slope, low, high = slopes.loc["base", ["estimate", "low", "high"]]
    assert f"main run {slope:.2f}, 95% interval about {low:.2f} to {high:.2f}" in page
    assert "the new slope is loosely known (its interval" in prediction
    assert f"95% interval about {low:.2f} to {high:.2f}" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    points, low, high = t.loc[t["figure"].str.startswith("error"), ["estimate", "low", "high"]].iloc[0]
    assert low < 0 < high  # "can't be told apart"
    said = f"published minus new: {points:.2f} points, 95% interval {low:.2f} to {high:.2f}"
    assert said.replace("-", "\u2212") in page
    assert a["folds"] == {"one_fold_holds_more_than_all": True, "others_are_worse": True}
    for text in (page, prediction):
        assert "holds more than all of the main run's gain in error" in text
    f = a["slope_between_graphs"]
    assert f["folds_recovered"] == f["folds_where_it_is_lower"]
    assert f"in all {f['folds_recovered']} folds where it can be recovered" in page
    e = a["edges_before_the_limit"]
    assert f"counts {e['dropped']} edges" in page
    assert f"a new triangulation has {e['again']}" in page
    assert f"({e['dropped']} edges" in (ROOT / "docs/data-decisions.md").read_text(encoding="utf-8")
    n = a["loss_of_neighbours"]
    low, high = n["held_out_adds_percent"]
    assert f"{n['set_aside_percent']}% of the 266" in page
    assert f"adds {low}% to {high}%" in page
    assert n["set_aside_percent"] > high  # "most of this loss"


def test_no_page_gives_a_figure_for_one_fold() -> None:
    pages = (HERE / "README.md", ROOT / "docs/results-prediction.md", ROOT / "CHANGELOG.md")
    for text in (p.read_text(encoding="utf-8") for p in pages):
        assert "in the fold with the difference" not in text
        assert "nine tenths" not in text
