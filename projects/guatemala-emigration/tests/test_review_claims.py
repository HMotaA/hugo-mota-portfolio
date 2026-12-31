"""The sentences corrected after the final review (F6 to F19): figures read from reports, old wording gone."""

import json
import math
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.site_findings import holm

ROOT = Path(__file__).resolve().parents[1]
MUNICIPAL = 12
LEVEL = 0.05
THIRD = 3


def text(name: str) -> str:
    """The document on one line, so a sentence is found whatever its line breaks."""
    return " ".join((ROOT / name).read_text(encoding="utf-8").replace("\n> ", "\n").split())


def report(name: str) -> pd.DataFrame:
    return pd.read_csv(ROOT / "reports" / name)


def municipal_holm(name: str) -> dict[str, float]:
    """Holm-adjusted p of the 12 municipal inputs, the last rows of a Part 4 coefficient table."""
    rows = report(name).tail(MUNICIPAL)
    p = [math.erfc(abs(e / s) / math.sqrt(2)) for e, s in zip(rows["estimado"], rows["ee"], strict=True)]
    return dict(zip(rows["termino"], holm(p), strict=True))


GONE = [
    ("README.md", "Every rule below was committed before the result"),
    ("README.md", "Every rule was committed before"),
    ("README.md", "every result was audited afterwards"),
    ("README.md", "only association that holds under every check**"),
    ("docs/model-card.md", "only urban share holds under every check |"),
    ("docs/model-card.md", "Not built yet"),
    ("docs/results-part3-households.md", "That is 97% of type 3's"),
    ("docs/results-part3-municipios.md", "A full-covariance check was not run"),
    ("docs/results-part4.md", "The other traits were not refitted"),
    ("docs/results-part4.md", "were larger than the observed ones"),
    ("docs/results-prediction.md", "vary more than the outcomes do"),
    ("docs/results-part2.md", "59 km farther"),
    ("docs/results-part3-municipios.md", "spread less than the outcomes, so large"),
    ("docs/results-part3-municipios.md", "lost more households to emigration"),
    ("docs/results-part3-households.md", "bound type 3's share between"),
    ("README.md", "could only find gains of"),
]


@pytest.mark.parametrize(("name", "old"), GONE)
def test_old_claim_is_gone(name: str, old: str) -> None:
    assert old not in text(name)


def test_sensitivity_runs_pass_only_with_their_results() -> None:
    """Row E1 said "pass" for nine days with no run behind it. Its counts must be those of the three published runs."""
    row = "| E1 " + text("docs/ds-audit-parts1-3.md").split("| E1 ", 1)[1].split("| E2 ", 1)[0]
    models, gains = (report(f"sensibilidad/{n}.csv") for n in ("modelos_tema", "comparacion"))
    runs = {"sin_divididos", "ventana_2009", "cota_superior"}
    assert set(models["corrida"]) == set(gains["corrida"]) == runs
    counts = f"{models['cambio'].sum()} of {len(models)} model rows and {gains['cambio'].sum()} of {len(gains)} gains"
    assert row.startswith("| E1 promised sensitivity runs | pass since 2026-12-26")
    assert counts in row
    findings = {"dist_frontera_mx_km", "Urban__urbana", "emig_previa_1992_2002_pct", "Education"}
    held = models[models["termino"].isin(findings) & ~models["modelo"].str.endswith("directo")]
    assert set(held["termino"]) == findings
    assert not held["cambio"].any()
    assert not gains["supera_b"].any()


def ratio_as_words(ratio: str) -> str:
    """Return the pattern of the ratio told as a ratio: "2.1 times", "ratio of 2.1", "ratio is 2.1"."""
    return rf"(?<![\d.]){re.escape(ratio)}(?:\d)? times|\bratio\W+(?:\w+\W+){{0,3}}{re.escape(ratio)}(?!\.?\d\d)"


def bare_ratios(page: str, ratio: str, interval: str) -> list[str]:
    """Return each place that tells the ratio without its interval in the 500 characters after it."""
    told = re.finditer(ratio_as_words(ratio), page)
    return [page[m.start() : m.end() + 40] for m in told if interval not in page[m.end() : m.end() + 500]]


def test_a_bare_ratio_is_seen() -> None:
    told = "one had 2.1 times the other's share (95% interval 0.91 to 3.61)."
    assert bare_ratios(told, "2.1", "0.91 to 3.61") == []
    assert len(bare_ratios(f"It is 2.1 times as often. {'x' * 500} {told}", "2.1", "0.91 to 3.61")) == 1
    assert len(bare_ratios(f"{told} {'x' * 500} The ratio is 2.1 here.", "2.1", "0.91 to 3.61")) == 1
    assert bare_ratios("12.1 times; a share of 2.1%", "2.1", "0.91 to 3.61") == []


@pytest.mark.parametrize("name", ["README.md", "docs/model-card.md", "docs/results-part3-municipios.md"])
def test_type_ratio_never_stands_without_its_interval(name: str) -> None:
    r = json.loads((ROOT / "reports/tipos_municipios/razon.json").read_text(encoding="utf-8"))
    ratio, interval = f"{r['razon']:.1f}", f"{r['ic'][0]} to {r['ic'][1]}"
    assert re.search(ratio_as_words(ratio), text(name))
    assert bare_ratios(text(name), ratio, interval) == []
    if name.startswith("docs/results"):
        assert f"{r['tipo_2_mayor']} of the {r['departamentos_con_ambos']} departments" in text(name)


def test_urban_share_in_part4_is_the_corrected_one() -> None:
    published = municipal_holm("probabilidades/coeficientes.csv")["Urban__urbana"]
    fixed = municipal_holm("../docs/checks/part4-variance/coeficientes_modelo.csv")["Urban__urbana"]
    assert published > LEVEL > fixed
    for name in ("README.md", "docs/model-card.md"):
        assert f"p = {fixed:.3f}" in text(name)
    assert f"this said p = {published:.2f}" in text("README.md")


def test_part4_without_the_add_back() -> None:
    doc = text("docs/results-part4.md")
    terms = report("robustez/sin_reagregar_coeficientes.csv").set_index("termino")["or"]
    full = report("probabilidades/coeficientes.csv").set_index("termino")["or"]
    others = [t for t in terms.index if not t.startswith(("size_", "kids_"))]
    assert f"All {len(terms)} terms were refitted in that run, {len(others)} of them not about size" in doc
    assert f"25\u201329 is {terms['age_b25']:.2f} without the add-back, against {full['age_b25']:.2f} with it" in doc
    rows = pd.read_csv(ROOT / "docs/checks/part4-robustness/coeficientes.csv")
    fixed = rows[rows["ajuste"] == "corregido"].dropna(subset=["holm"]).set_index(["corrida", "termino"])["holm"]
    without, main = fixed["sin"], fixed["main"]
    assert len(without) == len(main) == 12
    assert f"(p = {without['Housing']:.2f} without it)" in doc
    assert f"(p = {main['Services']:.2f})" in doc
    assert f"(p = {without['Services']:.3f})" in doc
    both = {"emig_previa_1992_2002_pct", "Education", "Farm", "Urban__urbana"}
    assert set(without.index[without < LEVEL]) == set(main.index[main < LEVEL]) == both


def test_bounding_run_raises_every_rate() -> None:
    """We had published that some groups fell; the corrected run says none does."""
    rates = pd.read_csv(ROOT / "docs/checks/part4-robustness/razones.csv")
    run = rates[rates["corrida"] == "b"]
    assert run["publicado_min"].min() < 0.9
    assert run["corregido_min"].min() > 1
    assert round(run["corregido_max"].max(), 2) == 1.17
    assert "every published rate rises, by 1% to 17%" in text("docs/results-part4.md")


def test_share_of_type_3_without_an_emigrant() -> None:
    doc = text("docs/results-part3-households.md")
    shares = report("tipos_hogares/cuotas.csv")
    assert (shares.select_dtypes("number") == 464597).any().any()
    main = shares[(shares["corrida"] == "principal") & (shares["tipo"] == THIRD)].iloc[0]
    assert f"{100 * 419025 / 464597:.0f}% (419,025, below) had none by that same upper-bound test" in doc
    assert f"{100 * (1 - main['cuota']):.0f}% by the main definition" in doc
    assert round(1 - main["cuota_sup"], 2) == round(419025 / 464597, 2)


def test_border_distance_per_within_department_spread() -> None:
    d = pd.read_csv(ROOT / "data/derived/dataset_dev.csv")[["muni_2002", "departamento"]].merge(
        pd.read_csv(ROOT / "data/derived/geo_2002.csv")[["muni_2002", "dist_frontera_mx_km"]], on="muni_2002"
    )
    km = d["dist_frontera_mx_km"]
    within = km - km.groupby(d["departamento"]).transform("mean")
    sd = math.sqrt((within**2).sum() / (len(d) - d["departamento"].nunique()))
    m = report("part2_models.csv")
    row = m[(m["termino"] == "dist_frontera_mx_km") & ~m["modelo"].str.endswith("_directo")].iloc[0]
    lower = 100 * (1 - math.exp(row["estimado"] * sd / km.std()))
    doc = text("docs/results-part2.md")
    assert f"{sd:.0f} km farther from the Mexican border has about {lower:.0f}% lower odds" in doc
    assert f"{sd:.1f} km is the spread within a department" in doc


def test_site_units_of_the_two_rows() -> None:
    d = pd.read_csv(ROOT / "data/derived/dataset_dev.csv")
    geo = pd.read_csv(ROOT / "data/derived/geo_2002.csv").set_index("muni_2002")
    km = geo.loc[d["muni_2002"], "dist_frontera_mx_km"]
    urban = 100 * d["a1__urbana"] / d["a1__poblacion_total"]
    site = text("site/src/findings/FindingsList.tsx")
    assert f"{km.std(ddof=0):.1f} km for the border distance, {urban.std(ddof=0):.1f} points" in site


def test_urban_share_per_within_department_spread() -> None:
    d = pd.read_csv(ROOT / "data/derived/dataset_dev.csv")
    u = 100 * d["a1__urbana"] / d["a1__poblacion_total"]
    within = u - u.groupby(d["departamento"]).transform("mean")
    sd = math.sqrt((within**2).sum() / (len(d) - d["departamento"].nunique()))
    m = report("part2_models.csv")
    row = m[(m["termino"] == "Urban__urbana") & ~m["modelo"].str.endswith("_directo")].iloc[0]
    lower = 100 * (1 - math.exp(row["estimado"] * round(sd) / u.std()))  # for the rounded gap the sentence states
    for name in ("README.md", "docs/results-part2.md"):
        assert f"{sd:.0f}-point higher urban share" in text(name)
        assert f"about {lower:.0f}% lower odds" in text(name)


def test_predictions_vary_less_than_outcomes() -> None:
    shown = report("gap_map.csv").dropna(subset=["y"])["muni_2002"]
    t = pd.read_csv(ROOT / "data/derived/target_2018_dev.csv").set_index("muni_2002").loc[lambda x: x.index.isin(shown)]
    y, n = t["hogares_emig_2008_2018"], t["hogares"]
    outcome = float(np.log(y / (n - y)).std())
    p = report("prediccion/predicciones.csv")
    p = p[p["muni_2002"].isin(shown) & p["modelo"].isin(["c", "d", "e_lineal"])]
    spread = np.log(p["pred"] / (1 - p["pred"])).groupby(p["modelo"]).std()
    assert spread.max() < outcome
    doc = text("docs/results-prediction.md")
    assert f"{spread.min():.2f} to {spread.max():.2f} against {outcome:.2f} on that scale" in doc
    assert f"over the {len(t)} municipalities whose count is shown" in doc


def test_diagram_checks_are_told() -> None:
    d = report("dag_checks.csv")
    first, second = (d[d["ronda"] == k]["estado"].value_counts() for k in (1, 2))
    doc = text("docs/results-part2.md")
    assert f"Of {first.sum()} implied independences, {first['falla']} failed after a Holm adjustment" in doc
    assert f"{first['no informativa']} could not be judged with so few departments and {first['pasa']} passed" in doc
    assert second.to_dict() == {"no informativa": second.sum()}
    assert f"second round all {second.sum()} were uninformative" in doc


def test_assistant_bars_in_the_readme_and_card() -> None:
    m = json.loads((ROOT / "results/agent/sealed.json").read_text(encoding="utf-8"))["metrics"]
    missed = [k for k, v in m.items() if not v["pass"]]
    assert missed == ["numeric_exact", "citation", "wording_violations", "schema_valid"]
    for name in ("README.md", "docs/model-card.md"):
        for share in ("29 of 40", "35 of 45", "1 violation", "75 of 80"):
            assert share in text(name)


def test_readme_credits_the_boundary_sources() -> None:
    licences = text("data/geo/LICENSES.md")
    credit = "geoBoundaries (Runfola et al. 2020), from CONRED and OCHA, CC BY 3.0 IGO"
    assert credit in licences
    assert credit in text("README.md")


def test_flagged_but_hidden_municipalities() -> None:
    g = report("gap_map.csv")
    flagged = g[g["marca"] != "ninguno"]
    assert f"hides {flagged['y'].isna().sum()} of the {len(flagged)}" in text("README.md")
