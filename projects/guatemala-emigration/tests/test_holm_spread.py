"""The check of false findings by spread: its fits are the study's, faults are caught, its page quotes its tables."""

import csv
import importlib
import sys
from pathlib import Path

import numpy as np
import pytest

from src.inference import holm

FOLDER = Path("docs/checks/holm-spread")


@pytest.fixture(scope="module")
def spread():
    """Load the check's script, and leave the import path as it was."""
    before = list(sys.path)
    sys.path[:0] = [str(FOLDER), str(FOLDER.parent)]
    yield importlib.import_module("spread")
    sys.path[:] = before
    for name in ("spread", "study", "multilevel"):
        sys.modules.pop(name, None)


@pytest.fixture(scope="module")
def frame(spread):
    return spread.load()


@pytest.mark.parametrize("reml", [True, False])
def test_the_gradient_is_the_slope_of_the_criterion(spread, frame, reml):
    x = np.column_stack([np.ones(len(frame)), frame["Urban__urbana"]])
    hot = spread.one_hot(frame)
    model = spread.Model(x, [hot, hot * x[:, 1:]], reml=reml)
    y, n = frame["y"].to_numpy(float), frame["n"].to_numpy(float)
    theta, zero = np.array([1.0, 2.5, 0.4]), (np.zeros(model.a.shape[1]), np.zeros(len(y)))
    slope = model.criterion(y, n, theta, zero)[1]
    for j, step in enumerate(1e-4 * np.eye(3)):
        up, down = (model.criterion(y, n, theta + s * step, zero)[0] for s in (1, -1))
        assert slope[j] == pytest.approx((up - down) / 2e-4, abs=1e-4)


def test_it_gives_the_studys_fits_back_and_a_fit_without_reml_does_not(spread, frame):
    y = frame["y"].to_numpy(float)
    assert spread.furthest(spread.Tests(frame).run(y)) <= spread.CLOSE
    assert spread.furthest(spread.Tests(frame, reml=False).run(y)) > spread.CLOSE


def test_any_finding_is_what_the_studys_holm_says(spread):
    p = np.random.default_rng(1).uniform(size=(400, 12)) ** 2
    expected = [min(holm(row)) <= 0.05 for row in p]
    assert 0 < sum(expected) < 400
    assert spread.holm_any(p).tolist() == expected


@pytest.mark.parametrize("hard", [False, True])
def test_the_drawn_slopes_have_the_spread_asked_for(spread, frame, hard):
    """With endless households and small other effects at zero, the counts give the slopes back."""
    root = np.zeros((len(frame), 1)) if hard else None
    big = frame.assign(n=10**12)
    sim = spread.Simulator(big, -1.0, root)
    sim.x = np.eye(11)[np.arange(len(frame)) % 11]
    rng = np.random.default_rng(5)

    def spread_of(value: float) -> float:
        share = np.concatenate([sim.draw(value, rng) for _ in range(300)]) / 10**12
        return float(np.var(np.log(share / (1 - share))))

    extra = spread_of(0.5) - spread_of(0.0)
    assert extra == pytest.approx(0.25, rel=0.25)


def test_the_readme_and_the_site_name_both_reasons_for_the_false_findings():
    """With no spread at all, neighbours alike already give far more than 5%: the spread is only one of two reasons."""
    rate = {
        (r["setting"], float(r["spread"])): float(r["any_false_percent"])
        for r in csv.DictReader((FOLDER / "rates.csv").open(encoding="utf-8"))
        if r["intervals"] == "published"
    }
    assert rate["plain", 0.0] < 10 < rate["plain", 0.17]
    assert rate["hard", 0.0] > 22
    said = {
        "README.md": [
            "or neighbours are alike",
            "published intervals",
            "on the spread assumed and on how alike neighbours are",
        ],
        "site/src/findings/FindingsList.tsx": [
            "or neighbouring municipalities are alike",
            "how much of each is assumed",
        ],
    }
    for page, phrases in said.items():
        text = " ".join(Path(page).read_text(encoding="utf-8").split())
        for phrase in phrases:
            assert phrase in text, (page, phrase)


def test_the_page_quotes_its_tables():
    page = (FOLDER / "README.md").read_text(encoding="utf-8")
    rows = list(csv.DictReader((FOLDER / "rates.csv").open(encoding="utf-8")))
    assert len(rows) == 24
    for r in rows:
        assert f"{r['any_false_percent']} ({r['low']}\u2013{r['high']})" in page
    for r in csv.DictReader((FOLDER / "comparison.csv").open(encoding="utf-8")):
        if r["what"].startswith("the study's figure"):
            assert r["verdict"] in page
    for r in csv.DictReader((FOLDER / "real_spread.csv").open(encoding="utf-8")):
        assert f"{r['estimate']} ({r['low']}\u2013{r['high']})" in page


class HerePool:
    """A stand-in for multiprocessing.Pool that works in this process."""

    def __init__(self, *_):
        self.imap = map

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return None


def test_parts_that_start_too_late_are_told_and_fail(spread, monkeypatch, tmp_path, capsys):
    """After the last start every part was skipped, and the step still printed its datasets and ended well."""
    monkeypatch.setattr(spread, "Pool", HerePool)
    monkeypatch.setattr(spread, "TARGET", spread.CHUNK)
    monkeypatch.setattr(spread, "LAST_START", "")  # earlier than any time of day, 00:00 included
    with pytest.raises(SystemExit) as stopped:
        spread.simulate(tmp_path)
    assert "12 of 12 parts skipped" in str(stopped.value.code)  # a text code ends the program with 1
    for setting in spread.SETTINGS:
        for v in spread.SPREADS:
            (tmp_path / f"{setting}_{round(1000 * v)}_0.npz").touch()
    spread.simulate(tmp_path)  # nothing left to do is not a failure
    assert "600 datasets" in capsys.readouterr().out
