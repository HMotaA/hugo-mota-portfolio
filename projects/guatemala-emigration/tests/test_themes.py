"""Acceptance tests for src/themes.py (brief B-004): theme shares and PC1 indices with sign anchors."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import themes as t

ROOT = Path(__file__).resolve().parents[1]
SPEC = {"method": "pc1", "anchor": "a", "shares": {
    "a": {"num": ["x1", "x2"], "den": "tot"},
    "b": {"num": ["x3"], "den": "tot"},
    "c": {"num": ["x4"], "den": "tot2"},
}}


def _toy() -> pd.DataFrame:
    """Five rows with two denominators."""
    return pd.DataFrame({
        "muni_2002": [101, 102, 103, 201, 202],
        "x1": [1, 2, 3, 4, 5], "x2": [1, 1, 1, 1, 1], "x3": [9, 7, 5, 3, 2], "x4": [1, 3, 2, 5, 4],
        "tot": [10, 10, 10, 10, 10], "tot2": [20, 20, 20, 20, 20],
    })


def test_load_config_keeps_file_order() -> None:
    """The real config loads with its themes in file order."""
    cfg = t.load_config(ROOT / "config/themes.json")
    assert list(cfg) == ["Services", "Housing", "Education", "Farm", "Labour", "Age", "Urban", "Identity"]
    assert "rancho_o_improvisada" not in cfg["Housing"]["shares"]


def test_theme_shares_sum_numerators_over_denominator() -> None:
    """Each share sums its numerators and divides by its own denominator, in spec order."""
    s = t.theme_shares(_toy(), SPEC)
    assert list(s.columns) == ["a", "b", "c"]
    assert s["a"].tolist() == pytest.approx([0.2, 0.3, 0.4, 0.5, 0.6])
    assert s["c"].tolist() == pytest.approx([0.05, 0.15, 0.10, 0.25, 0.20])
    assert all(s[c].dtype == "float64" for c in s.columns)


def test_theme_shares_refuses_a_missing_value() -> None:
    """A missing input is an error, never a silent NaN share."""
    d = _toy()
    d.loc[2, "x3"] = np.nan
    with pytest.raises(ValueError):
        t.theme_shares(d, SPEC)


def test_fit_pc1_population_sd_anchor_sign_and_explained() -> None:
    """Means and population SDs are stored; PC1 is unit length, the anchor loads positive, explained is in (0, 1]."""
    s = t.theme_shares(_toy(), SPEC)
    fit = t.fit_pc1(s, "b")
    assert fit["sd"]["a"] == pytest.approx(np.std([0.2, 0.3, 0.4, 0.5, 0.6]))
    assert float(np.linalg.norm(fit["loadings"].to_numpy())) == pytest.approx(1.0)
    assert fit["loadings"]["b"] > 0 and fit["loadings"]["a"] < 0
    z = ((s - s.mean()) / s.std(ddof=0)).to_numpy()
    ev = np.linalg.eigvalsh(np.cov(z.T, bias=True))
    assert fit["explained"] == pytest.approx(ev.max() / ev.sum())
    vals, vecs = np.linalg.eigh(np.cov(z.T, bias=True))
    top = vecs[:, int(np.argmax(vals))]
    assert np.abs(fit["loadings"].to_numpy()) == pytest.approx(np.abs(top))
    assert t.fit_pc1(s, "a")["loadings"]["a"] > 0


def test_apply_pc1_uses_the_fit_not_the_new_rows() -> None:
    """Scores use the stored mean, SD and loadings; new rows are not re-standardised."""
    s = t.theme_shares(_toy(), SPEC)
    fit = t.fit_pc1(s.iloc[:4], "a")
    sc = t.apply_pc1(s, fit)
    z = (s - fit["mean"]) / fit["sd"]
    assert np.asarray(sc) == pytest.approx(z.to_numpy() @ fit["loadings"].to_numpy())
    assert len(sc) == 5


def test_build_indices_fits_on_chosen_rows_only() -> None:
    """PC1 themes give one column fitted on fit_rows; 'shares' themes give one column per share."""
    cfg = {"T": SPEC, "U": {"method": "shares", "shares": {"u": {"num": ["x4"], "den": "tot"}}}}
    d = _toy()
    rows = pd.Series([True, True, True, False, False], index=d.index)
    out, fits = t.build_indices(d, cfg, rows)
    assert list(out.columns) == ["muni_2002", "T", "U__u"]
    assert out["muni_2002"].tolist() == [101, 102, 103, 201, 202]
    assert fits["T"]["mean"]["a"] == pytest.approx(0.3)
    assert out["U__u"].tolist() == pytest.approx([0.1, 0.3, 0.2, 0.5, 0.4])
    assert list(fits) == ["T"]


def test_real_development_indices() -> None:
    """Real data: 266 rows, no missing index, anchors positive, explained shares as audited."""
    data = pd.read_csv(ROOT / "data/derived/dataset_dev.csv")
    cfg = t.load_config(ROOT / "config/themes.json")
    out, fits = t.build_indices(data, cfg, pd.Series(True, index=data.index))
    assert len(out) == 266 and not out.isna().any().any()
    assert list(out.columns) == ["muni_2002", "Services", "Housing", "Education", "Farm", "Labour", "Age",
                                 "Urban__urbana", "Identity__maya", "Identity__idioma_maya"]
    for theme, fit in fits.items():
        assert fit["loadings"][cfg[theme]["anchor"]] > 0
    got = {k: round(v["explained"], 2) for k, v in fits.items()}
    assert got == {"Services": 0.57, "Housing": 0.55, "Education": 0.75, "Farm": 0.50, "Labour": 0.62, "Age": 0.49}


def test_theme_shares_refuses_one_missing_part_of_a_sum() -> None:
    """Catches a missing numerator counted as zero when the other parts of the sum are there."""
    d = _toy()
    d.loc[2, "x2"] = np.nan
    with pytest.raises(ValueError, match="NaN share"):
        t.theme_shares(d, SPEC)
