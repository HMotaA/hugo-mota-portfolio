"""Part 2's intervals by department: the words in the docs and on the site follow the numbers."""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest
from scipy import stats

TABLE = Path("docs/checks/cluster-intervals/part2_departments.csv")
ROWS = {
    "Urban__urbana": "Urban share",
    "emig_previa_1992_2002_pct": "Earlier emigration 1992\u20132002",
    "Education": "Education",
    "dist_frontera_mx_km": "Distance to the Mexican border",
}


def table() -> pd.DataFrame:
    """Return the 12 coefficients by term."""
    return pd.read_csv(TABLE).set_index("termino")


def words(name: str) -> str:
    """Return a document as one line."""
    return " ".join(Path(name).read_text(encoding="utf-8").split())


def signed(value: float) -> str:
    """Return a number with two decimals, its sign written."""
    return f"{value:+.2f}".replace("-", "\u2212")


def test_estimates_are_the_published_ones() -> None:
    """The jackknife starts from the published estimates."""
    p = pd.read_csv("reports/part2_models.csv")
    p = p[~p["modelo"].str.endswith("_directo")].set_index("termino")["estimado"]
    t = table()
    assert len(t) == 12
    assert (t["estimado"] - p[t.index]).abs().max() < 1e-5


def test_the_four_rows_are_as_written() -> None:
    """Each row of the results table shows the computed interval, p-value and Holm value."""
    doc, t = words("docs/results-part2.md"), table()
    for term, label in ROWS.items():
        r = t.loc[term]
        jack = f"{signed(r['estimado'])} ({signed(r['ic_inf_jack'])} to {signed(r['ic_sup_jack'])})"
        p = f"{r['p_jack']:.3f}" if r["p_jack"] < 0.1 else f"{r['p_jack']:.2f}"
        end = "|"
        if term != "emig_previa_1992_2002_pct":
            end = f"| {signed(r['pendiente_aleatoria'])} ({signed(r['ic_inf_pa'])} to {signed(r['ic_sup_pa'])}) |"
        row = doc[doc.index(f"| {label} |", doc.index("## If a slope may differ by department")) :]
        assert row[: row.index(" | ", row.index(jack))].endswith(jack)
        assert f"{jack} | {p} | {r['holm_jack']:.2f} {end}" in row[:250]


def test_the_verdicts_follow_the_numbers() -> None:
    """None survives Holm, no sign flips among the four, and which intervals exclude 0."""
    t = table()
    four = t.loc[list(ROWS)]
    assert (t["holm_jack"] >= 0.05).all()
    assert (four["min_sin_un_dep"] * four["max_sin_un_dep"] > 0).all()
    jack = four["ic_inf_jack"] * four["ic_sup_jack"] > 0
    slope = four["ic_inf_pa"] * four["ic_sup_pa"] > 0
    assert jack.tolist() == [True, True, False, False]
    assert slope.tolist() == [True, False, False, True]
    r = t.loc["emig_previa_1992_2002_pct"]
    low, p = r["estimado"] - stats.t.ppf(0.975, 12) * r["ee_jack"], 2 * stats.t.sf(r["estimado"] / r["ee_jack"], 12)
    assert -0.005 < low < 0
    assert f"its lower end reaches 0.00 and p = {p:.4f}" in words("docs/results-part2.md")
    site = "site/src/findings/FindingsList.tsx"
    assert "none passes the correction for many tests" in words(site)  # the site's words for Holm
    for name in ("README.md", "docs/model-card.md", site):
        assert name == site or "none survives Holm" in words(name)
        assert "holds under every Part 2 check" not in words(name)


def test_sex_differs_by_department() -> None:
    """Part 4's crude odds ratio of women against men runs over the range the results doc gives."""
    g = pd.read_csv("reports/probabilidades/cruce_8.csv").set_index(["sex", "dep"])
    odds = g["eventos"] / (g["persona_anios"] - g["eventos"])
    ratio = odds.loc[2] / odds.loc[1]
    assert (ratio.idxmin(), ratio.idxmax()) == (7, 1)
    text = f"runs from {ratio.min():.2f} in department 7 to {ratio.max():.2f} in department 1"
    assert text in words("docs/results-part4.md")


def test_baseline_against_the_national_rate() -> None:
    """The README's gain of earlier emigration over one national rate is the mirror of model (a) against (b)."""
    a = pd.read_csv("reports/prediccion/comparacion.csv").set_index("modelo").loc["a"]
    text = f"{-a['mejora_vs_b']:.2f} points better, 95% interval \u2212{a['ic_sup']:.2f} to {-a['ic_inf']:.2f}"
    assert text in words("README.md")
    assert text in words("site/src/findings/FindingsList.tsx")


PEOPLE = {
    "sex2": "Woman, against man",
    "age_b20": "Age 20\u201324, against 10\u201314",
    "age_b45": "Age 45\u201349, against 10\u201314",
    "area2": "Rural home",
    "ident2": "Maya, Spanish-speaking, against Mayan-speaking",
    "ident3": "Ladino, against Maya, Mayan-speaking",
    "size_b5-6": "Household of 5\u20136 people, against 1\u20132",
    "kids_b3+": "3 or more children under 10, against none",
}
PLACES = {
    "emig_previa_1992_2002_pct": "Earlier emigration 1992\u20132002",
    "Education": "Education index",
    "Farm": "Farm-work index",
    "Urban__urbana": "Urban share",
}


FIXED = TABLE.parent.parent / "part4-variance"


def part4(name: str) -> pd.DataFrame:
    """Return one table of Part 4's corrected check by term (docs/checks/part4-variance)."""
    file = {"part4_departments.csv": "coeficientes.csv", "part4_slopes.csv": "pendientes.csv"}[name]
    return pd.read_csv(FIXED / file).set_index("termino")


def odds(row: pd.Series) -> str:
    """Return an odds ratio and its interval as the results doc writes them."""
    places = 2 if row["or"] < 2 else 1
    return f"{row['or']:.{places}f} ({row['or_inf']:.{places}f}\u2013{row['or_sup']:.{places}f})"


def test_part4_correction_leaves_people_and_moves_places() -> None:
    """The 29 coefficients of traits and years are the published ones; the lost department effect is back."""
    t = part4("part4_departments.csv")
    moved = (t["estimado"] - t["publicado"]).abs()
    assert len(t) == 41
    assert moved.iloc[:29].max() < 5e-4
    assert moved.iloc[29:].max() > 0.1
    s = json.loads((FIXED / "resumen.json").read_text(encoding="utf-8"))
    assert s["sd_departamento"] > 0.3
    assert s["freml_corregido"] < s["freml_publicado"] - 20
    rates = pd.read_csv(FIXED / "tasas.csv")
    assert rates["celdas"].sum() == 286
    assert (rates["dentro_del_intervalo_publicado"] == 1).all()


def test_part4_rows_are_as_written() -> None:
    """Each row shows the published interval, the jackknife one, Holm and the random slope where there is one."""
    doc, t, s = words("docs/results-part4.md"), part4("part4_departments.csv"), part4("part4_slopes.csv")
    p = pd.read_csv("reports/probabilidades/coeficientes.csv").set_index("termino")
    for term, label in (PEOPLE | PLACES).items():
        holm = f"| {t.loc[term, 'holm']:.2f} " if term in PLACES else ""
        slope = f"| {odds(s.loc[term])} |" if term in s.index else "| |"
        assert f"| {label} | {odds(p.loc[term])} | {odds(t.loc[term])} {holm}{slope}" in doc


def test_part4_verdicts_follow_the_numbers() -> None:
    """No municipal input survives Holm; which traits keep an interval that excludes 1."""
    t = part4("part4_departments.csv")
    assert t["holm"].notna().sum() == 12
    assert (t["holm"].dropna() >= 0.05).all()
    held = set(t.index[t["ic_inf"] * t["ic_sup"] > 0])
    ages = {f"age_b{a}" for a in range(15, 55, 5)}
    assert {"sex2", "area2", "size_b3-4", "size_b5-6", "size_b7+", "kids_b1-2", "kids_b3+"} | ages <= held
    assert not held & {"ident4", *(f"t{y}" for y in range(2014, 2019))}
    r = t.loc["sex2"]
    assert f"({r['or_inf']:.2f} to {r['or_sup']:.2f})" in words("README.md")
    assert f"{r['or']:.2f} ({r['or_inf']:.2f} to {r['or_sup']:.2f})" in words("docs/model-card.md")


def test_undercount_range_is_the_script_s() -> None:
    """The range in the README and the data card is the one the undercount script prints."""
    script = TABLE.parent.parent / "undercount" / "undercount.py"
    out = subprocess.run([sys.executable, str(script), "."], capture_output=True, text=True, check=True).stdout  # noqa: S603
    line = next(x for x in out.splitlines() if x.startswith("used by the study"))
    assert "low 37%, middle 49%, high 57%" in line
    assert "37% to 57%" in words("README.md")
    assert "37% to 57%" in words("docs/data-card.md")


def test_coverage_words_follow_the_simulation() -> None:
    """The published urban interval's coverage and the jackknife's are the simulated ones."""
    c = pd.read_csv(TABLE.parent.parent / "interval-coverage" / "coverage.csv")
    c = c[(c["model"] == "Urban") & (c["slope_on"] == "input") & (c["true_slope"] < 0)].set_index(
        ["interval", "slope_sd"]
    )
    model, jack = (c.loc[name, "coverage"] for name in ("model-based, z (published)", "jackknife, t17 (later check)"))
    assert (round(model[0.15]), round(model[0.3])) == (90, 78)
    assert (round(jack.min()), round(jack.max())) == (93, 94)
    text = words("docs/results-part2.md")
    assert "contained the truth 90% of the time, and with 0.3, 78%, not 95%" in text
    assert "Leaving out departments gave 93% to 94%" in text


def test_two_types_words_follow_the_check() -> None:
    """How often the two types come back, and how often the 200-refit test would pass, as the results doc says."""
    t = json.loads((TABLE.parent.parent / "types-stability" / "two_types.json").read_text(encoding="utf-8"))
    text = words("docs/results-part3-municipios.md")
    low, high = t["median_of_200_range_95"]
    assert f"{t['share_at_least_0.8']:.0%} bring the two types back well" in text
    assert f"falls between {low:.2f} and {high:.2f}" in text
    assert 0.7 < t["test_pass_rate"] < 0.8
    assert 0.45 < t["share_at_least_0.8"] < 0.55  # "about half", on the site
    assert "in only about half of the resamples" in words("site/src/findings/words.ts")


def test_people_target_words_follow_the_table() -> None:
    """Part 2 on emigrants per 1,000 people: no sign flips, how far the four move, and which intervals reach 0."""
    t = pd.read_csv(TABLE.parent.parent / "people-target" / "people_target.csv").set_index("termino")
    four = t.loc[list(ROWS)]
    assert (four["estimado"] * four["publicado"] > 0).all()
    assert (t["estimado"] * t["publicado"] > 0).all()
    assert ((four["estimado"] / four["publicado"] - 1).abs() <= 0.17).all()
    text = words("docs/results-part2.md")
    for term in ("Urban__urbana", "emig_previa_1992_2002_pct"):
        r = t.loc[term]
        assert r["ic_inf"] < 0 < r["ic_sup"]
        assert f"{signed(r['estimado'])} ({signed(r['ic_inf'])} to {signed(r['ic_sup'])})" in text


def test_municipal_history_words_follow_the_tables() -> None:
    """The error of a municipality's own past, its gain and the urban share beside it are the ones in the tables."""
    folder = TABLE.parent.parent / "municipal-history"
    s = pd.read_csv(folder / "scores.csv").query("version == 'any'").set_index("modelo")["mae_municipio"]
    g = pd.read_csv(folder / "gains.csv").query("version == 'any' and base == 'b'").set_index("modelo").loc["h"]
    a = pd.read_csv(folder / "associations.csv").query("version == 'any' and modelo == 'Urban+h'")
    u = a[a["termino"] == "Urban__urbana"].iloc[0]
    text = words("docs/results-prediction.md")
    assert f"{s['h']:.2f} | +{g['gain']:.2f} ({g['lo']:.2f} to {g['hi']:.2f})" in text
    assert f"miss by {s['h']:.2f} points instead of {s['b']:.2f}" in words("README.md")
    assert f"{signed(u['estimate'])} ({signed(u['lo'])} to {signed(u['hi'])})" in text
    assert u["holm"] < 0.05
    assert f"{s['h']:.2f} points of error against {s['b']:.2f}" in words("site/src/findings/FindingsList.tsx")
    assert "a benchmark, not a forecast" in text


def test_mexican_recording_ratio_applied_to_the_sex_gap() -> None:
    """The corrected odds ratio is the one with departments left out, over 34/70."""
    r = part4("part4_departments.csv").loc["sex2"] / (34 / 70)
    text = words("docs/results-part2.md")
    assert f"would give {r['or']:.2f} ({r['or_inf']:.2f} to {r['or_sup']:.2f})" in text


@pytest.mark.needs_r
def test_the_random_slopes_run_and_come_back(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """slopes.R writes one row per model, not one per term: the script stopped there from 2026-12-26 to 2026-12-30."""
    spec = importlib.util.spec_from_file_location("part2_departments", TABLE.with_suffix(".py"))
    m = importlib.util.module_from_spec(spec)
    monkeypatch.setattr(sys, "path", [*sys.path])
    spec.loader.exec_module(m)
    two = [t for t in m.own_terms() if t[1] in ("Urban__urbana", "Education")]
    known = pd.read_csv(TABLE).set_index(["modelo", "termino"]).loc[[t[:2] for t in two]]
    rest = pd.concat([known["estimado"]] * 18, axis=1)
    monkeypatch.setattr(m, "own_terms", lambda: two)
    monkeypatch.setattr(m, "full_and_rest", lambda frame, keys: (known["estimado"], rest))
    monkeypatch.setattr(m, "HERE", tmp_path)
    monkeypatch.setattr(sys, "argv", ["part2_departments.py"])
    m.main()
    got = pd.read_csv(tmp_path / TABLE.name).set_index(["modelo", "termino"])
    columns = ["pendiente_aleatoria", "ee_pa", "sd_pendiente", "ic_inf_pa", "ic_sup_pa"]
    assert len(got) == 2
    assert (got[columns] - known[columns]).abs().max(axis=None) <= 2e-6
