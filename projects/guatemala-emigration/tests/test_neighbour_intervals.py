"""The check of intervals when neighbours are alike: its algebra, its rule and its page."""

import csv
import importlib
import sys
from pathlib import Path

import numpy as np
import pytest

FOLDER = Path("docs/checks/neighbour-intervals")


@pytest.fixture(scope="module")
def check():
    """Load the check's script, and leave the import path as it was."""
    before = list(sys.path)
    sys.path[:0] = [str(FOLDER), str(FOLDER.parent)]
    yield importlib.import_module("intervals")
    sys.path[:] = before
    for name in ("intervals", "methods", "study", "multilevel"):
        sys.modules.pop(name, None)


@pytest.fixture(scope="module")
def ready(check):
    check.prepare()
    return check.KEPT["fits"], check.KEPT["frame"]["y"].to_numpy(float)


def rows(name: str) -> list[dict[str, str]]:
    with (FOLDER / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_the_gradient_is_the_slope_of_the_criterion(ready):
    fits, y = ready
    got = fits.shared("Urban", y, base=False)
    model, t = fits.slope["Urban__urbana"], np.log([0.4, 0.5, 0.6, 0.3])
    slope = model.slopes(model.at(got["z"], got["own"], np.exp(t)), t)[0]
    for j, step in enumerate(1e-4 * np.eye(4)):
        up, down = (model.at(got["z"], got["own"], np.exp(t + s * step)).value for s in (1, -1))
        assert slope[j] == pytest.approx((up - down) / 2e-4, abs=1e-3)


def test_leaving_one_department_out_is_a_new_fit_without_its_rows(ready, check):
    fits, y = ready
    got, model = fits.shared("Urban", y, base=False), fits.spatial["Urban"]
    methods = sys.modules["methods"]
    for g in (0, 7):
        keep = np.setdiff1d(np.arange(len(y)), fits.groups[g])
        less = methods.Reml(model.x[keep], [])
        less.kernels = [k[np.ix_(keep, keep)] for k in model.kernels]
        again = less.at(got["z"][keep], got["own"][keep], got["near"].sd)
        assert np.allclose(again.beta, got["left"][g], atol=1e-8)


def test_satterthwaite_gives_the_textbook_degrees_of_freedom(ready):
    """The mean of a balanced one-way layout has as many degrees of freedom as groups less one."""
    methods = sys.modules["methods"]
    hot = np.kron(np.eye(9), np.ones((6, 1)))
    model = methods.Reml(np.ones((54, 1)), [np.eye(54), hot])
    z = np.random.default_rng(3).normal(size=54) + hot @ np.random.default_rng(4).normal(size=9)
    g = model.fit(z, np.full(54, 1e-9), (1.0, 1.0))
    assert g.ok
    assert model.satterthwaite(g, 0) == pytest.approx(8, abs=0.01)


def test_the_real_data_give_the_known_fits_back():
    assert len(rows("real_data_check.csv")) == 4
    assert {r["holds"] for r in rows("real_data_check.csv")} == {"yes"}


def test_a_planted_dataset_shows_in_the_verdict(check):
    """A method with 5% everywhere passes; the same with one cell at 7%, a low coverage or little power does not."""

    def verdict(rate: float = 5.0, cover: float = 94.5, loss: float = 0.0) -> dict:
        rates = [
            {
                "setting": s,
                "spread": v,
                "method": m,
                "datasets": 2000,
                "any_false_percent": rate if (s, v, m) == ("hard", 0.0, "cr2") else 5.0,
                "coverage_mean": 95.0,
                "coverage_lowest": cover if m == "cr2" else 94.5,
            }
            for s, v in check.CELLS
            for m in check.METHODS
        ]
        found = [
            {
                "setting": s,
                "method": m,
                "condition": c,
                "datasets": 2000,
                "coverage": 95.0,
                "found_at_holms_first_step_percent": 40 - (loss if m == "cr2" else 0),
            }
            for s in ("plain", "hard")
            for m in check.METHODS
            for c in check.REAL
        ]
        return next(r for r in check.judge(rates, found) if r["method"] == "cr2")

    assert verdict()["passes"] == "yes"
    assert verdict(rate=7.0)["line_1_each_cell"] == "no"
    assert verdict(cover=90.0)["line_3_coverage"] == "no"
    assert verdict(loss=11.0)["line_4_power"] == "no"


def test_the_page_quotes_its_tables(check):
    page = (FOLDER / "README.md").read_text(encoding="utf-8")
    verdicts = {r["method"]: r for r in rows("verdicts.csv")}
    assert all(verdicts[m]["passes"] == "no" for m in check.PLANTED)
    for name in check.METHODS:
        for r in rows("rates.csv"):
            if r["method"] == name and name != "planted_1_18":
                value, low, high = (float(r[k]) for k in ("any_false_percent", "low", "high"))
                assert f"{value + 1e-9:.1f} ({low}\u2013{high})" in page, r
    assert {r["agrees"] for r in rows("reproduction.csv")} == {"yes"}
    assert [m for m in check.CANDIDATES if verdicts[m]["passes"] == "yes"] == ["spatial_slope"]
    for r in rows("real_conditions.csv"):
        signed = [f"{float(r[k]):+.2f}".replace("-", "\u2212") for k in ("estimate", "low", "high")]
        assert f"{signed[0]} ({signed[1]} to {signed[2]})" in page, r
        assert float(r["holm"]) > 0.05


def test_the_working_values_do_not_depend_on_the_start(ready):
    """A failed step for the working values must be flagged: started far away, it still ends at the published fit."""
    fits, y = ready
    model = fits.tests.plain["Labour"]
    full = model.fit(y, fits.tests.n, (0.55, 0.8))
    z, own, done = fits.working(model, full, y)
    far = type(full)(full.beta + 9, full.se, full.sd, full.criterion, full.ok)
    again = fits.working(model, far, y)
    assert done
    assert again[2]
    assert np.allclose(z, again[0], atol=1e-3)
    assert np.allclose(own, again[1], rtol=1e-3)


def test_the_page_says_where_the_passing_method_does_not_hold():
    page = " ".join((FOLDER / "README.md").read_text(encoding="utf-8").split())
    alone = [
        float(r["rejected_alone_percent"])
        for r in rows("single_tests.csv")
        if (r["setting"], r["method"]) == ("other", "spatial_slope") and r["condition"].startswith("dist_")
    ]
    assert f"in {min(alone)}% to {max(alone)}% of datasets" in page
    low = {}
    for r in rows("rates.csv"):
        if r["setting"] == "other":
            low[r["method"]] = min(low.get(r["method"], 100.0), float(r["coverage_lowest"]))
    names = ("spatial_slope", "spatial_jackknife", "cr2", "between_df")
    line = " | ".join(f"{low[m] + 1e-9:.1f}" for m in names)
    assert f"| Lowest single coverage there (not in the rule) | {line} |" in page
    assert "also holds with other neighbours" not in page
    log = "".join((FOLDER / "audit" / n).read_text(encoding="utf-8") for n in ("mysim.txt", "fitted.txt"))
    for figure, quoted in (
        ("9.90% (8.6-11.4)", "9.9 (8.6"),
        ("1.55% (1.1-2.3)", "1.6 (1.1"),
        ("6.9 (5.4-8.8)", "6.9 (5.4"),
    ):
        assert figure in log
        assert quoted in page
    assert "2.7 (1.8-4.0)" in log
    assert "2.7 (1.8" in page


def test_the_urban_share_excludes_0_with_every_kind_of_neighbours_and_passes_holm_with_none():
    page = (FOLDER / "README.md").read_text(encoding="utf-8")
    got = {(r["kernel"], r["condition"]): r for r in rows("audit/real_kernels.csv")}
    kinds = ("icar", "exp50", "exp150")

    def outside(condition: str) -> list[str]:
        ends = {k: (float(got[k, condition]["low"]), float(got[k, condition]["high"])) for k in kinds}
        return [k for k, (low, high) in ends.items() if low > 0 or high < 0]

    assert outside("Urban__urbana") == list(kinds)
    assert outside("dist_capital_km") == ["icar"]
    assert outside("Education") == ["exp50"]
    assert outside("emig_previa_1992_2002_pct") == outside("dist_frontera_mx_km") == []
    assert f"{min(float(r['holm']) for r in got.values()):.2f}" == "0.28"
    for condition in ("Urban__urbana", "emig_previa_1992_2002_pct", "dist_frontera_mx_km", "dist_capital_km"):
        cells = []
        for k in kinds:
            ends = [f"{float(got[k, condition][n]):+.2f}" for n in ("estimate", "low", "high")]
            a, b, c = (e.replace("-", "\u2212") for e in ends)
            cells.append(f"{a} ({b} to {c})")
        assert " | ".join(cells) in page
    ours = {r["condition"]: float(r["estimate"]) for r in rows("real_conditions.csv") if r["method"] == "spatial_slope"}
    for condition, value in ours.items():
        assert float(got["icar", condition]["estimate"]) == pytest.approx(value, abs=0.001)


def test_the_readme_and_part_2_say_it_as_the_tables_do():
    """The kinds each interval leaves 0 out with are tied above; here, that the two pages say so and no more."""
    kinds = {r["kernel"] for r in rows("audit/real_kernels.csv")}
    assert len(kinds) == 3
    for name in ("README.md", "docs/results-part2.md"):
        text = " ".join(Path(name).read_text(encoding="utf-8").split())
        said = text.split("**Allowing for alike neighbours, no condition passes Holm**")[1].split("published ranges")[0]
        assert "excludes 0 with all three kinds" in said
        assert "narrowly; earlier emigration and the border distance include" in said
        assert "education and the distance to the capital each exclude" in said
        assert "with one kind only" in said
        assert "hold only in part when neighbours are alike in ways they do not assume" in said


class HerePool:
    """A stand-in for multiprocessing.Pool that works in this process."""

    def __init__(self, *_):
        self.imap = map

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return None


@pytest.mark.parametrize(("step", "parts"), [("simulate", 16), ("reproduce", 6)])
def test_parts_that_start_too_late_are_told_and_fail(check, monkeypatch, tmp_path, step, parts):
    """After the last start every part was skipped, and the step still counted them as run and ended well."""
    monkeypatch.setattr(check, "Pool", HerePool)
    monkeypatch.setattr(check, "TARGET", check.CHUNK)
    monkeypatch.setattr(check, "REPRODUCED", check.CHUNK)
    monkeypatch.setattr(check, "LAST_START", "")  # earlier than any time of day, 00:00 included
    with pytest.raises(SystemExit) as stopped:
        getattr(check, step)(tmp_path)
    assert f"{parts} of {parts} parts skipped" in str(stopped.value.code)  # a text code ends the program with 1
    kinds = [("old", "hard", v) for v in check.SPREADS]
    kinds += [("null", *cell) for cell in check.CELLS] + [("power", s, check.POWER_SPREAD) for s in ("plain", "hard")]
    for kind, setting, v in kinds:
        (tmp_path / f"{kind}_{setting}_{round(1000 * v)}_0.npz").touch()
    getattr(check, step)(tmp_path)  # nothing left to do is not a failure
