"""What the plans promised to say stands on the pages, and the hard-cell interval is the one of the stored count."""

import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "docs/checks/second-look"
Z = 1.959963984540054
CONDITIONS, ADDED_SEEDS = 12, 3
FAMILY_LIMIT, EDGE_LIMIT = 0.03, 0.03  # docs/model-plan-reader.md section 5

SAID = [
    ("docs/results-part2.md", "so the variables inside a theme index are not read one by one."),
    ("docs/results-part2.md", "**The theme indices fitted again on all 331 municipalities**"),
    ("docs/results-part2.md", "It was run for the theme models only, not for prediction model (c)"),
    ("docs/results-part2.md", "`reports/residuos/deciles.csv`"),
    ("docs/results-reader.md", "is probably too low for doubtful cells**"),
    ("docs/results-part3-municipios.md", "The first reader scored 3 of 4, not passed"),
    ("docs/results-part3-municipios.md", "a new reader of the changed page scored 4 of 4, passed."),
    ("docs/results-part3-municipios.md", "the hatching and the spacing of the page were changed, not the words."),
    ("docs/results-part4.md", "**Ages can be off by one year**"),
    ("docs/results-part4.md", "Of each emigrant the census gives only sex, age and year"),
    ("docs/results-part4.md", "`docs/checks/part4_hand_check.py`"),
]


@pytest.mark.parametrize(("name", "words"), SAID)
def test_the_page_says_what_the_plan_promised(name: str, words: str) -> None:
    assert words in " ".join((ROOT / name).read_text(encoding="utf-8").split())


def test_the_hard_interval_is_wilson_s_by_the_root_formula() -> None:
    """The ends p of the interval solve (share - p)^2 = z^2 p (1 - p) / n: another path than the script's."""
    row = pd.read_csv(CHECK / "hard_interval.csv").iloc[0]
    net = json.loads((ROOT / "results/reader/run_result.json").read_text(encoding="utf-8"))["network"]
    assert (row["right"], row["cells"]) == (net["hard_right"], net["hard_n"])
    share, n = row["right"] / row["cells"], row["cells"]
    a, b, c = 1 + Z**2 / n, -(2 * share + Z**2 / n), share**2
    root = math.sqrt(b * b - 4 * a * c)
    ends = [100 * (-b - root) / (2 * a), 100 * (-b + root) / (2 * a)]
    assert [row["lower_pct"], row["upper_pct"]] == pytest.approx(ends, abs=0.006)
    assert row["estimate_pct"] == pytest.approx(100 * share, abs=0.006)


def test_the_script_writes_the_committed_table(tmp_path: Path) -> None:
    here = tmp_path / "docs/checks/second-look"
    here.mkdir(parents=True)
    shutil.copy(CHECK / "hard_interval.py", here)
    shutil.copy(CHECK.parent / "plain_errors.py", here.parent)
    subprocess.run([sys.executable, str(here / "hard_interval.py")], cwd=ROOT, check=True, capture_output=True)  # noqa: S603
    assert (here / "hard_interval.csv").read_bytes() == (CHECK / "hard_interval.csv").read_bytes()


def test_the_readings_of_the_network_s_rows_follow_from_their_table() -> None:
    rows = pd.read_csv(ROOT / "reports/reader/robustness.csv").set_index("check")["error"]
    net = json.loads((ROOT / "results/reader/run_result.json").read_text(encoding="utf-8"))
    groups = [f"family {x}" for x in "ABCD"] + ["tilted pages"]
    assert (rows[groups] <= FAMILY_LIMIT).all()
    assert rows["decoys"] <= 2 * net["network"]["rep_error"]
    assert rows["ink in the outer 2 columns"] > EDGE_LIMIT
    assert net["verdicts"]["R1"] == "miss"


def test_the_gallery_holds_fifteen_misses_and_five_right() -> None:
    text = (ROOT / "reports/reader/gallery.md").read_text(encoding="utf-8")
    shown = {part.split("\n")[0]: part.count("| ![crop]") for part in text.split("\n## ")[1:]}
    right = sum(n for title, n in shown.items() if title.endswith("read right"))
    wrong = sum(n for title, n in shown.items() if title.endswith("read wrong"))
    assert (wrong, right) == (15, 5)
    page = (ROOT / "docs/results-reader.md").read_text(encoding="utf-8")
    assert "Twenty crops, 15 misses and 5 cells read right" in page


def page(name: str) -> str:
    """Return a page on one line."""
    return " ".join((ROOT / name).read_text(encoding="utf-8").split())


def test_six_of_the_conditions_are_single_variables() -> None:
    """A term that is no index is a census share or a distance under its own name; an index has its theme's name."""
    table = pd.read_csv(ROOT / "reports/part2_models.csv")
    conditions = table[~table["modelo"].str.endswith("_directo")]
    single = set(conditions.loc[conditions["termino"] != conditions["modelo"], "termino"])
    assert single == {
        "Urban__urbana",
        "dist_capital_km",
        "dist_frontera_mx_km",
        "emig_previa_1992_2002_pct",
        "Identity__maya",
        "Identity__idioma_maya",
    }
    assert conditions["termino"].nunique() == CONDITIONS
    assert "Six of the 12 conditions above are single variables too" in page("docs/results-part2.md")


def test_the_seed_ranges_need_both_files_the_page_names() -> None:
    added = pd.read_csv(ROOT / "reports/semillas/gp_puntajes.csv")
    published = pd.read_csv(ROOT / "reports/prediccion/puntajes.csv").set_index("modelo")
    assert added["replica"].nunique() == ADDED_SEEDS
    lowest = published.loc["e", "cobertura_90"]
    assert lowest < added.loc[added["modelo"] == "e", "cobertura_90"].min()
    text = page("docs/results-prediction.md")
    assert f"and {100 * lowest:.1f}% to" in text
    names = "`reports/semillas/gp_puntajes.csv`; the published one: `reports/prediccion/puntajes.csv`"
    assert names in text


def test_the_imputation_spread_is_the_corrected_one_and_says_so() -> None:
    """The first, faulty fits give another spread, so the page must name the corrected table for its figures."""
    runs = json.loads((ROOT / "docs/checks/part4-robustness/resumen.json").read_text(encoding="utf-8"))["corrida b"]
    first, *others = (100 * runs[str(n)]["diferencia_maxima_entre_imputaciones"] for n in range(1, 9))
    old = pd.read_csv(ROOT / "reports/robustez/b_cruce_1.csv")
    assert f"{100 * (old['p_modelo_max'] / old['p_modelo_min'] - 1).max():.1f}" != f"{first:.1f}"
    words = f"up to {first:.1f}% (crossing 1) and up to {max(others):.1f}% (crossings 2 to 8), from the corrected fits"
    assert f"{words} (`docs/checks/part4-robustness/resumen.json`)" in page("docs/results-part4.md")


def test_the_hard_cells_are_reported_as_the_test_that_passed() -> None:
    net = json.loads((ROOT / "results/reader/run_result.json").read_text(encoding="utf-8"))
    assert (net["verdicts"]["R1"], net["verdicts"]["R2"]) == ("miss", "pass")
    right, cells = net["network"]["hard_right"], net["network"]["hard_n"]
    bar = f"R2 pass: {right} of {cells} hard cells right, against a bar of half"
    assert bar in page("docs/model-card.md")
    assert f"Of the hard cells it got {right} of {cells} right." in page("README.md")
    on_page = net["network"]["hard_page89"].split(" of ")[1]
    assert f"but {on_page} of the {cells} are on one page" in page("docs/results-reader.md")


def test_no_later_model_on_2002_conditions_passes() -> None:
    """Finding 1 speaks of the main models; the later ones are told apart (README, prediction page, card, site)."""
    checks = ROOT / "docs/checks"
    new = pd.read_csv(checks / "finding3/challengers.csv").query("against == 'b'")
    themes = pd.read_csv(checks / "theme-gains/gains.csv").query("table == 'add' and base == 'b'")
    graph = pd.read_csv(checks / "fold-graph/scores.csv").query("run == 'base'")
    refitted = pd.read_csv(checks / "gp-starts/challengers.csv")
    assert (len(new), len(themes), len(graph), len(refitted)) == (4, 10, 2, 4)
    assert not new["beats"].any()
    assert not new["holm_under_0.05"].any()
    assert not themes["rule"].any()
    assert not graph["supera_b"].any()
    assert not refitted["passes"].any()
    best = max(new["gain"].max(), themes["gain"].max(), graph["mejora_vs_b"].max(), refitted["gain"].max())
    said = f"passed the 0.5-point rule for this outcome (the best gained about {best:.1f}, with an interval that "
    said += "includes zero); one passes when either of two departments is left out ("
    without_one = pd.read_csv(checks / "finding3/influence_whole.csv").set_index("model")["beats_in"]
    assert without_one["H"] == 2  # the hierarchical model, the only later one refitted without each department
    for name in ("README.md", "docs/results-prediction.md", "docs/model-card.md", "site/src/findings/FindingsList.tsx"):
        text = page(name)
        assert "With all 18 departments, no later model built on the same 2002 conditions " + said in text, name
        assert "No model predicted" not in text, name


def test_rows_with_an_empty_cell_are_the_26_of_table_a3() -> None:
    wide = pd.read_csv(ROOT / "data/ine2002/cuadro_A3_municipios.csv")
    empty = int(wide.isna().any(axis=1).sum())
    assert f"The {empty} rows of table A3 with empty cells can't be checked this way" in page("docs/data-card.md")


def test_only_education_survives_holm_in_one_side_run() -> None:
    t = pd.read_csv(ROOT / "docs/checks/part4-jackknife/laterales.csv")
    passed = t[t["holm"] < 0.05]
    assert list(zip(passed["corrida"], passed["termino"], strict=True)) == [("ext", "Education")]
    assert t["corrida"].nunique() == 1 + 4  # the main run and four side runs
    assert "In one of four side runs education does; it is not read as a finding" in page("README.md")


def test_the_agent_page_counts_the_traps_refused() -> None:
    traps = json.loads((ROOT / "results/agent/sealed.json").read_text(encoding="utf-8"))["metrics"]["trap_recall"]
    assert f"It refused {traps['hit']} of the {traps['of']} trap questions" in page("docs/results-agent.md")


def test_gaussian_processes_without_one_department() -> None:
    t = pd.read_csv(ROOT / "docs/checks/gp-starts/verdicts.csv").set_index(["search", "model"])
    for search in ("study", "best"):
        assert t.loc[(search, "e"), ["passes_in", "weak_in"]].tolist() == [1, 1]
        assert t.loc[(search, "e_lineal"), "passes_in"] == 0
    assert "(e) also passes without one department, but weakly" in page("docs/results-prediction.md")


def test_every_published_fit_from_four_types_on_has_a_type_with_almost_no_spread() -> None:
    notes = pd.read_csv(ROOT / "docs/checks/fit-audit/fits.csv").set_index("fit_id")["note"]
    for kind in ("diag", "full"):
        for k in range(4, 10):
            note = notes[f"GMM-{kind}-k{k}"]
            assert "degenerate" in note
            assert float(re.search(r"smallest variance ([\d.]+)", note)[1]) < 0.001
    assert "falling up to 9. From 4 types on, the published fits of both kinds hold" in page(
        "docs/results-part3-municipios.md"
    )


def test_the_seeds_and_the_repeat_give_27_to_29() -> None:
    t = pd.read_csv(ROOT / "reports/reader/seeds.csv").set_index("run")["rep_error"]
    wrong = (t * 2500).round().astype(int)
    assert sorted(wrong[["seed1", "seed2", "seed3"]]) == [28, 28, 29]
    assert (wrong["seed1_repeat"], wrong["seed1_noa1"]) == (27, 28)
    assert "inside the spread of the three seeds and the repeat (27 to 29)" in page("docs/results-reader.md")


def test_the_best_later_model_is_the_stack_and_its_interval_includes_zero() -> None:
    """Scored twice, with the study's Gaussian processes and with the best fits found: about 0.5 both times."""
    first = pd.read_csv("docs/checks/finding3/challengers.csv").query("against == 'b'")
    again = pd.read_csv("docs/checks/gp-starts/challengers.csv")
    for tried in (first, again):
        best = tried.loc[tried["gain"].idxmax()]
        assert best["model"] == "S"
        assert round(best["gain"], 1) == 0.5
        assert best["lo"] < 0 < best["hi"]
