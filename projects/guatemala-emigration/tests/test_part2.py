"""Acceptance tests for src/part2.py and src/glmm.R (brief B-006): one model per theme, and its stability."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import part2 as p

ROOT = Path(__file__).resolve().parents[1]
R_SCRIPT = ROOT / "src/glmm.R"


def test_constants_and_diagram() -> None:
    """Seed, subsample rule, the measured parents of the amended diagram, and the labels."""
    assert (p.SEED, p.N_SUB, p.DROP) == (20261208, 200, 3)
    assert p.PARENTS["Labour"] == ["Earlier", "Education", "Farm", "Urban"]
    assert p.PARENTS["Geography"] == [] and p.PARENTS["Earlier"] == ["Geography", "Identity"]
    assert p.NODES["Geography"] == ["dist_capital_km", "dist_frontera_mx_km"]
    effects = {k for k, v in p.LABEL.items() if v.startswith("efecto total")}
    assert effects == {"Geography", "Identity", "Urban", "Labour"}
    assert p.LABEL["Earlier"] == "asociación ajustada, entre 18 departamentos"


def test_model_specs() -> None:
    """Ten theme models plus two direct ones; department means for every municipal variable, never for Earlier."""
    specs = dict(p.model_specs())
    assert list(specs) == ["Geography", "Identity", "Urban", "Earlier", "Age", "Education", "Farm", "Labour",
                           "Housing", "Services", "Geography_directo", "Identity_directo"]
    assert specs["Geography"] == ["dist_capital_km", "dist_frontera_mx_km", "m_dist_capital_km",
                                  "m_dist_frontera_mx_km"]
    assert specs["Labour"] == ["Labour", p.EARLIER, "Education", "Farm", "Urban__urbana", "m_Labour", "m_Education",
                               "m_Farm", "m_Urban__urbana"]
    assert specs["Identity_directo"] == ["Identity__maya", "Identity__idioma_maya", "dist_capital_km",
                                         "dist_frontera_mx_km", p.EARLIER, "m_Identity__maya",
                                         "m_Identity__idioma_maya", "m_dist_capital_km", "m_dist_frontera_mx_km"]
    assert all("m_" + p.EARLIER not in v for v in specs.values())


def test_model_frame_on_real_inputs() -> None:
    """Inputs z-scored over the development rows; department means; counts from the target columns."""
    data = pd.read_csv(ROOT / "data/derived/dataset_dev.csv")
    fr = p.model_frame(data, pd.read_csv(ROOT / "data/derived/geo_2002.csv"),
                       p.load_config(ROOT / "config/themes.json"))
    assert len(fr) == 266
    for c in ["Services", "dist_frontera_mx_km", p.EARLIER, "Identity__maya"]:
        assert fr[c].mean() == pytest.approx(0, abs=1e-12) and fr[c].std(ddof=0) == pytest.approx(1)
    dept_mean = fr.groupby("departamento")["Farm"].transform("mean")
    assert np.allclose(fr["m_Farm"], dept_mean)
    assert "m_" + p.EARLIER not in fr.columns
    assert fr["y"].tolist() == data["hogares_emig_2008_2018"].tolist() and fr["n"].tolist() == data["hogares"].tolist()


def _synthetic(seed: int = 4) -> pd.DataFrame:
    """8 departments of 12 municipalities; true within-department slope 0.5 for x."""
    rng = np.random.default_rng(seed)
    dept = np.repeat(np.arange(1, 9), 12)
    x = rng.normal(size=96) + np.repeat(rng.normal(size=8), 12)
    m_x = pd.Series(x).groupby(dept).transform("mean").to_numpy()
    eta = -3 + 0.5 * x + 0.2 * m_x + np.repeat(rng.normal(scale=0.3, size=8), 12) + rng.normal(scale=0.3, size=96)
    n = rng.integers(2000, 20000, size=96)
    return pd.DataFrame({"muni_2002": np.arange(101, 197), "departamento": dept, "x": x, "m_x": m_x,
                         "y": rng.binomial(n, 1 / (1 + np.exp(-eta))), "n": n})


@pytest.mark.needs_r
def test_fit_recovers_a_known_slope_with_both_engines() -> None:
    """The R fitter returns estimate, SE and both SDs per term; gam and bam agree and recover the slope."""
    d = _synthetic()
    g = p.fit(d, [("M", ["x", "m_x"])], R_SCRIPT, "gam")
    b = p.fit(d, [("M", ["x", "m_x"])], R_SCRIPT, "bam")
    assert list(g.columns) == ["modelo", "termino", "estimado", "ee", "sd_dep", "sd_muni"]
    assert g["termino"].tolist() == ["x", "m_x"] and not g.isna().any().any()
    gx = g.set_index("termino").loc["x"]
    assert abs(gx["estimado"] - 0.5) < 3 * gx["ee"] and 0 < gx["ee"] < 0.2
    assert np.allclose(g["estimado"], b["estimado"], atol=0.01)
    # pinned from the reference fit (mgcv REML, Bayesian covariance Vp); a different covariance or model moves these
    assert gx["ee"] == pytest.approx(0.031884, rel=1e-3)
    assert (gx["sd_dep"], gx["sd_muni"]) == pytest.approx((0.340056, 0.31004), rel=1e-3)


def test_subsets_distinct_reproducible() -> None:
    """200 distinct sorted triples of 18 departments, the same every time."""
    depts = list(range(1, 19))
    a = p.subsets(depts, 200, 3, 20261208)
    assert len(a) == 200 and len(set(a)) == 200 and all(len(s) == 3 and list(s) == sorted(s) for s in a)
    assert a == p.subsets(depts, 200, 3, 20261208) and a != p.subsets(depts, 200, 3, 1)


def test_summarise_keeps_own_terms_and_applies_the_stability_rule() -> None:
    """Only a model's own variables are kept; stable needs the interval off 0 and the sign in at least 80% of refits."""
    specs = [("Farm", ["Farm", "Urban__urbana", "m_Farm"]), ("Labour", ["Labour", "m_Labour"]),
             ("Identity_directo", ["Identity__maya", p.EARLIER])]
    main = pd.DataFrame({"modelo": ["Farm", "Farm", "Farm", "Labour", "Labour", "Identity_directo",
                                    "Identity_directo"],
                         "termino": ["Farm", "Urban__urbana", "m_Farm", "Labour", "m_Labour", "Identity__maya",
                                     p.EARLIER],
                         "estimado": [0.4, 9.0, 9.0, 0.3, 9.0, -0.5, 9.0], "ee": [0.1, 1, 1, 0.1, 1, 0.1, 1],
                         "sd_dep": 0.5, "sd_muni": 0.8})
    subs = []
    for i in range(10):
        s = main.copy()
        s.loc[s["termino"] == "Labour", "estimado"] = -0.1 if i < 3 else 0.2
        subs.append(s)
    out = p.summarise(main, subs, specs)
    assert out["termino"].tolist() == ["Farm", "Labour", "Identity__maya"]
    assert out["signo_estable"].tolist() == [1.0, 0.7, 1.0]
    assert out["estable"].tolist() == [True, False, True]
    assert out.loc[0, "ic_inf"] == pytest.approx(0.4 - 1.959963984540054 * 0.1)
    assert out.loc[2, "etiqueta"] == "efecto total, dentro de departamentos (directo, con emigración previa)"
    assert out.loc[0, "etiqueta"] == "asociación ajustada, dentro de departamentos"


def test_subsets_come_from_seed_stream_2() -> None:
    """The 200 of the 816 triples are those that stream 2 of the master seed draws."""
    triples = [(a, b, c) for a in range(1, 19) for b in range(a + 1, 19) for c in range(b + 1, 19)]
    stream = np.random.SeedSequence(20261208, spawn_key=(2,))
    pick = np.random.default_rng(stream).choice(816, 200, replace=False)
    assert p.subsets(list(range(1, 19)), 200, 3, 20261208) == [triples[i] for i in sorted(pick)]


def test_a_sign_kept_in_exactly_80_percent_of_the_refits_is_stable() -> None:
    """The rule is at least 80%: 8 of 10 refits pass, 7 of 10 do not."""
    main = pd.DataFrame({"modelo": ["Farm"], "termino": ["Farm"], "estimado": [0.4], "ee": [0.1]})
    for kept, stable in ((8, True), (7, False)):
        subs = [main.assign(estimado=0.2 if i < kept else -0.2) for i in range(10)]
        out = p.summarise(main, subs, [("Farm", ["Farm"])])
        assert (out.loc[0, "signo_estable"], bool(out.loc[0, "estable"])) == (kept / 10, stable)
