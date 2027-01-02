"""The R scripts against a second program (tests/mixed_models.py) on made-up data: every number that they write.

Most scripts here belong to docs/checks and no other test runs them. Nothing real is read.
"""

from collections.abc import Iterator
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats
from scipy.special import expit
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, ConstantKernel, WhiteKernel
from threadpoolctl import threadpool_limits

from src.rlog import run_rscript
from tests import mixed_models as mm

ROOT = Path(__file__).resolve().parents[1]
CHECKS = ROOT / "docs/checks"
INPUTS = [
    "Services",
    "Housing",
    "Education",
    "Farm",
    "Labour",
    "Age",
    "Urban__urbana",
    "Identity__maya",
    "Identity__idioma_maya",
    "emig_previa_1992_2002_pct",
    "dist_capital_km",
    "dist_frontera_mx_km",
]
KEYS = ["sex", "age_b", "t", "area", "ident", "size_b", "kids_b"]
DEPS, PER = 10, 6
START = [0.5, 0.5]
pytestmark = [pytest.mark.needs_r, pytest.mark.filterwarnings("ignore")]


@pytest.fixture(autouse=True)
def _one_thread() -> Iterator[None]:
    """Keep the small matrices of these tests on one thread: many threads are slower and crowd out other work."""
    with threadpool_limits(1):
        yield


def _r(script: str, *args: object) -> str:
    """Run one R script and return what it printed."""
    return str(run_rscript(["Rscript", str(ROOT / script), *map(str, args)]).stdout)


def _towns(seed: int = 5) -> pd.DataFrame:
    """Return 60 made-up places in 10 departments, with a slope of `a` that differs by department."""
    r = np.random.default_rng(seed)
    code = np.repeat(np.arange(1, DEPS + 1), PER)
    d = pd.DataFrame({"muni_2002": code * 100 + np.tile(np.arange(1, PER + 1), DEPS), "departamento": code})
    d["a"], d["b"] = r.normal(size=len(d)), r.normal(size=len(d)) + 0.4
    d["n"] = r.integers(400, 4000, len(d))
    eta = -2.4 + (0.4 + r.normal(0, 0.3, DEPS)[code - 1]) * d["a"] - 0.25 * d["b"]
    d["y"] = r.binomial(d["n"], expit(eta + r.normal(0, 0.5, DEPS)[code - 1] + r.normal(0, 0.55, len(d))))
    return d


def _edges(d: pd.DataFrame) -> pd.DataFrame:
    """Return a neighbour list: a ring and some shortcuts, one at exactly 100 km, and links that must be dropped."""
    m = d["muni_2002"].tolist()
    rows = [(a, b, 20.0) for a, b in zip(m, m[1:] + m[:1], strict=True)] + [
        (m[i], m[i + 9], 55.5) for i in range(0, 50, 7)
    ]
    rows += [(m[3], m[30], 100.0), (m[5], m[40], 100.5), (m[8], m[50], 260.0), (m[2], 9999, 12.0), (9999, m[4], 12.0)]
    return pd.DataFrame(rows, columns=["muni_a", "muni_b", "km"])


def _mapped(d: pd.DataFrame) -> pd.DataFrame:
    """Return the same places with a clear neighbour effect in their counts, so that the map's SD is well defined."""
    r = np.random.default_rng(11)
    block = mm.map_block(d["muni_2002"].tolist(), _links(_edges(d), d["muni_2002"].tolist()))
    eta = -2.4 + 0.4 * d["a"] - 0.25 * d["b"] + 0.9 * block @ r.normal(size=block.shape[1]) + r.normal(0, 0.25, len(d))
    return d.assign(y=r.binomial(d["n"], expit(eta + r.normal(0, 0.4, DEPS)[d["departamento"] - 1])))


def _links(e: pd.DataFrame, towns: list[int]) -> list[tuple[int, int]]:
    """Return the links that count: both ends in the data, at most 100 km."""
    ok = (e["km"] <= 100) & e["muni_a"].isin(towns) & e["muni_b"].isin(towns)
    return list(zip(e.loc[ok, "muni_a"], e.loc[ok, "muni_b"], strict=True))


def _data(
    d: pd.DataFrame,
    terms: list[str],
    extra: list[np.ndarray] | None = None,
    family: str = "binomial",
    muni: bool = True,
) -> mm.Data:
    """Return the model of most scripts: the terms, a department effect, then a municipality effect and any others."""
    blocks = [mm.one_hot(d["departamento"].to_numpy()), *([np.eye(len(d))] if muni else []), *(extra or [])]
    x = np.column_stack([np.ones(len(d)), d[terms]])
    return mm.Data(d["y"].to_numpy(float), d["n"].to_numpy(float), x, blocks, family)


def _se(fit: mm.Fit) -> np.ndarray:
    """Return the standard errors."""
    return np.sqrt(np.diag(fit.cov))


def _expected_se(d: mm.Data, fit: mm.Fit) -> np.ndarray:
    """Return the standard errors from the expected information, as mgcv does for the negative binomial."""
    c = np.column_stack([d.x, *d.blocks])
    mu = d.n * np.exp(fit.eta)
    penalty = np.r_[
        np.zeros(d.x.shape[1]), *(np.full(b.shape[1], s**-2) for b, s in zip(d.blocks, fit.sds, strict=True))
    ]
    return np.sqrt(np.diag(np.linalg.inv(c.T @ (c * (mu * fit.theta / (mu + fit.theta))[:, None]) + np.diag(penalty))))


def _near(got: object, want: object, tol: float) -> None:
    """Fail unless every number is within tol of the second program's, relative to 1 or to its size."""
    np.testing.assert_allclose(np.asarray(got, float), np.asarray(want, float), rtol=tol, atol=tol)


def _spec(path: Path, rows: dict[str, list[str]]) -> Path:
    """Write a spec file: a name, a tab, the terms."""
    path.write_text("".join(f"{k}\t{','.join(v)}\n" for k, v in rows.items()), encoding="utf-8")
    return path


@pytest.mark.parametrize("engine", ["gam", "bam"])
def test_glmm(tmp_path: Path, engine: str) -> None:
    """src/glmm.R: coefficients, standard errors and both SDs, for two models of one file."""
    d = _towns()
    d.to_csv(tmp_path / "d.csv", index=False)
    models = {"two": ["a", "b"], "one": ["b"]}
    _r("src/glmm.R", tmp_path / "d.csv", _spec(tmp_path / "s.tsv", models), tmp_path / "o.csv", engine)
    out = pd.read_csv(tmp_path / "o.csv")
    assert out["termino"].tolist() == ["a", "b", "b"]
    assert out["modelo"].tolist() == ["two", "two", "one"]
    for name, terms in models.items():
        fit = (mm.best if engine == "gam" else mm.working)(_data(d, terms), START)
        got = out[out["modelo"] == name]
        _near(got["estimado"], fit.beta[1 : 1 + len(terms)], 2e-4)
        _near(got["ee"], _se(fit)[1 : 1 + len(terms)], 2e-4)
        _near(got[["sd_dep", "sd_muni"]].iloc[0], fit.sds, 2e-3)


def _spatial(d: pd.DataFrame, terms: list[str], e: pd.DataFrame) -> tuple[mm.Fit, np.ndarray, int]:
    """Return the fit with the neighbour effect, that effect's value at each place, and where its columns start."""
    block = mm.map_block(d["muni_2002"].tolist(), _links(e, d["muni_2002"].tolist()))
    fit = mm.best(_data(d, terms, [block]), [0.5, 0.4, 0.4])
    first = 1 + len(terms) + DEPS + len(d)
    return fit, block @ fit.beta[first:], first


def test_glmm_pred(tmp_path: Path) -> None:
    """src/glmm_pred.R: the fixed part and the variance of held-out places."""
    d = _mapped(_towns())
    e = _edges(d)
    te = pd.DataFrame(
        {"muni_2002": [9901, 9902, 9903], "departamento": 99, "a": [0.3, -1.2, 2.0], "b": [0.0, 1.0, -0.7]}
    )
    for name, t in (("tr", d), ("te", te), ("e", e)):
        t.to_csv(tmp_path / f"{name}.csv", index=False)
    _r("src/glmm_pred.R", *(tmp_path / f"{n}.csv" for n in ("tr", "te", "e", "o")), "a,b")
    out = pd.read_csv(tmp_path / "o.csv")
    fit, effect, _ = _spatial(d, ["a", "b"], e)
    x = np.column_stack([np.ones(3), te[["a", "b"]]])
    assert out["muni_2002"].tolist() == te["muni_2002"].tolist()
    _near(out["eta"], x @ fit.beta[:3], 1e-3)
    _near(
        out["var"],
        np.einsum("ij,jk,ik->i", x, fit.cov[:3, :3], x) + fit.sds[0] ** 2 + fit.sds[1] ** 2 + effect.var(ddof=1),
        3e-3,
    )


def test_spatial(tmp_path: Path) -> None:
    """src/spatial.R: each place's effect without the map, and the estimates and effective terms with it."""
    d = _mapped(_towns())
    e = _edges(d)
    shuffled = d.sample(frac=1, random_state=1)
    shuffled.to_csv(tmp_path / "d.csv", index=False)
    e.to_csv(tmp_path / "e.csv", index=False)
    _r("src/spatial.R", "re", tmp_path / "d.csv", tmp_path / "e.csv", tmp_path / "re.csv", "a,b")
    re = pd.read_csv(tmp_path / "re.csv")
    plain = mm.best(_data(d, ["a", "b"]), START)
    assert re["muni_2002"].tolist() == d["muni_2002"].tolist()
    _near(re["re"], plain.beta[3 + DEPS :], 1e-3)
    _r("src/spatial.R", "sens", tmp_path / "d.csv", tmp_path / "e.csv", tmp_path / "s.csv", "a,b", "made up")
    out = pd.read_csv(tmp_path / "s.csv")
    fit, _, first = _spatial(d, ["a", "b"], e)
    assert out["termino"].tolist() == ["a", "b"]
    assert set(out["modelo"]) == {"made up"}
    _near(out["estimado"], fit.beta[1:3], 1e-3)
    _near(out["ee"], _se(fit)[1:3], 1e-3)
    _near(out["edf_espacial"], [fit.edf[first:].sum()] * 2, 2e-2)


def _people(seed: int = 3) -> pd.DataFrame:
    """Return made-up cells of Part 4: 60 places, seven traits, twelve municipal inputs."""
    r = np.random.default_rng(seed)
    dep = np.repeat(np.arange(1, DEPS + 1), PER)
    town = pd.DataFrame({"muni_2002": dep * 100 + np.tile(np.arange(1, PER + 1), DEPS), "dep": dep})
    for v in INPUTS:
        town[v] = r.normal(size=len(town))
    town["u"] = r.normal(0, 0.6, DEPS)[dep - 1] + r.normal(0, 0.5, len(town))
    town["u"] += (0.3 + r.normal(0, 0.4, DEPS)[dep - 1]) * town["Education"]
    slope = r.normal(0, 0.35, DEPS)[dep - 1]
    d = town.loc[np.repeat(np.arange(len(town)), 14)].reset_index(drop=True)
    for k, levels in (
        ("sex", [1, 2]),
        ("age_b", [10, 20, 30]),
        ("t", [2008, 2016]),
        ("area", [1, 2]),
        ("ident", [1, 2, 4]),
        ("size_b", ["1-2", "3-4", "7+"]),
        ("kids_b", ["0", "3+"]),
    ):
        d[k] = r.choice(levels, len(d))
    d["py"] = r.integers(150, 900, len(d))
    woman = (d["sex"] == 2) * (-1.0 + np.repeat(slope, 14))
    eta = -3 + d["u"] + woman + 0.5 * (d["age_b"] == 20) + 0.3 * (d["t"] == 2016) + 0.4 * (d["size_b"] == "7+")
    d["ev"] = r.binomial(d["py"], expit(eta))
    return d.drop(columns="u")


def _cells(d: pd.DataFrame, slope: np.ndarray | None = None, muni: bool = True) -> tuple[mm.Data, list[str]]:
    """Return Part 4's model of these cells and the names of its fixed terms."""
    columns, names = [np.ones(len(d))], ["(Intercept)"]
    for k in KEYS:
        for v in sorted(d[k].unique())[1:]:
            columns.append((d[k] == v).to_numpy(float))
            names.append(f"{k}{v}")
    x = np.column_stack([*columns, d[INPUTS]])
    deps = mm.one_hot(d["dep"].to_numpy())
    blocks = [deps, *([mm.one_hot(d["muni_2002"].to_numpy())] if muni else [])]
    if slope is not None:
        blocks.append(deps * slope[:, None])
    return mm.Data(d["ev"].to_numpy(float), d["py"].to_numpy(float), x, blocks), names + INPUTS


@pytest.mark.parametrize("muni", [True, False])
def test_part4_glm(tmp_path: Path, muni: bool) -> None:
    """src/part4_glm.R: the held-out cells' chances, every random effect at 0."""
    d = _people()
    tr, te = d[d["dep"] != 4], d[d["dep"] == 4]
    tr.to_csv(tmp_path / "tr.csv", index=False)
    te.to_csv(tmp_path / "te.csv", index=False)
    _r(
        "src/part4_glm.R",
        *(tmp_path / n for n in ("tr.csv", "te.csv", "p.csv", "i.json")),
        str(muni).upper(),
        ",".join(KEYS),
    )
    model, _ = _cells(tr, muni=muni)
    fit = mm.working(model, START[: 1 + muni])
    _near(pd.read_csv(tmp_path / "p.csv")["p"], expit(_cells(te)[0].x @ fit.beta[: model.x.shape[1]]), 1e-4)


def test_part4_coef(tmp_path: Path) -> None:
    """src/part4_coef.R: odds ratios with their 95% intervals."""
    d = _people()
    d.to_csv(tmp_path / "tr.csv", index=False)
    _r("src/part4_coef.R", tmp_path / "tr.csv", tmp_path / "c.csv", tmp_path / "i.json", ",".join(KEYS))
    out = pd.read_csv(tmp_path / "c.csv")
    model, names = _cells(d)
    fit = mm.working(model, START)
    b, se = fit.beta[1 : len(names)], _se(fit)[1 : len(names)]
    assert out["termino"].tolist() == names[1:]
    for column, want in (
        ("estimado", b),
        ("ee", se),
        ("or", np.exp(b)),
        ("or_inf", np.exp(b - 1.96 * se)),
        ("or_sup", np.exp(b + 1.96 * se)),
    ):
        _near(out[column], want, 5e-4)


PARTS = {
    "plain": ["dep", "muni"],
    "slope": ["dep", "muni", "slope"],
    "slope_first": ["dep", "slope", "muni"],
    "spatial": ["dep", "muni", "map"],
}


@pytest.mark.parametrize(
    ("form", "family", "engine"),
    [
        ("plain", "binomial", "gam"),
        ("plain", "binomial", "bam"),
        ("plain", "poisson", "gam"),
        ("plain", "nb", "gam"),
        ("slope", "binomial", "gam"),
        ("slope_first", "binomial", "gam"),
        ("slope", "nb", "gam"),
        ("spatial", "binomial", "gam"),
    ],
)
def test_fit_audit_published(tmp_path: Path, form: str, family: str, engine: str) -> None:
    """fit-audit/published.R: every form, family and engine that it repeats."""
    d = _mapped(_towns()) if form == "spatial" else _towns()
    e = _edges(d)
    d.to_csv(tmp_path / "d.csv", index=False)
    e.to_csv(tmp_path / "e.csv", index=False)
    _r(
        "docs/checks/fit-audit/published.R",
        tmp_path / "d.csv",
        tmp_path / "o.csv",
        form,
        family,
        engine,
        tmp_path / "e.csv",
        "a,b",
    )
    out = pd.read_csv(tmp_path / "o.csv").set_index("what")
    hot = mm.one_hot(d["departamento"].to_numpy())
    extra = {
        "slope": [hot * d[["a"]].to_numpy()],
        "slope_first": [hot * d[["a"]].to_numpy()],
        "spatial": [mm.map_block(d["muni_2002"].tolist(), _links(e, d["muni_2002"].tolist()))],
    }.get(form, [])
    parts = [
        p
        for p in ["dep", "muni", *(["slope"] if "slope" in form else ["map"] if extra else [])]
        if not (family == "nb" and p == "muni")
    ]
    model = _data(d, ["a", "b"], extra, family, muni=family != "nb")
    fit = (mm.best if engine == "gam" else mm.working)(model, [0.5] * len(parts))
    se = _expected_se(model, fit) if family == "nb" else _se(fit)
    _near(out.loc[["b:(Intercept)", "b:a", "b:b"], "value"], fit.beta[:3], 1e-3)
    _near(out.loc[["b:(Intercept)", "b:a", "b:b"], "se"], se[:3], 2e-3)
    for p, s in zip(parts, fit.sds, strict=True):
        if p != "map":  # mgcv scales the map's SD by its own constant
            _near(out.loc[f"sd:{p}", "value"], s, 6e-3)
    assert [w for w in out.index if w.startswith("sd:")] == [f"sd:{p}" for p in PARTS[form] if p in parts]
    assert out.loc["converged", "value"] == 1
    if engine == "gam" and form != "spatial":
        _near(out.loc["reml", "value"], fit.score, 1e-5)
    if family == "nb":
        _near(out.loc["theta", "value"], fit.theta, 5e-3)


@pytest.mark.parametrize(("left_out", "slope"), [("0", "none"), ("3,7", "mujer"), ("2", "Education")])
def test_fit_audit_part4(tmp_path: Path, left_out: str, slope: str) -> None:
    """fit-audit/part4_published.R: coefficients, errors and SDs without some departments, with a slope or not."""
    d = _people()
    d.to_csv(tmp_path / "d.csv", index=False)
    _r("docs/checks/fit-audit/part4_published.R", tmp_path / "d.csv", tmp_path / "o.csv", left_out, slope)
    out = pd.read_csv(tmp_path / "o.csv").set_index("what")
    kept = d[~d["dep"].isin([int(v) for v in left_out.split(",")])]
    by = {"none": None, "mujer": (kept["sex"] == 2).to_numpy(float)}.get(slope, kept["Education"].to_numpy(float))
    model, names = _cells(kept, by)
    fit = mm.working(model, [0.5, 0.5, 0.3][: len(model.blocks)])
    _near(out.loc[[f"b:{n}" for n in names], "value"], fit.beta[: len(names)], 5e-4)
    _near(out.loc[[f"b:{n}" for n in names], "se"], _se(fit)[: len(names)], 5e-4)
    _near(out.loc[[f"sd:{p}" for p in ("dep", "muni", "slope")[: len(fit.sds)]], "value"], fit.sds, 3e-3)


def test_cluster_slopes(tmp_path: Path) -> None:
    """cluster-intervals/slopes.R: the first term with a slope that differs by department."""
    d = _towns()
    d.to_csv(tmp_path / "d.csv", index=False)
    models = {"x": ["a", "b"], "y": ["b", "a"]}
    _r(
        "docs/checks/cluster-intervals/slopes.R",
        tmp_path / "d.csv",
        _spec(tmp_path / "s.tsv", models),
        tmp_path / "o.csv",
    )
    out = pd.read_csv(tmp_path / "o.csv")
    assert out["termino"].tolist() == ["a", "b"]
    for i, terms in enumerate(models.values()):
        by = mm.one_hot(d["departamento"].to_numpy()) * d[[terms[0]]].to_numpy()
        fit = mm.best(_data(d, terms, [by]), [0.5, 0.5, 0.3])
        _near(out.loc[i, ["estimado", "ee"]], [fit.beta[1], _se(fit)[1]], 2e-3)
        _near(out.loc[i, "sd_pendiente"], fit.sds[2], 1e-2)


@pytest.mark.parametrize(("left_out", "slope"), [("0", "none"), ("5", "mujer")])
def test_cluster_part4_fit(tmp_path: Path, left_out: str, slope: str) -> None:
    """cluster-intervals/part4_fit.R: the coefficients without one department, and the slope's SD."""
    d = _people()
    d.to_csv(tmp_path / "d.csv", index=False)
    _r(
        "docs/checks/cluster-intervals/part4_fit.R",
        tmp_path / "d.csv",
        tmp_path / "o.csv",
        ",".join(KEYS),
        left_out,
        slope,
    )
    out = pd.read_csv(tmp_path / "o.csv")
    kept = d[d["dep"] != int(left_out)]
    model, names = _cells(kept, None if slope == "none" else (kept["sex"] == 2).to_numpy(float))
    fit = mm.working(model, [0.5, 0.5, 0.3][: len(model.blocks)])
    assert out["termino"].tolist() == names[1:]
    _near(out["estimado"], fit.beta[1 : len(names)], 5e-4)
    _near(out["ee"], _se(fit)[1 : len(names)], 5e-4)
    if slope == "none":
        assert out["sd_pendiente"].isna().all()
    else:
        _near(out["sd_pendiente"], fit.sds[2], 3e-3)


def _study_files(tmp_path: Path, d: pd.DataFrame) -> list[Path]:
    """Write the inputs and, in another order, the study's table with the counts."""
    d[["muni_2002", "departamento", "a", "b"]].to_csv(tmp_path / "x.csv", index=False)
    raw = d[["muni_2002", "departamento", "y", "n"]].rename(columns={"y": "count", "n": "base_col"})
    raw["a1__poblacion_total"] = raw["base_col"] * 3
    raw.sample(frac=1, random_state=2).to_csv(tmp_path / "raw.csv", index=False)
    return [tmp_path / "x.csv", tmp_path / "raw.csv"]


@pytest.mark.parametrize(
    ("form", "family"),
    [("plain", "poisson"), ("plain", "binomial"), ("plain", "nb"), ("slope", "poisson"), ("spatial", "poisson")],
)
def test_people_addendum(tmp_path: Path, form: str, family: str) -> None:
    """people-target/addendum.R: estimates, the slope's SD, the map's effective terms and the overdispersion."""
    d = _mapped(_towns()) if form == "spatial" else _towns()
    e = _edges(d)
    e.to_csv(tmp_path / "e.csv", index=False)
    files = _study_files(tmp_path, d)
    spec = _spec(tmp_path / "s.tsv", {"m": ["a", "b"]})
    _r(
        "docs/checks/people-target/addendum.R",
        form,
        *files,
        spec,
        tmp_path / "o.csv",
        family,
        "count",
        "base_col",
        tmp_path / "e.csv",
    )
    out = pd.read_csv(tmp_path / "o.csv")
    extra = {
        "slope": [mm.one_hot(d["departamento"].to_numpy()) * d[["a"]].to_numpy()],
        "spatial": [mm.map_block(d["muni_2002"].tolist(), _links(e, d["muni_2002"].tolist()))],
    }.get(form, [])
    model = _data(d, ["a", "b"], extra, family, muni=family != "nb")
    fit = mm.best(model, [0.5] * len(model.blocks))
    _near(out["estimado"], fit.beta[1:3], 2e-3)
    _near(out["ee"], (_expected_se(model, fit) if family == "nb" else _se(fit))[1:3], 3e-3)
    mu = model.n * (expit(fit.eta) if family == "binomial" else np.exp(fit.eta))
    spread = {"binomial": mu * (1 - mu / model.n), "poisson": mu, "nb": mu + mu**2 / fit.theta}[family]
    _near(out["suma_pearson"], ((model.y - mu) ** 2 / spread).sum(), 2e-2)
    _near(out["gl_residual"], len(d) - fit.edf.sum(), 2e-2)
    if form == "slope":
        _near(out["sd_pendiente"], fit.sds[2], 2e-2)
    if form == "spatial":
        _near(out["edf_espacial"], fit.edf[3 + DEPS + len(d) :].sum(), 2e-2)
    if family == "nb":
        _near(out["theta"], fit.theta, 1e-2)


def test_people_addendum_planted(tmp_path: Path) -> None:
    """people-target/addendum.R on its own planted counts: the planted effects, -0.3 and 0.1, come back."""
    d = pd.concat(
        [
            _towns(s).assign(
                muni_2002=lambda t, s=s: t["muni_2002"] + 10000 * s,
                departamento=lambda t, s=s: t["departamento"] + 100 * s,
            )
            for s in range(4)
        ],
        ignore_index=True,
    )
    d["n"] *= 20
    spec = _spec(tmp_path / "s.tsv", {f"m#{i}": ["a", "b"] for i in range(1, 9)})
    _r(
        "docs/checks/people-target/addendum.R",
        "slope",
        *_study_files(tmp_path, d),
        spec,
        tmp_path / "o.csv",
        "nb",
        "planted",
        "base_col",
        "none",
    )
    out = pd.read_csv(tmp_path / "o.csv")
    mean = out.groupby("termino")[["estimado", "sd_pendiente", "theta"]].mean()
    assert mean.loc["a", "estimado"] == pytest.approx(-0.3, abs=0.06)
    assert mean.loc["b", "estimado"] == pytest.approx(0.1, abs=0.05)
    assert mean.loc["a", "sd_pendiente"] == pytest.approx(0.24, abs=0.06)
    assert mean.loc["a", "theta"] == pytest.approx(1.5, abs=0.2)


@pytest.mark.parametrize("engine", ["gam", "bam"])
def test_people_fit(tmp_path: Path, engine: str) -> None:
    """people-target/people.R, real counts: the Poisson model with its offset."""
    d = _towns()
    spec = _spec(tmp_path / "s.tsv", {"m": ["a", "b"]})
    _r(
        "docs/checks/people-target/people.R",
        "fit",
        *_study_files(tmp_path, d),
        spec,
        tmp_path / "o.csv",
        "count",
        "base_col",
        engine,
    )
    out = pd.read_csv(tmp_path / "o.csv")
    fit = (mm.best if engine == "gam" else mm.working)(_data(d, ["a", "b"], family="poisson"), START)
    _near(out["estimado"], fit.beta[1:3], 5e-4)
    _near(out["ee"], _se(fit)[1:3], 1e-3)
    _near(out[["sd_dep", "sd_muni"]].iloc[0], fit.sds, 3e-3)


def test_people_diagnostics(tmp_path: Path) -> None:
    """people-target/people.R, the residual checks: each figure by its own formula, the simulated ones by new draws."""
    d = _towns()
    e = _edges(d)
    e.to_csv(tmp_path / "e.csv", index=False)
    spec = _spec(tmp_path / "s.tsv", {"m": ["a", "b"]})
    _r(
        "docs/checks/people-target/people.R",
        "diag",
        *_study_files(tmp_path, d),
        spec,
        tmp_path / "o.csv",
        "count",
        "base_col",
        tmp_path / "e.csv",
    )
    out = pd.read_csv(tmp_path / "o.csv").iloc[0]
    model = _data(d, ["a", "b"], family="poisson")
    fit, bare = mm.best(model, START), mm.best(_data(d, ["a", "b"], family="poisson", muni=False), [0.5])
    for name, f in (("dispersion_sin_efecto_muni", bare), ("dispersion_con_efecto_muni", fit)):
        mu = model.n * np.exp(f.eta)
        _near(out[name], ((model.y - mu) ** 2 / mu).sum() / (len(d) - f.edf.sum()), 2e-2)
    u = fit.beta[3 + DEPS :]
    rest = fit.eta - u
    z = (u - u.mean()) / u.std(ddof=1)
    _near(out["shapiro_p"], stats.shapiro(u).pvalue, 1e-2)
    _near(out["asimetria"], (z**3).mean(), 1e-2)
    assert out["mas_de_3_sd"] == (abs(z) > 3).sum()
    _near(out["rho_efecto_ajustado"], stats.spearmanr(u, rest).statistic, 5e-3)
    _near(out["rho_abs_efecto_poblacion"], stats.spearmanr(abs(u), d["n"]).statistic, 5e-3)
    towns = d["muni_2002"].tolist()
    w = np.zeros((len(d), len(d)))
    for a, b in _links(e, towns):
        w[towns.index(a), towns.index(b)] = w[towns.index(b), towns.index(a)] = 1
    w /= w.sum(1, keepdims=True)
    c = u - u.mean()
    _near(out["moran_i"], c @ w @ c / (c @ c), 5e-3)
    r = np.random.default_rng(1)
    shuffles = [(s := r.permutation(c)) @ w @ s / (c @ c) for _ in range(4000)]
    assert out["moran_p"] == pytest.approx(np.mean(np.array(shuffles) >= c @ w @ c / (c @ c)), abs=0.05)
    sims = r.poisson(model.n * np.exp(rest + r.normal(0, fit.sds[1], (4000, len(d)))))
    low, same = (sims < model.y).mean(0), (sims == model.y).mean(0)
    pit = low + 0.5 * same
    assert out["dentro_50"] == pytest.approx(((pit > 0.25) & (pit < 0.75)).mean(), abs=0.07)
    assert out["dentro_90"] == pytest.approx(((pit > 0.05) & (pit < 0.95)).mean(), abs=0.05)
    assert out["ks_p"] == pytest.approx(stats.kstest(pit, "uniform").pvalue, abs=0.15)
    free = mm.working(_data(d.assign(log_base=np.log(d["n"])), ["a", "b", "log_base"], family="poisson"), START)
    _near(out[["propio_1_base_libre", "exceso_log_base"]], free.beta[[1, 3]], 2e-3)
    _near(out["ee_exceso"], _se(free)[3], 2e-3)


@pytest.mark.parametrize("mode", ["plant", "engine"])
def test_people_planted(tmp_path: Path, mode: str) -> None:
    """people-target/people.R on planted counts: the truth is written beside an estimate that lies near it."""
    d = pd.concat(
        [
            _towns(s).assign(
                muni_2002=lambda t, s=s: t["muni_2002"] + 10000 * s,
                departamento=lambda t, s=s: t["departamento"] + 100 * s,
            )
            for s in range(4)
        ],
        ignore_index=True,
    )
    spec = _spec(tmp_path / "s.tsv", {"Geography": ["a", "b"], "Other": ["b", "a"]})
    _r(
        "docs/checks/people-target/people.R",
        mode,
        *_study_files(tmp_path, d),
        spec,
        tmp_path / "o.csv",
        "1:6",
        "77",
        "0.3",
        "TRUE",
    )
    out = pd.read_csv(tmp_path / "o.csv")
    assert out.groupby(["modelo", "termino"])["verdad"].first().to_dict() == {
        ("Geography", "a"): 0.3,
        ("Geography", "b"): -0.3,
        ("Other", "b"): 0.3,
    }
    assert sorted(out["rep"]) == sorted([1, 2, 3, 4, 5, 6] * 3)
    gap = out.assign(gap=out["estimado"] - out["verdad"]).groupby(["modelo", "termino"])["gap"].mean()
    assert gap.abs().max() < 0.06
    assert out["sd_dep"].mean() == pytest.approx(0.4, abs=0.07)
    assert out["sd_muni"].mean() == pytest.approx(0.5, abs=0.05)
    _near(out["ee"].mean(), 0.5 / np.sqrt(len(d)), 1.5e-2)
    if mode == "engine":
        _near(out["estimado_gam"], out["estimado"], 2e-2)
        _near(out["ee_gam"], out["ee"], 1e-2)


def _write_rows(path: Path) -> None:
    """Write the table that neighbour-intervals/second_fit.R completes: one row by another program and a stale one."""
    columns = [
        "condition",
        "program",
        "estimate",
        "se",
        "sd_municipality",
        "sd_department",
        "sd_neighbours",
        "sd_slope",
    ]
    pd.DataFrame(
        [["a", "own", 1, 1, 1, 1, 1, 1], ["a", "mgcv, full Laplace REML", 9, 9, 9, 9, 9, 9]], columns=columns
    ).to_csv(path, index=False)


def test_neighbour_second_fit(tmp_path: Path) -> None:
    """neighbour-intervals/second_fit.R: the neighbours' columns and the department slopes under one penalty each."""
    d = _towns()
    near = mm.map_block(d["muni_2002"].tolist(), _links(_edges(d), d["muni_2002"].tolist()))
    d.to_csv(tmp_path / "frame.csv", index=False)
    np.savetxt(tmp_path / "root.csv", near, delimiter=",")
    (tmp_path / "terms_a.txt").write_text("a\nb\n", encoding="utf-8")
    _write_rows(tmp_path / "rows.csv")
    _r("docs/checks/neighbour-intervals/second_fit.R", tmp_path, tmp_path / "rows.csv")
    out = pd.read_csv(tmp_path / "rows.csv")
    assert out["program"].tolist() == ["own", "mgcv, full Laplace REML"]
    fit = mm.best(
        _data(d, ["a", "b"], [near, mm.one_hot(d["departamento"].to_numpy()) * d[["a"]].to_numpy()]),
        [0.5, 0.4, 0.4, 0.3],
    )
    got = out.iloc[1]
    _near(got[["estimate", "se"]], [fit.beta[1], _se(fit)[1]], 3e-3)
    _near(got[["sd_department", "sd_municipality", "sd_neighbours", "sd_slope"]], fit.sds, 2e-2)
    numbers = got.iloc[2:].astype(float)
    assert (numbers == numbers.round(4)).all()
    assert (numbers != numbers.round(3)).any()


def test_holm_second_fit(tmp_path: Path) -> None:
    """holm-spread/second_fit.R: one spread shared by two sets of department slopes."""
    d = _towns()
    hot = mm.one_hot(d["departamento"].to_numpy())
    frame = d.rename(columns={"a": "v_a", "b": "v_b"}).assign(f_c=np.random.default_rng(4).normal(size=len(d)))
    frame.to_csv(tmp_path / "f.csv", index=False)
    _r("docs/checks/holm-spread/second_fit.R", tmp_path / "f.csv", tmp_path / "o.csv")
    out = pd.read_csv(tmp_path / "o.csv").set_index("component")
    block = np.column_stack([hot * frame[[v]].to_numpy() for v in ("v_a", "v_b")])
    fit = mm.best(_data(frame, ["v_a", "v_b", "f_c"], [block]), [0.5, 0.5, 0.3])
    _near(out.loc[["department", "municipality", "department slopes"], "sd"], fit.sds, 1e-2)
    _near(out["criterion"], fit.score, 1e-5)
    assert out["converged"].all()


def test_history_quality(tmp_path: Path) -> None:
    """municipal-history/quality.R: the level and the SD between places with its interval; empty places are dropped."""
    d = _towns()[["muni_2002", "departamento", "y", "n"]].rename(columns={"y": "k"})
    empty = pd.DataFrame({"muni_2002": [101], "departamento": [1], "k": [0], "n": [0]})
    both = pd.concat([d.iloc[1:].assign(what="one"), empty.assign(what="one"), d.assign(what="two", k=d["k"] // 2)])
    both.to_csv(tmp_path / "c.csv", index=False)
    _r("docs/checks/municipal-history/quality.R", tmp_path / "c.csv", tmp_path / "o.csv")
    out = pd.read_csv(tmp_path / "o.csv").set_index("what")
    for what, t in (("one", d.iloc[1:]), ("two", d.assign(k=d["k"] // 2))):
        fit = mm.best(_data(t.assign(y=t["k"]), []), START)
        s, q = fit.sds[1], stats.norm.ppf(0.975) * fit.log_sd_se[1]
        _near(out.loc[what, ["level", "sd", "sd_dep"]], [fit.beta[0], s, fit.sds[0]], 3e-3)
        _near(out.loc[what, ["lo", "hi"]], [s * np.exp(-q), s * np.exp(q)], 5e-3)


@pytest.mark.parametrize("start", ["usual", "far"])
def test_second_start(tmp_path: Path, start: str) -> None:
    """fold-graph/second_start.R: model (c)'s held-out part, its variance, the criterion and the SDs."""
    d = _mapped(_towns())
    e = _edges(d)
    te = pd.DataFrame({"muni_2002": [9901, 9902], "departamento": 99, "a": [0.3, -1.2], "b": [0.0, 1.0]})
    for name, t in (("tr", d), ("te", te), ("e", e)):
        t.to_csv(tmp_path / f"{name}.csv", index=False)
    _r("docs/checks/fold-graph/second_start.R", *(tmp_path / f"{n}.csv" for n in ("tr", "te", "e", "o")), "a,b", start)
    out = pd.read_csv(tmp_path / "o.csv")
    fit, effect, _ = _spatial(d, ["a", "b"], e)
    x = np.column_stack([np.ones(2), te[["a", "b"]]])
    _near(out["eta"], x @ fit.beta[:3], 1e-3)
    _near(
        out["var"],
        np.einsum("ij,jk,ik->i", x, fit.cov[:3, :3], x) + fit.sds[0] ** 2 + fit.sds[1] ** 2 + effect.var(ddof=1),
        3e-3,
    )
    _near(out[["sd_dep", "sd_muni"]].iloc[0], fit.sds[:2], 5e-3)


def test_urban_shape(tmp_path: Path) -> None:
    """urban-shape/extra.R: the working quantities, the two dispersions, and the first term beside the map."""
    d = _mapped(_towns())
    e = _edges(d)
    near = e.iloc[:-5]  # this script takes every link that it is given
    d.to_csv(tmp_path / "d.csv", index=False)
    near.to_csv(tmp_path / "e.csv", index=False)
    _r("docs/checks/urban-shape/extra.R", "work", tmp_path / "d.csv", tmp_path / "e.csv", tmp_path / "w.csv", "a,b")
    out = pd.read_csv(tmp_path / "w.csv")
    model = _data(d, ["a", "b"])
    fit = mm.best(model, START)
    p = expit(fit.eta)
    _near(out["eta"], fit.eta, 1e-3)
    _near(out["w"], fit.weight, 1e-2)
    _near(out["z"], fit.eta + (model.y - model.n * p) / fit.weight, 1e-3)
    _near(out["re"], fit.beta[3 + DEPS :], 1e-3)
    _near(out[["estimate", "sd_dep", "sd_muni"]].iloc[0], [fit.beta[1], *fit.sds], 3e-3)
    pooled = mm.at_sds(mm.Data(model.y, model.n, model.x, []), np.empty(0))
    for name, f, df in (("dispersion_pooled", pooled, len(d) - 3), ("dispersion_mixed", fit, len(d) - fit.edf.sum())):
        q = expit(f.eta)
        _near(out[name], ((model.y - model.n * q) ** 2 / (model.n * q * (1 - q))).sum() / df, 2e-2)
    _r("docs/checks/urban-shape/extra.R", "mrf", tmp_path / "d.csv", tmp_path / "e.csv", tmp_path / "m.csv", "a,b")
    got = pd.read_csv(tmp_path / "m.csv").iloc[0]
    fit, _, first = _spatial(d, ["a", "b"], near)
    _near(got.iloc[:3], [fit.beta[1], _se(fit)[1], fit.edf[first:].sum()], 2e-2)
    _near(got.iloc[:2], [fit.beta[1], _se(fit)[1]], 1e-3)


@pytest.mark.parametrize(("left_out", "slope"), [(4, "none"), (0, "mujer")])
def test_part4_variance_fit(tmp_path: Path, left_out: int, slope: str) -> None:
    """part4-variance/fit.R: SDs at the criterion's lowest point, and the coefficients, errors and chances there."""
    d = _people()
    d.to_csv(tmp_path / "d.csv", index=False)
    _r("docs/checks/part4-variance/fit.R", tmp_path / "d.csv", tmp_path / "o", left_out, slope)
    out = pd.read_csv(tmp_path / "o_coef.csv")
    kept = d[d["dep"] != left_out]
    model, names = _cells(kept, None if slope == "none" else (kept["sex"] == 2).to_numpy(float))
    sds = out.loc[0, ["sd_dep", "sd_muni", "sd_pendiente"]].to_numpy(float)[: len(model.blocks)]
    fit = mm.at_sds(model, sds, "working")
    _near(out["estimado"], fit.beta[1 : len(names)], 5e-4)
    _near(out["ee"], _se(fit)[1 : len(names)], 5e-4)
    lowest = mm.working(model, [0.5, 0.5, 0.3][: len(sds)])
    assert fit.score <= lowest.score + 0.1
    assert out["convexo"].all()
    assert out["convergio"].all()
    assert (out["ajustes"] < 50).all()
    if left_out:
        _near(
            pd.read_csv(tmp_path / "o_pred.csv")["p"],
            expit(_cells(d)[0].x[(d["dep"] == left_out).to_numpy()] @ fit.beta[: len(names)]),
            1e-4,
        )
    else:
        assert not (tmp_path / "o_pred.csv").exists()


def _resample(d: pd.DataFrame, drawn: list[int]) -> pd.DataFrame:
    """Return the departments drawn, each copy a department with places of its own."""
    parts = [
        d[d["dep"] == g].assign(dep=j, muni_2002=lambda t, j=j: t["muni_2002"] * 1000 + j) for j, g in enumerate(drawn)
    ]
    return pd.concat(parts, ignore_index=True)


@pytest.mark.parametrize("script", ["final.R", "search.R"])
@pytest.mark.parametrize("drawn", [[], [1, 2, 2, 3, 4, 5, 6, 7, 8, 9, 10, 10]])
def test_part4_variance_refits(tmp_path: Path, script: str, drawn: list[int]) -> None:
    """part4-variance/final.R and search.R: every cell's chance, from all the data or from a resample of departments."""
    d = _people()
    d.to_csv(tmp_path / "d.csv", index=False)
    pd.DataFrame({"sd_dep": [0.55, 0.1], "sd_muni": [0.45, 0.1]}).to_csv(tmp_path / "c.csv", index=False)
    extra = [",".join(map(str, drawn))] if drawn else []
    sd = 0.55
    if script == "final.R" and drawn:
        extra, sd = [*extra, "0.8"], 0.8
    said = _r(
        f"docs/checks/part4-variance/{script}", tmp_path / "d.csv", tmp_path / "c.csv", tmp_path / "p.csv", *extra
    )
    model, names = _cells(_resample(d, drawn) if drawn else d)
    if script == "search.R":
        words = said.split()
        sd = float(words[words.index("sd_dep") + 1])
        grid = np.linspace(0.2, 1.2, 101)
        scores = [mm.at_sds(model, np.array([s, 0.45]), "working").score for s in grid]
        assert sd == pytest.approx(grid[int(np.argmin(scores))], rel=0.1)
        assert words[words.index("bound") + 1] == "FALSE"
        assert words[words.index("convex") + 1] == "TRUE"
    fit = mm.at_sds(model, np.array([sd, 0.45]), "working")
    _near(pd.read_csv(tmp_path / "p.csv")["p"], expit(_cells(d)[0].x @ fit.beta[: len(names)]), 1e-4)


def test_search_rounds(tmp_path: Path) -> None:
    """part4-variance/search.R: up to four parabolas, each worked out again here, when the first guess is far off."""
    d = _people()  # with departments pulled far apart: their SD is about 1.5 and the first guess is 0.5
    before = np.log((d["ev"] + 0.5) / (d["py"] - d["ev"] + 0.5))
    chance = expit(before + 2.2 * np.linspace(-1, 1, DEPS)[d["dep"] - 1])
    d["ev"] = np.random.default_rng(1).binomial(d["py"], chance)
    d.to_csv(tmp_path / "d.csv", index=False)
    pd.DataFrame({"sd_dep": [0.55], "sd_muni": [0.45]}).to_csv(tmp_path / "c.csv", index=False)
    files = (tmp_path / n for n in ("d.csv", "c.csv", "p.csv"))
    words = _r("docs/checks/part4-variance/search.R", *files).split()
    model, _ = _cells(d)
    at, path = np.log(0.5), []
    for step in (0.4, 0.25, 0.25, 0.25):
        y = [mm.at_sds(model, np.array([np.exp(at + m * step), 0.45]), "working").score for m in (-1, 0, 1)]
        bend = (y[0] - 2 * y[1] + y[2]) / step**2
        to = at - (y[2] - y[0]) / (2 * step) / bend if bend > 0 else at + step * (int(np.argmin(y)) - 1)
        to = np.clip(to, max(at - 1, np.log(0.05)), min(at + 1, np.log(2)))
        path.append(abs(to - at))
        at = to
    assert min(path[:3]) > 0.1, "the case must need a fourth round"
    assert words[words.index("rounds") + 1] == "4"
    assert float(words[words.index("sd_dep") + 1]) == pytest.approx(
        np.exp(at), rel=0.1
    )  # bam's score stops a step earlier


LAML = """source("{code}"); d <- read.csv("{data}")
q <- laml_fit(as.matrix(d[c("a","b")]), factor(d$departamento), d$y, d$n)
write.csv(data.frame(what = c("a","b","sa","sb","vd","vm",rep("u",nrow(d))), v = c(q$b,q$se,q$var,q$u)), "{out}")"""


def test_replication_laplace(tmp_path: Path) -> None:
    """replication/laml.R: estimates, errors, both variances and every place's effect."""
    d = _towns()
    d.to_csv(tmp_path / "d.csv", index=False)
    code = LAML.format(code=CHECKS / "replication/laml.R", data=tmp_path / "d.csv", out=tmp_path / "o.csv")
    run_rscript(["Rscript", "-e", code])
    got = pd.read_csv(tmp_path / "o.csv")["v"].to_numpy()
    fit = mm.best(_data(d, ["a", "b"]), START)
    _near(got[:4], [*fit.beta[1:3], *_se(fit)[1:3]], 1e-3)
    _near(np.sqrt(got[4:6]), fit.sds, 2e-3)
    _near(got[6:], fit.beta[3 + DEPS :], 1e-3)


GP = """source("{code}"); d <- read.csv("{data}"); X <- as.matrix(d[c("a","b")]); i <- 1:45
m <- gp_fit(X[i,], d$t[i], d$v[i], 1, restarts = 4, rescale = {rescale}); p <- gp_pred(m, X[-i,])
write.csv(data.frame(v = c(m$par, p$m, p$sd)), "{out}")"""


@pytest.mark.parametrize("rescale", [True, False])
def test_replication_gaussian_process(tmp_path: Path, rescale: bool) -> None:
    """replication-2/gp.R: the likelihood's best point, the predictions and their SDs, against scikit-learn."""
    d = _towns()
    r = np.random.default_rng(2)
    d["t"] = np.sin(1.5 * d["a"]) + 0.3 * d["b"] + r.normal(0, 0.2, len(d)) - 2
    d["v"] = r.uniform(0.005, 0.03, len(d))
    d.to_csv(tmp_path / "d.csv", index=False)
    run_rscript(
        [
            "Rscript",
            "-e",
            GP.format(
                code=CHECKS / "replication-2/gp.R",
                data=tmp_path / "d.csv",
                out=tmp_path / "o.csv",
                rescale=str(rescale).upper(),
            ),
        ]
    )
    got = pd.read_csv(tmp_path / "o.csv")["v"].to_numpy()
    x, t, v = d[["a", "b"]].to_numpy(), d["t"].to_numpy(), d["v"].to_numpy()
    kernel = ConstantKernel(1.0) * RBF([1.0, 1.0], (1e-2, 1e3)) + WhiteKernel(1.0, (1e-6, 10))
    gp = GaussianProcessRegressor(
        kernel,
        alpha=v[:45] / (t[:45].var() if rescale else 1),
        normalize_y=True,
        n_restarts_optimizer=8,
        random_state=0,
    ).fit(x[:45], t[:45])
    m, sd = gp.predict(x[45:], return_std=True)
    _near(np.exp(got[:4]), np.exp(gp.kernel_.theta), 2e-2)
    _near(got[4:19], m, 2e-3)
    _near(got[19:], sd, 2e-3)
