"""Acceptance tests for src/residual_checks.py (brief B-018): the checks of docs/rule-residuals.md."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from statsmodels.stats.multitest import multipletests

from src import part2, spatial
from src import residual_checks as rc
from src.themes import load_config

ROOT = Path(__file__).resolve().parents[1]
DEV = ROOT / "data/derived/dataset_dev.csv"
GEO = ROOT / "data/derived/geo_2002.csv"
THEMES = ROOT / "config/themes.json"
NB = ROOT / "data/derived/vecinos_2002.csv"
R_SCRIPT = ROOT / "src/spatial.R"


def _frame() -> pd.DataFrame:
    """Build the Part 2 model frame of the development data."""
    return part2.model_frame(pd.read_csv(DEV), pd.read_csv(GEO), load_config(THEMES))


def test_constants() -> None:
    """Workers and bins."""
    assert (rc.WORKERS, rc.N_BINS) == (6, 10)


def test_curvature_known_values() -> None:
    """OLS on [1, z, z^2]: exact coefficients on noiseless data; the square's p-value small with real curvature."""
    z = np.linspace(-2, 2, 41)
    got = rc.curvature(0.3 + 0.5 * z - 0.25 * z**2, z)
    assert got["b_lineal"] == pytest.approx(0.5) and got["b_cuadrado"] == pytest.approx(-0.25)
    rng = np.random.default_rng(1)
    noisy = rc.curvature(0.4 * z**2 + rng.normal(0, 0.3, 41), z)
    flat = rc.curvature(0.4 * z + rng.normal(0, 0.3, 41), z)
    assert noisy["p_cuadrado"] < 1e-6 < 0.05 < flat["p_cuadrado"]
    assert list(got) == ["b_lineal", "b_cuadrado", "p_cuadrado"]


def test_deciles() -> None:
    """Ten quantile bins of z: counts, means and standard errors of the residual, bins numbered from 1."""
    z = np.arange(100, dtype=float)[::-1]
    re = (np.arange(100) % 7).astype(float)
    d = rc.deciles(re, z)
    assert list(d.columns) == ["decil", "n", "media", "ee"] and d["decil"].tolist() == list(range(1, 11))
    assert d["n"].tolist() == [10] * 10
    first = re[z < 10]
    assert d.loc[0, "media"] == pytest.approx(first.mean())
    assert d.loc[0, "ee"] == pytest.approx(first.std(ddof=1) / np.sqrt(10))


def test_deciles_ties_dropped() -> None:
    """A z with many ties gives fewer bins, not an error."""
    z = np.r_[np.zeros(60), np.arange(40, dtype=float)]
    d = rc.deciles(np.ones(100), z)
    assert 2 <= len(d) < 10 and d["n"].sum() == 100


def _fake_table(frame: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Build a random-effect table for every model, shuffled rows, with curvature planted in Urban and Age."""
    rows = []
    for name, _ in part2.model_specs():
        re = rng.normal(0, 0.3, len(frame))
        if name == "Urban":
            re = re + 0.6 * frame["Urban__urbana"].to_numpy() ** 2
        if name == "Age":  # weak curvature: significant alone, not after Holm
            re = re + 0.04 * frame["Age"].to_numpy() ** 2
        rows.append(pd.DataFrame({"modelo": name, "muni_2002": frame["muni_2002"], "re": re}).sample(frac=1,
                                                                                                    random_state=3))
    return pd.concat(rows, ignore_index=True)


def test_checks() -> None:
    """Per model: Moran row as spatial.moran_test; curvature for focal inputs only, Holm across all pairs."""
    frame = _frame()
    table = _fake_table(frame, np.random.default_rng(5))
    w = spatial.weights(pd.read_csv(NB), frame["muni_2002"].tolist(), spatial.CAP_KM)
    cv, dec, mor = rc.checks(table, frame, w)
    names = [n for n, _ in part2.model_specs()]
    assert mor["modelo"].tolist() == names
    re_geo = table[table["modelo"] == "Geography"].set_index("muni_2002").loc[frame["muni_2002"], "re"].to_numpy()
    i, p = spatial.moran_test(re_geo, w, spatial.N_PERM, spatial.SEED)
    assert mor.loc[0, "moran_i"] == pytest.approx(i) and mor.loc[0, "p_permutacion"] == pytest.approx(p)
    want = [(n, c) for n in names for c in part2.NODES[n.removesuffix("_directo")]]
    assert list(zip(cv["modelo"], cv["termino"], strict=True)) == want
    holm = multipletests(cv["p_cuadrado"], method="holm")[1]
    assert np.allclose(cv["p_holm"], holm) and (cv["curvatura"] == (cv["p_holm"] < 0.05)).all()
    urban = cv[(cv["modelo"] == "Urban")].iloc[0]
    assert urban["curvatura"] and urban["b_cuadrado"] > 0.4
    age = cv[(cv["modelo"] == "Age")].iloc[0]
    assert age["p_cuadrado"] < 0.05 <= age["p_holm"] and not age["curvatura"]
    assert cv.loc[cv["modelo"] != "Urban", "curvatura"].sum() <= 1
    assert len(dec) == 10 * len(want) and set(dec.columns) >= {"modelo", "termino", "decil", "media"}


def test_re_table_spy(monkeypatch: pytest.MonkeyPatch) -> None:
    """re_table runs spatial.R mode re once per model with that model's terms; long rows in specs order."""
    frame = _frame()
    calls: list = []

    def fake(r_script: Path, mode: str, fr: pd.DataFrame, nb: Path, terms: list[str], name: str = "") -> pd.DataFrame:
        calls.append((mode, len(fr), tuple(terms), name))
        return pd.DataFrame({"muni_2002": fr["muni_2002"], "re": float(len(terms))})

    monkeypatch.setattr(spatial, "run_r", fake)
    specs = part2.model_specs()[:3]
    t = rc.re_table(frame, specs, R_SCRIPT, NB)
    assert sorted(calls) == sorted(("re", 266, tuple(s[1]), "") for s in specs)
    assert t["modelo"].tolist() == [s[0] for s in specs for _ in range(266)]
    assert t.groupby("modelo", sort=False)["re"].first().tolist() == [float(len(s[1])) for s in specs]


@pytest.mark.slow
@pytest.mark.needs_r
def test_re_table_real_r() -> None:
    """One real fit: the table's effects equal a direct spatial.R run for that model."""
    frame = _frame()
    spec = part2.model_specs()[2:3]
    t = rc.re_table(frame, spec, R_SCRIPT, NB)
    direct = spatial.run_r(R_SCRIPT, "re", frame, NB, spec[0][1])
    assert np.allclose(t["re"].to_numpy(), direct["re"].to_numpy())
    assert t["re"].std() > 0.1


def test_main(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """CLI writes efectos, curvatura, deciles and moran; prints counts."""
    frame = _frame()
    fake_t = _fake_table(frame, np.random.default_rng(9))
    seen: list = []

    def fake(fr: pd.DataFrame, specs: list, r: Path, nb: Path) -> pd.DataFrame:
        seen.append((len(fr), len(specs), Path(r).name, Path(nb).name))
        return fake_t

    monkeypatch.setattr(rc, "re_table", fake)
    out = tmp_path / "o"
    assert rc.main([str(DEV), str(GEO), str(THEMES), str(NB), str(R_SCRIPT), str(out)]) == 0
    assert seen == [(266, 12, "spatial.R", "vecinos_2002.csv")]
    cv = pd.read_csv(out / "curvatura.csv")
    mor = pd.read_csv(out / "moran.csv")
    assert len(pd.read_csv(out / "efectos.csv")) == len(fake_t) and len(mor) == 12
    assert len(pd.read_csv(out / "deciles.csv")) == 10 * len(cv)
    printed = json.loads(capsys.readouterr().out)
    assert printed == {"modelos": 12, "curvatura": int(cv["curvatura"].sum()),
                       "moran_p05": int((mor["p_permutacion"] < 0.05).sum())}
