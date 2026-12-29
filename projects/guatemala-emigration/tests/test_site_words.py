"""Numbers typed into the site's sentences, each recomputed from the published file it comes from."""

import json
import math
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def words(name: str) -> str:
    """Return a file as one line."""
    return " ".join((ROOT / name).read_text(encoding="utf-8").split())


def _passes(row: dict) -> bool:
    """Whether a sealed answer passed every automatic check that applies to its kind."""
    if not row["valid"] or row["wording"] or row["suppressed"]:
        return False
    if row["kind"].startswith("trap"):
        return bool(row["refused"])
    number = row["number_found"] or row["kind"] not in ("numeric", "scan")
    return bool(row["answered"] and row["cited"] and number)


def test_desk_line_counts_the_answers_that_passed() -> None:
    rows = json.loads((ROOT / "results/agent/sealed.json").read_text(encoding="utf-8"))["rows"]
    good = sum(_passes(r) for r in rows)
    text = words("site/src/desk/DeskTickets.tsx")
    assert f"the {good} of {len(rows)} answers" in text
    assert f"The {len(rows) - good} that failed" in text


def test_gap_map_note_states_the_model_s_slope_and_coverage() -> None:
    slope = pd.read_csv(ROOT / "reports/prediccion/puntajes.csv").set_index("modelo").loc["c", "pendiente"]
    groups = json.loads((ROOT / "reports/gap_map_resumen.json").read_text(encoding="utf-8"))["por_conjunto"]
    flags = groups["desarrollo"]["marca"]
    dev = 100 * flags["ninguno"] / sum(flags.values())
    test = 100 * pd.read_csv(ROOT / "reports/prueba/puntajes.csv").set_index("modelo").loc["c", "cobertura_90"]
    assert f"slope is {slope:.2f} (limits 0.8 to 1.2)" in words("site/src/map/FigureTables.tsx")
    for page in ("site/src/map/FigureTables.tsx", "docs/results-part3-municipios.md"):  # D-40: the shown ones only
        built = "(?:development(?: municipalities)?|the municipalities used to build it)"
        covered = rf"covered ([\d.]+)% of {built} and ([\d.]+)% of the 63 test"
        found = re.search(covered, words(page))
        assert found, page
        assert (float(found[1]), float(found[2])) == (round(dev, 1), round(test, 1)), page


def test_limits_state_the_undercount_range_of_the_readme() -> None:
    """tests/test_cluster_intervals.py ties the README's range to the undercount script."""
    assert "miss 37% to 57% of the matching arrivals" in words("site/src/limits/Limits.tsx")
    assert "37% to 57%" in words("README.md")


CHECKS = ROOT / "docs/checks"
LIST, WORDS = "site/src/findings/FindingsList.tsx", "site/src/findings/words.ts"


def test_the_urban_share_carries_its_limits_beside_it() -> None:
    """The interval that lets departments differ, the undercount that undoes it, and a place's own past."""
    t = pd.read_csv(CHECKS / "committee/undercount.csv").query("base == 'grows' and interval == 'slope may differ'")
    same = t.set_index("gap").loc[0.0]
    mid, low, high = (100 * (1 - same[f"odds_20_{k}"]) for k in ("estimado", "ic_sup", "ic_inf"))
    text = words(LIST)
    assert f"20 points more urban goes with about {mid:.0f}% lower odds ({low:.0f}% to {high:.0f}%)" in text
    needed = 100 * (1 - math.exp(same["ic_sup"] * 20 / (100 * urban_share()).std(ddof=0)))
    assert f"if 20 points more urban meant {needed:.0f}% fewer recorded" in text
    assert "Two rough outside sources suggest 3% to 8%" in text
    assert "3% to 8%" in words("README.md")
    h = pd.read_csv(CHECKS / "committee/history.csv").set_index(["condition", "version"])
    held = h.loc[("Urban__urbana", "with history"), ["estimado", "ic_sup", "ic_inf"]].astype(float)
    odds = 100 * (1 - np.exp(held * 20 / (100 * urban_share()).std(ddof=0)))
    assert "({:.0f}% lower odds, {:.0f}% to {:.0f}%)".format(*odds) in text
    border = h["estimado"]["dist_frontera_mx_km"]
    assert 0.45 < border["with history"] / border["as published"] < 0.55
    assert h["estimado"]["Education"]["with history"] < 0 < h["estimado"]["Education"]["as published"]
    assert "the border distance halves and education changes sign" in text


def urban_share() -> pd.Series:
    """Urban share of each development municipality in 2002, from 0 to 1."""
    d = pd.read_csv(ROOT / "data/derived/dataset_dev.csv")
    return d["a1__urbana"] / d["a1__poblacion_total"]


def test_holding_in_the_table_is_said_to_be_weak() -> None:
    sim = pd.read_csv(CHECKS / "committee/simulation.csv").set_index("world")["holds_delaunay"].loc[[2, 3, 5]]
    text = words(LIST)
    assert f"urban share still passed it in {100 * sim.min():.0f}% to {100 * sim.max():.0f}% of them" in text
    assert "in 22% to 46% of simulations with nothing there" in text
    assert "22% to 46%" in words("README.md")  # tests/test_committee.py ties it


def test_the_test_departments_question_the_finding_only_weakly() -> None:
    chance = pd.read_csv(CHECKS / "committee/chance.csv").query("way != 'as published'")["questioned"]
    mae = pd.read_csv(ROOT / "reports/prueba/puntajes.csv").set_index("modelo")["mae_municipio"]
    text = words(LIST)
    assert f"by {mae['b'] - mae['d']:.2f} points" in text
    assert f"in {100 * chance.min():.0f}% to {100 * chance.max():.0f}% of groups of 4" in text
    assert "question this finding, but only weakly" in text


def test_part4_ranges_are_said_to_be_too_narrow() -> None:
    c = pd.read_csv(CHECKS / "rates-coverage/coverage.csv")
    c = c[(c["interval"] == "refits, percentile (published procedure)") & (c["crossing"] == "1 to 7")]
    c = c[c["arm"].isin(["equal", "low", "high", "alike", "closest"])]
    c = c[c["truth"].isin(["these 18 departments", "departments like them"])]["coverage"]
    assert (round(c.min(), -1), round(c.max(), -1)) == (70, 80)
    assert "about 70% to 80% of the time, not 95%" in words(WORDS)
    extreme = pd.read_csv(CHECKS / "rates-coverage/coverage.csv").set_index(["arm", "interval", "truth", "crossing"])[
        "coverage"
    ]
    worst = extreme["heavy", "refits, percentile (published procedure)", "departments like them", "1 to 7"]
    assert f"and {worst:.0f}% for departments like these when a few places are extreme" in words(WORDS)
    slope = pd.read_csv(CHECKS / "part4-variance/pendientes.csv").set_index("termino").loc["Urban__urbana"]
    odds = [math.exp(slope[k]) for k in ("estimado", "ic_inf", "ic_sup")]
    assert "{:.2f} ({:.2f} to {:.2f})".format(*odds) in words(WORDS)
    women = pd.read_csv(CHECKS / "part4-variance/pendientes.csv").set_index("termino").loc["sex2"]
    average = "{:.2f} times ({:.2f} to {:.2f})".format(*women[["or", "or_inf", "or_sup"]])
    assert f"in the average department the model's odds were {average}" in words("site/src/manifest/ManifestTable.tsx")
    assert "too narrow" in words("site/src/manifest/ManifestTable.tsx")


def test_the_gap_map_says_how_many_chance_would_mark() -> None:
    marks = json.loads((ROOT / "reports/gap_map_resumen.json").read_text(encoding="utf-8"))["por_conjunto"]
    flags = pd.DataFrame({k: v["marca"] for k, v in marks.items()}).fillna(0).sum(axis=1)
    assert 0.08 < 1 - flags["ninguno"] / flags.sum() < 0.12  # a 90% interval marks one in ten by chance
    assert "Chance alone would mark about as many" in words("site/src/map/steps.ts")


def test_limits_give_both_undercount_ranges() -> None:
    both = "17% to 44% if emigrants with no declared year or not listed are counted"
    assert "17% to 44%" in words("README.md")
    assert both in words("site/src/limits/Limits.tsx")


def test_no_finding_names_a_department() -> None:
    """One finding leans on one department: the text beside it names none of the 22."""
    board = json.loads((ROOT / "site/public/data/tablero.json").read_text(encoding="utf-8"))
    names = [d["nombre"] for d in board["departamentos"]]
    assert len(names) == 22
    pages = (LIST, WORDS, "site/src/findings/Findings.tsx", "site/src/limits/Limits.tsx")
    for page in pages:
        body = words(page).replace("Guatemala emigration", "")
        named = [n for n in names if re.search(rf"\b{n}\b", body)]
        assert not named, page


def test_the_site_is_as_plain_as_the_readme_on_what_one_department_carries() -> None:
    """Two findings change without one department: the site says so, as the README does, and names none."""
    gain = "without one of the 18 departments, {}boosting, refitted, gains 0.73 points (0.1 to 1.2)"
    readme, site = words("README.md"), words(LIST)
    assert "part of it rests on one department" in readme
    assert "part of it rests on one of the 18 departments" in site
    assert gain.format("") in readme  # tests/test_finding3.py ties the figures
    assert gain.format("gradient ") in site


INSIDE = re.compile(
    "|".join(
        (
            r"Holm(?!'s method\))",
            r"Part \d(?! is the model)",
            "pre-registered|holdout|spatial term|linear mean|coefficients",
            "development (?:municipalit|department)",
            r"no fresh test| \([a-e]\)|resamples(?! \()",
            r"sealed run(?! of the study's assistant \(a local)",
            "calibration limits(?!: a slope)",
        )
    )
)


def shown(page: Path) -> list[str]:
    """Return a source file's quoted strings and text between tags, without its comments."""
    code = re.sub(r"/\*[\s\S]*?\*/|^\s*//.*$", "", page.read_text(encoding="utf-8"), flags=re.M)
    found = re.findall(r'"([^"\n]*)"|`([^`]*)`|>([^<>{}]*)<', code)
    return [" ".join("".join(f).split()) for f in found]


def test_no_inside_word_reaches_the_reader_unexplained() -> None:
    """The study's own words, where a cold reader stopped, are replaced or explained where they stand."""
    for planted in (
        "none survives Holm.",
        "the later model (Part 4)",
        "the 266 development municipalities",
        "its linear mean (e)",
    ):
        assert INSIDE.search(planted), planted
    pages = [
        p for d in ("map", "manifest", "desk", "findings", "limits") for p in (ROOT / "site/src" / d).glob("*.ts*")
    ]
    strings = [(p.name, s) for p in pages for s in shown(p)]
    assert len(strings) > 300
    assert not [(n, s[:200]) for n, s in strings if INSIDE.search(s)]


def test_the_types_count_no_departments() -> None:
    """The gap between the municipal types is fragile: neither the sentence nor the served file counts departments."""
    count = re.compile(r"\b\S+ of the \S+ departments that have both types")
    assert count.search("Type 2 is higher in 5 of the 9 departments that have both types.")
    assert not count.search(words(WORDS))
    ratio = json.loads((ROOT / "site/public/data/hallazgos.json").read_text(encoding="utf-8"))["tipos"]["razon"]
    assert sorted(ratio) == ["ic", "valor"]


def test_the_year_step_says_that_dates_pile_up() -> None:
    years = json.loads((ROOT / "site/public/data/anios.json").read_text(encoding="utf-8"))
    count = dict(zip(years["anios"], years["nacional"], strict=True))
    assert count["2008"] > max(count["2009"], count["2010"])  # more than either year after it
    assert "Dates pile up on 2008" in words("site/src/map/steps.ts")
    assert "The dates also pile up on 2008" in words("docs/results-part4.md")
