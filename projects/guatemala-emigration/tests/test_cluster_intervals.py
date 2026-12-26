"""Part 2's intervals by department: the words in the docs and on the site follow the numbers."""

from pathlib import Path

import pandas as pd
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
    for name in ("README.md", "docs/model-card.md", "site/src/findings/FindingsList.tsx"):
        assert "none survives Holm" in words(name)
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
