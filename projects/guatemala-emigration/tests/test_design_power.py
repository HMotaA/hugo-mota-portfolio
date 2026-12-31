"""Could the design have found a gain (docs/checks/design-power): known answers, checks that can fail, and the page."""

import hashlib
import importlib
import re
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, ConstantKernel, WhiteKernel

from src import compare as study_compare
from src import predict_base as pb

ROOT = Path(__file__).parents[1]
HERE = ROOT / "docs/checks/design-power"
OURS = ("power_world", "power_models", "run", "tables", "matched", "shape")
NO_NUMBA = "the check's compiled fitters need numba, which is installed on the Mac only"


@pytest.fixture
def ours(monkeypatch: pytest.MonkeyPatch) -> Iterator[Any]:
    """Import the check's modules by their short names, and leave no trace of them."""
    monkeypatch.chdir(ROOT)
    for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
        monkeypatch.setenv(name, "1")
    before = list(sys.path)
    sys.path.insert(0, str(HERE))
    kept = {n: sys.modules.pop(n) for n in OURS if n in sys.modules}
    yield importlib.import_module
    for n in OURS:
        sys.modules.pop(n, None)
    sys.modules.update(kept)
    sys.path[:] = before


@pytest.fixture
def data(ours: Any) -> dict[str, Any]:
    """Return one simulated dataset with a true gain of 1 point."""
    pytest.importorskip("numba", reason=NO_NUMBA)
    pw = ours("power_world")
    c = pw.settings()
    made: dict[str, Any] = pw.make(np.random.default_rng(4), c, pw.signal_for(c, 1.0))
    return made


def table(name: str) -> pd.DataFrame:
    return pd.read_csv(HERE / f"{name}.csv")


def words(path: str) -> str:
    return " ".join((ROOT / path).read_text(encoding="utf-8").replace("**", "").split())


def test_a_signal_is_worth_the_gain_it_was_made_for(ours: Any) -> None:
    pw = ours("power_world")
    c = pw.settings()
    assert pw.true_gain(c, 0.0) == 0
    for form in ("linear", "step", "product"):
        assert pw.true_gain(c, pw.signal_for(c, 0.5, form), form) == pytest.approx(0.5, abs=1e-6)
    with pytest.raises(ValueError, match="cannot be reached"):
        pw.signal_for(c, 2.0, "product")


def test_the_signal_leaves_the_outcome_as_spread_as_before(ours: Any) -> None:
    pw = ours("power_world")
    c = pw.settings()
    spreads = []
    for gain in (0.0, 1.5):
        d = pw.make(np.random.default_rng(2), c, pw.signal_for(c, gain), departments=3000)
        spreads.append(np.log((d["y"] + 0.5) / (d["n"] - d["y"] + 0.5)).std())
    assert spreads[0] == pytest.approx(spreads[1], rel=0.02)
    with pytest.raises(ValueError, match="larger than the spread"):
        pw.make(np.random.default_rng(2), c, 1.0, ratio_mult=50)


def test_a_and_b_are_the_studys(ours: Any, data: dict[str, Any]) -> None:
    pm = ours("power_models")
    f = pd.DataFrame({pb.EARLIER: data["z"], "y": data["y"], "n": data["n"]})
    got = pm.predict(data, data["dep"], ["a", "b"], np.random.default_rng(0))
    for g in (0, 7):
        te = data["dep"] == g
        assert got["a"][te] == pytest.approx(pb.model_a(f[~te], f[te])["pred"].to_numpy(), abs=1e-9)
        assert got["b"][te] == pytest.approx(pb.model_b(f[~te], f[te])["pred"].to_numpy(), abs=1e-9)


def test_the_multilevel_fit_maximises_the_reml_written_out_in_full(ours: Any, data: dict[str, Any]) -> None:
    pm = ours("power_models")
    y, a = pm.logits(data)
    x = np.c_[np.ones(len(y)), data["z"], data["X"]]
    places = [np.flatnonzero(data["dep"] == g) for g in range(data["D"])]
    best = (np.inf, np.empty(0))
    for sigma in pm.SIGMAS:
        for tau in pm.TAUS:
            blocks = [np.diag(a[i] + sigma**2) + tau**2 for i in places]  # departments are independent
            inverse = [np.linalg.inv(v) for v in blocks]
            info = sum(x[i].T @ q @ x[i] for i, q in zip(places, inverse, strict=True))
            coef = np.linalg.solve(info, sum(x[i].T @ q @ y[i] for i, q in zip(places, inverse, strict=True)))
            r = y - x @ coef
            score = np.linalg.slogdet(info)[1] + sum(np.linalg.slogdet(v)[1] for v in blocks)
            score += sum(r[i] @ q @ r[i] for i, q in zip(places, inverse, strict=True))
            if score < best[0]:
                best = (score, coef)
    got = pm.reml(x, y, a, data["dep"], data["D"], np.ones(len(y), bool), pm.SIGMAS, pm.TAUS)[0]
    assert got == pytest.approx(best[1], abs=1e-7)


@pytest.mark.parametrize("depth", [2, 3])
def test_the_trees_are_scikit_learns(ours: Any, data: dict[str, Any], depth: int) -> None:
    pm = ours("power_models")
    x, k, n = np.c_[data["X"], data["z"]], data["y"].astype(float), data["n"].astype(float)
    theirs = GradientBoostingClassifier(
        learning_rate=0.05, max_depth=depth, n_estimators=50, min_samples_leaf=40, random_state=0
    ).fit(np.vstack([x, x]), np.r_[np.ones(len(x)), np.zeros(len(x))], sample_weight=np.r_[k, n - k])
    f = np.full(len(k), np.log(k.sum() / (n - k).sum()))
    xt = np.ascontiguousarray(x.T)
    pm.boost(xt, np.argsort(xt, axis=1, kind="stable"), k, n, np.ones(len(k), bool), f, 50, depth)
    assert 1 / (1 + np.exp(-f)) == pytest.approx(theirs.predict_proba(x)[:, 1], abs=1e-9)


def test_the_gaussian_process_has_scikit_learns_likelihood_and_the_right_slope(ours: Any, data: dict[str, Any]) -> None:
    pm = ours("power_models")
    y, noise = pm.logits(data)
    x, y = data["X"], (y - y.mean()) / y.std()
    th = np.r_[0.3, np.linspace(0.2, 1.5, 11), np.log(0.2)]
    kernel = ConstantKernel(np.exp(0.3)) * RBF(np.exp(th[1:12])) + WhiteKernel(0.2)
    gp = GaussianProcessRegressor(kernel, alpha=noise + 1e-10, optimizer=None).fit(x, y)
    loss, slope = pm.gp_loss(th, x, y, noise)
    assert loss == pytest.approx(-gp.log_marginal_likelihood_value_, abs=1e-6)
    for j in (0, 4, 12):
        step = np.zeros(13)
        step[j] = 1e-5
        up, down = pm.gp_loss(th + step, x, y, noise)[0], pm.gp_loss(th - step, x, y, noise)[0]
        assert slope[j] == pytest.approx((up - down) / 2e-5, abs=1e-4)
    assert pm.gp_mean(th, x, y, noise, x[:5]) == pytest.approx(gp.predict(x[:5]), abs=1e-7)


def test_the_bar_is_the_studys_and_can_say_no(ours: Any, data: dict[str, Any]) -> None:
    pm = ours("power_models")
    assert (pm.BAR, pm.RESAMPLES) == (study_compare.THRESHOLD, study_compare.N_BOOT)
    got = pm.compare(
        data, {"b": data["known_z"], "knows": data["known_all"], "same": data["known_z"]}, np.random.default_rng(1)
    )
    assert pm.passes(got["knows"])
    assert got["same"] == [0, 0, 0]
    assert not pm.passes(got["same"])
    assert not pm.passes([0.6, -0.01, 1.2])
    assert not pm.passes([0.49, 0.2, 0.8])


def test_differing_weights_and_alike_neighbours_keep_the_spread_and_do_what_they_say(ours: Any) -> None:
    pw = ours("power_world")
    c = pw.settings()
    signal = pw.signal_for(c, 0.5)
    slopes, spreads = {}, {}
    for name, more in (("first", {}), ("vary", {"vary": 0.235}), ("alike", {"alike": 0.6})):
        d = pw.make(np.random.default_rng(3), c, signal, departments=3000, **more)
        miss = np.log((d["y"] + 0.5) / (d["n"] - d["y"] + 0.5)) - np.log(d["known_all"] / (1 - d["known_all"]))
        spreads[name] = miss.std()
        first = np.searchsorted(d["dep"], np.arange(3000))
        near, far = [], []
        for i in first[np.bincount(d["dep"]) >= 6]:
            part = miss[i : i + 6]
            near.append((part[0] - part[1]) ** 2)
            far.append((part[0] - part[5]) ** 2)
        slopes[name] = np.mean(near) / np.mean(far)
    assert spreads["vary"] == pytest.approx(spreads["first"], rel=0.03)
    assert spreads["alike"] == pytest.approx(spreads["first"], rel=0.03)
    assert slopes["first"] == pytest.approx(1, abs=0.12)
    assert slopes["alike"] < 0.75


def test_a_condition_works_differently_by_department_only_when_told_to(ours: Any) -> None:
    pw = ours("power_world")
    c = pw.settings()
    found = {}
    for vary in (0.0, 0.3):
        d = pw.make(np.random.default_rng(5), c, 0.0, departments=400, times=10, vary=vary)
        miss = np.log((d["y"] + 0.5) / (d["n"] - d["y"] + 0.5))
        slopes = [np.polyfit(d["X"][d["dep"] == g, 0], miss[d["dep"] == g], 1)[0] for g in range(400)]
        found[vary] = np.std(slopes)
    assert found[0.3] > 2 * found[0.0]


def test_a_repeat_that_differs_is_seen(ours: Any) -> None:
    pytest.importorskip("numba", reason=NO_NUMBA)
    gap = ours("run").largest_gap
    record = {"i": 3, "c": [0.1, -0.2, 0.4], "sd": {"c": 1.5}}
    assert gap(record, {"i": 3, "c": [0.1, -0.2, 0.4], "sd": {"c": 1.5}}) == 0
    assert gap(record, {"i": 3, "c": [0.1, -0.2, 0.4], "sd": {"c": 1.6}}) == pytest.approx(0.1)
    with pytest.raises(ValueError, match="same models"):
        gap(record, {"i": 3, "c": [0.1, -0.2, 0.4]})


def test_matching_changes_the_width_and_never_the_average_gain(ours: Any) -> None:
    pytest.importorskip("numba", reason=NO_NUMBA)
    matched = ours("matched")
    middle = np.random.default_rng(0).normal(0.4, 0.3, (500, 1))
    v = middle + np.array([[0.0, -0.4, 0.5]])
    wide = matched.stretch(v, 2.0)
    assert np.median(wide[:, 2] - wide[:, 1]) == pytest.approx(1.8)
    assert wide[:, 0].mean() == pytest.approx(v[:, 0].mean())
    assert np.std(wide[:, 0]) == pytest.approx(2 * np.std(v[:, 0]))
    assert matched.stretch(v, 1.0) == pytest.approx(v)
    assert matched.hits(np.array([[0.6, 0.1, 1], [0.6, -0.1, 1], [0.4, 0.1, 1]])).tolist() == [True, False, False]


def test_the_smallest_design_is_read_between_grid_points_and_can_be_missing(ours: Any) -> None:
    pytest.importorskip("numba", reason=NO_NUMBA)
    grid = {"change": "today", "true_gain": 0.5, "departments": [18, 22, 40]}
    t = pd.concat(
        [pd.DataFrame(grid | {"target": k, "above_zero": v}) for k, v in (("x", [50, 70, 90]), ("y", [9, 8, 79]))]
    )
    got = ours("matched").smallest(t).set_index("target")["departments_needed"]
    assert got["x"] == pytest.approx(31)
    assert np.isnan(got["y"])


def test_the_studys_widths_are_the_published_ones(ours: Any) -> None:
    pytest.importorskip("numba", reason=NO_NUMBA)
    matched = ours("matched")
    real = matched.study()
    assert real["width"].round(2).to_dict() == {"a": 1.13, "c": 1.37, "d": 1.37, "e": 1.27, "el": 0.85}
    assert matched.history_width() == pytest.approx(0.59)


def test_the_quick_look_finds_the_planted_gains(ours: Any) -> None:
    pytest.importorskip("numba", reason=NO_NUMBA)
    rows = ours("run").quick(12)
    assert [g for g, _, _ in rows] == [0, 0.5, 1, 2]
    assert rows[0][1] == 0
    assert rows[3][1] == pytest.approx(2, abs=0.6)
    assert rows[0][2] < rows[3][2]


def test_a_cell_that_is_not_complete_writes_no_table(ours: Any, tmp_path: Path) -> None:
    pytest.importorskip("numba", reason=NO_NUMBA)
    tables = ours("tables")
    (tmp_path / "power__today__18__0.jsonl").write_text('{"i": 0}\n', encoding="utf-8")
    with pytest.raises(SystemExit, match="1 of 400"):
        tables.load(tmp_path, "power|today|18|0")
    with pytest.raises(FileNotFoundError):
        tables.load(tmp_path, "power|today|18|1")


def test_the_rule_is_the_text_that_was_hashed_and_the_page_says_what_that_is_worth() -> None:
    rule = (HERE / "RULE.md").read_text(encoding="utf-8")
    parts = [rule[: rule.index(f"\n## Amendment {k}")] for k in (1, 2, 3, 4)]
    got = [hashlib.sha256(p.encode()).hexdigest()[:8] for p in parts]
    page = words("docs/checks/design-power/README.md")
    assert got == ["1bf38a1f", "6fcde2a8", "31723014", "ca8a1044"]
    assert all(f"`{h}`" in page for h in got)
    assert "were not committed to git before the results" in page
    assert "nobody outside can verify that order, and no commit here proves it" in page


def test_the_superseded_figures_are_kept_and_marked() -> None:
    raw = (
        (HERE / "README.md").read_text(encoding="utf-8").replace("**", "").split("## Superseded: the first version")[1]
    )
    assert "Kept for the record; do not quote." in raw
    p = table("power").set_index(["world", "model", "true_gain"])
    for g in (0, 0.25, 0.5, 1, 1.5, 2):
        assert (
            "{:.1f} ({:.1f} to {:.1f})".format(*p.loc[("today", "any", g), ["passes", "passes_low", "passes_high"]])
            in raw
        )
    d = table("designs").set_index(["change", "true_gain", "departments"])["above_zero"]
    assert f"{d['today, repeated', 0.5, 38]:.1f}% at 38, {d['today, repeated', 0.5, 40]:.1f}% at 40" in raw
    f = table("folds").set_index(["true_gain", "model", "folds"])["passes"]
    assert f"{f[0, 'any', 'random']:.1f}%, against {f[0, 'any', 'department']:.1f}%" in raw
    for world, name in (
        ("step", "step"),
        ("department share times 1.5", "department share times 1.5"),
        ("no size pattern", "no size pattern"),
    ):
        assert f"{name} {p.loc[(world, 'any', 1), 'passes']:.0f}%" in raw


def test_the_checks_against_other_code_are_on_the_page() -> None:
    page = words("docs/checks/design-power/README.md")
    c = table("same_code").query("datasets == 24").set_index("model")
    for name, end in (("e", " and"), ("el", " less")):
        assert f"{-c.loc[name, 'difference']:.2f} ± {c.loc[name, 'difference_se']:.2f}{end}" in page
    again = table("again").set_index("part")
    assert (again["cells"].sum(), again["datasets"].sum()) == (196, 392)
    assert again["largest_difference"].max() < 1e-9


def test_the_choice_inside_the_factor_is_on_the_page() -> None:
    """One factor for every true gain changes the answer at 1 point, so the Verdict has to say it."""
    raw = (HERE / "README.md").read_text(encoding="utf-8").replace("**", "")
    t = table("factor_source")
    t["factor_from"] = t["factor_from"].astype(str)
    v = t.set_index(["factor_from", "target", "true_gain"])
    for source, label in (("each cell", "each cell (the rule)"), ("0.5", "the 0.5 cell"), ("0", "the 0 cell")):
        cells = [f"{v.loc[(source, 'published', g), 'passes']:.1f}" for g in (0, 0.5, 1, 1.5)]
        cells.append(f"{v.loc[(source, 'high', 1), 'passes']:.0f} to {v.loc[(source, 'low', 1), 'passes']:.0f}")
        cells.append(f"{v.loc[(source, 'published', 1), 'departments_needed']:.0f}")
        line = next(x for x in raw.splitlines() if x.startswith(f"| {label} |"))
        got = [float(x) for x in re.findall(r"[\d.]+", line.split("|", 2)[2])]
        assert got == pytest.approx([float(x) for c in cells for x in c.split(" to ")], abs=0.051)
    p = (
        table("matched_power")
        .query("world == 'closer' and model == 'any'")
        .set_index(["target", "true_gain"])["passes"]
    )
    assert all(
        v.loc[("each cell", k, g), "passes"] == p[k, g] for k in ("low", "published", "high") for g in (0, 0.5, 1, 2)
    )
    verdict = raw[raw.index("## Verdict") : raw.index("## 1. ")]
    assert "Brackets are not 95% intervals." in verdict
    assert "1 point would be reported in 57%, not 80% (computed after, section 2)" in verdict


def test_the_second_programs_figures_are_on_the_page() -> None:
    raw = (HERE / "README.md").read_text(encoding="utf-8").replace("**", "")
    t = table("replica/results").query("model == 'any of 5' and interval_by == 'department'")
    t = t.set_index(["signal", "true_gain", "world"])
    columns = ["passes", "passes_low", "passes_high"]
    rows = [("line", 0, "0"), ("line", 0.5, "0.5"), ("line", 1, "1"), ("line", 1.5, "1.5")]
    for signal, g, label in [*rows, ("prod", 1, "1, only in combination"), ("rand", 0, "0, random folds")]:
        cells = ["{:.1f} ({:.1f} to {:.1f})".format(*t.loc[(signal, g, w), columns]) for w in "AB"]
        assert f"| {label} | {cells[0]} | {cells[1]} |" in raw
    for w in "AB":
        assert 25 < t.loc[("line", 0.5, w), "passes"] < 45  # "roughly 3 to 4 of 10"
        assert 25 < t.loc[("prod", 1, w), "passes"] < 45  # the upper end of "1 to 4 of 10"
    assert "What it did not test: the width factor, the closer worlds, more departments" in raw
    assert "No second program has repeated this." in raw[: raw.index("## 1. ")]


def test_the_second_programs_folder_is_small_and_names_no_home_folder() -> None:
    files = [f for f in (HERE / "replica").iterdir() if f.is_file()]
    assert len(files) > 20
    for f in files:
        assert f.stat().st_size <= 200_000, f.name
        assert not re.search(r"/Users/|gtm-work|~/", f.read_text(encoding="utf-8")), f.name


def test_the_verdict_gives_the_range_first_and_the_wide_one_beside_it() -> None:
    raw = (HERE / "README.md").read_text(encoding="utf-8").replace("**", "")
    p = table("matched_power").query("model == 'any'").set_index(["world", "true_gain", "target"])["passes"]
    wide = ["wide_low", "low", "published", "high", "wide_high"]
    for g, label in ((1.5, "1.5 points"), (1, "1 point"), (0.5, "0.5 points"), (0, "no gain")):
        line = next(x for x in raw.splitlines() if x.startswith(f"   - {label}: "))
        got = [float(x) for x in re.findall(r"([\d.]+)%", line.split("a second program")[0])]
        v, half = p["closer", g], p["closer", g][["low", "published", "high"]]
        assert got == pytest.approx([half.min(), half.max(), v["published"], v[wide].min(), v[wide].max()], abs=0.51)
    f = (
        table("matched_folds")
        .query("true_gain == 0 and target == 'published' and folds == 'random'")
        .set_index("model")
    )
    assert (
        "(e) {:.1f}%, (e-linear) {:.1f}%, (d) {:.1f}%, (c) {:.1f}%".format(*f["passes"][["e", "el", "d", "c"]]) in raw
    )


def test_the_page_makes_the_comparison_that_the_rule_promised() -> None:
    """The first version left it out, and it failed."""
    assert "SD of the estimated gain (published 0.22 to 0.37)" in words("docs/checks/design-power/RULE.md")
    page = (HERE / "README.md").read_text(encoding="utf-8").replace("**", "")
    w = table("widths").set_index(["world", "model", "true_gain"])
    names = {
        "a": "(a) national mean",
        "c": "(c) multilevel",
        "d": "(d) boosting",
        "e": "(e) Gaussian process",
        "el": "(e-linear)",
    }
    for m, name in names.items():

        def three(world: str, column: str, m: str = m) -> str:
            return " / ".join(f"{w.loc[(world, m, g), column]:.2f}" for g in (0, 0.5, 1))

        real = w.loc[("closer", m, 0)]
        cells = [name, f"{real['study_width']:.2f}", three("first", "width"), three("closer", "width")]
        cells += [f"{real['study_sd']:.2f}", three("closer", "sd")]
        assert f"| {' | '.join(cells)} |" in page
    both = w.loc["closer"].reset_index()
    assert both[(both["model"] == "c") & (both["matches"].astype(str) == "True")]["true_gain"].tolist() == [1, 1.5]
    assert both[(both["model"] == "d") & (both["matches"].astype(str) == "True")]["true_gain"].tolist() == [2]
    fits = {
        m: both[(both["model"] == m) & (both["matches"].astype(str) == "True")]["true_gain"].tolist() for m in names
    }
    assert fits["a"] == [0, 0.25, 0.5, 1, 1.5]
    assert fits["e"] == [0, 0.25, 0.5]
    assert fits["el"] == [0]
    ratio = both["sd_once_matched"] / both["study_sd"] - 1
    assert ratio[both["model"] != "d"].abs().max() < 0.125
    assert ratio[both["model"] == "d"].between(0.175, 0.245).all()
    s = table("shape").set_index(["world", "true_gain"])
    study = table("shape").iloc[0]
    assert (round(study["move"], 2), round(study["carries_over"], 2)) == (0.71, 0.47)
    for world, label in (("first", "First worlds"), ("closer", "Closer worlds"), ("strong", "Strong version")):
        cells = [" / ".join(f"{s.loc[(world, g), k]:.2f}" for g in (0, 0.5, 1)) for k in ("move", "carries_over")]
        assert f"| {label} | {cells[0]} | {cells[1]} |" in page
    zero = s.loc[("strong", 0)]
    assert all(zero[f"{k}_p10"] < study[k] < zero[f"{k}_p90"] for k in ("move", "carries_over"))


def test_the_page_holds_the_matched_tables() -> None:
    raw = (HERE / "README.md").read_text(encoding="utf-8").replace("**", "").split("## Superseded")[0]
    p = table("matched_power").query("model == 'any'").set_index(["world", "true_gain", "target"])["passes"]
    rows = [("closer", g, f"{g:g}") for g in (0, 0.25, 0.5, 1, 1.5, 2)]
    rows += [("closer, combination", g, f"{g:g}, only in combination") for g in (0.5, 1, 1.5)]
    part = raw[raw.index("## 2. ") : raw.index("## 3. ")]
    for world, g, label in rows:
        line = next(x for x in part.splitlines() if x.startswith(f"| {label} | "))
        v = p[world, g]
        middle, wide = (
            [v[k] for k in ks]
            for ks in (("low", "published", "high"), ("wide_low", "low", "published", "high", "wide_high"))
        )
        want = [v["published"], min(middle), max(middle), min(wide), max(wide), v["as_simulated"]]
        got = [float(x) for x in re.findall(r"[\d.]+", line.split("|", 2)[2])]
        assert got == pytest.approx(want, abs=0.051)
    t = table("matched_designs").set_index(["change", "true_gain", "departments", "target"])
    changes = [
        "today",
        "twice the municipalities",
        "four times the municipalities",
        "second period",
        "own history as baseline",
    ]
    part = raw[raw.index("## 3. ") : raw.index("## 4. ")]
    for n in (18, 22, 40, 80):
        line = next(x for x in part.splitlines() if x.startswith(f"| {n} | "))
        want = [t.loc[(c, 0.5, n, k), "above_zero"] for c in changes for k in ("published", "high", "low")]
        assert [float(x) for x in re.findall(r"\d+", line.split("|", 2)[2])] == pytest.approx(want, abs=0.51)
    need = table("matched_smallest").pivot(index="change", columns="target", values="departments_needed")
    assert need.loc["today", ["published", "low", "high"]].round().tolist() == [69, 38, 135]
    assert [f"{x:.0f}" for x in need.loc[changes, "published"]] == ["69", "54", "51", "62", "19"]
    assert need.loc[changes[1:4], "high"].isna().all()
    f = table("matched_folds").query("model == 'any'").set_index(["true_gain", "folds", "target"])["passes"]
    for g in (0, 0.5, 1):
        for how in ("department", "random"):
            v = f[g, how][["published", "low", "high"]]
            assert f"{v['published']:.1f}% ({v.min():.1f}% to {v.max():.1f}%)".replace("100.0", "100") in raw
    t = table("matched_detectable").pivot(index="model", columns="target", values="realised_gain_at_80")
    for m in ("c", "e", "el"):
        assert "{:.2f} ({:.2f} to {:.2f})".format(*t.loc[m, ["published", "low", "high"]]) in raw


def test_the_pages_say_what_the_result_argues_against() -> None:
    """The public words, each against the tables: every page says the same, and gives no bare share."""
    t = table("factor_source")
    t["factor_from"] = t["factor_from"].astype(str)
    point = t[t["target"] == "published"].groupby("true_gain")["passes"]
    middle = t[t["target"].isin(["low", "published", "high"])].groupby("true_gain")["passes"]
    assert point.min()[1.5] > 85  # "probably", over every choice of factor
    assert middle.min()[1.5] > 70
    assert middle.min()[0.5] >= 25  # "roughly 3 of 10"
    assert middle.max()[0.5] <= 35
    assert middle.min()[1] < 50  # "from under half to nearly always"
    assert middle.max()[1] > 90
    for path in ("README.md", "docs/results-prediction.md", "docs/model-card.md", "CHANGELOG.md"):
        text = words(path)
        assert (
            "a gain of 1.5 points would probably have been found and one of half a point in roughly 3 to 4 of 10 cases"
            in text
        )
        assert "for 1 point the answer runs from under half to nearly always, depending on assumptions" in text
        assert (
            "argues against a large, simple gain, not against a small one, nor against one that comes only from" in text
        )
        assert "in combination (there, 1 point would be found in roughly 1 to 4 of 10 cases)" in text
        assert "63% to 92%" not in text
        assert "70 departments" not in text
    low = table("matched_detectable").set_index(["target", "model"])["realised_gain_at_80"]
    for path in ("docs/results-prediction.md", "docs/rule-mde.md", "docs/checks/design-power/README.md"):
        text = words(path)
        assert f"{low['published', 'el']:.2f}" in text
        assert (
            f"{low['as_simulated', 'el']:.2f} if the noise is left to grow with the gain as it does in the simulations"
            in text
        )
    site = "If conditions act in a straight line, simulations found a true gain of 0.5 in roughly 3 to 4 of 10."
    assert site in words("site/src/findings/words.ts")
