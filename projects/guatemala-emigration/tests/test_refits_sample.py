"""The repeated spatial refits: the two draws cover every fit once, and the pages say what the counts say."""

import random
from pathlib import Path

import pandas as pd
import pytest

from src import part2 as p2
from src import spatial_refits as sr

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "docs/checks/refits-sample"


@pytest.fixture(scope="module")
def counts() -> pd.DataFrame:
    """Return the counts by part."""
    return pd.read_csv(HERE / "counts.csv")


def test_the_parts_cover_every_fit_once(counts):
    """The first subset, the sample and the rest are all 2 x 10 x 200 fits, with none in two parts."""
    models = [name for name, _ in p2.model_specs()[: sr.N_MODELS]]
    graphs = ("delaunay", "knn5")
    every = sorted((g, m, k) for g in graphs for m in models for k in range(1, p2.N_SUB))
    sample = random.Random(20261230).sample(every, 150)  # noqa: S311 - the rule's own draw
    rest = set(every) - set(sample)
    first = len(graphs) * len(models)
    assert counts["fits"].tolist() == [first, len(set(sample)), len(rest)]
    assert counts["fits"].sum() == len(graphs) * len(models) * p2.N_SUB == 4000


def test_every_fit_has_one_result(counts):
    """Same, different and failed add up to the fits; here all are the same."""
    assert (counts[["same_bytes", "different", "failed"]].sum(axis=1) == counts["fits"]).all()
    assert counts[["different", "failed", "cut_off"]].to_numpy().sum() == 0


def test_the_pages_say_what_the_counts_say(counts):
    """The table row by row, the total, and the two other pages."""
    page = (HERE / "README.md").read_text(encoding="utf-8")
    for r in counts.itertuples():
        assert f"| {r.part} | {r.fits:,} | {r.same_bytes:,} |" in page
    total, same = counts["fits"].sum(), counts["same_bytes"].sum()
    assert f"| **All** | **{total:,}** | **{same:,}** |" in page
    assert f"the same bytes in [all {same:,} fits]" in (ROOT / "docs/REPRODUCE.md").read_text(encoding="utf-8")
    news = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"All {counts['same_bytes'].iloc[-1]:,} have the same bytes" in news


def test_no_page_still_calls_it_a_sample_or_claims_more():
    """The older wording is gone, and the page keeps its limits."""
    assert "not repeated in full" not in (ROOT / "docs/REPRODUCE.md").read_text(encoding="utf-8")
    page = (HERE / "README.md").read_text(encoding="utf-8")
    assert "Not repeated" not in page
    limits = page.split("**What it does not show:**")[1].split("\n")[0]
    assert "that the model is right" in limits
    assert "another computer" in limits
