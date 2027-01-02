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
    assert f"the {good} of {len(rows)} that passed" in text
    assert f"the {len(rows) - good} that failed are not shown" in text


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
    assert "(20 points more urban: {:.0f}% lower odds, {:.0f}% to {:.0f}%)".format(*odds) in text
    border = h["estimado"]["dist_frontera_mx_km"]
    assert 0.45 < border["with history"] / border["as published"] < 0.55
    assert h["estimado"]["Education"]["with history"] < 0 < h["estimado"]["Education"]["as published"]
    weaker = [f"{float(f'{math.exp(border[v]):.3g}'):g}" for v in ("with history", "as published")]
    assert (
        f"the association with border distance is about half as strong on the log scale "
        f"(odds ratio {weaker[0]} instead of {weaker[1]} "
        "per standard deviation) and the one with education changes sign" in text
    )


def urban_share() -> pd.Series:
    """Urban share of each development municipality in 2002, from 0 to 1."""
    d = pd.read_csv(ROOT / "data/derived/dataset_dev.csv")
    return d["a1__urbana"] / d["a1__poblacion_total"]


def test_holding_in_the_table_is_said_to_be_weak() -> None:
    sim = pd.read_csv(CHECKS / "committee/simulation.csv").set_index("world")["holds_both"].loc[[2, 3, 5]]
    text = words(LIST)
    assert f"Urban share still passed in {100 * sim.min():.0f}% to {100 * sim.max():.0f}% of those simulations" in text
    assert "in 22% to 46% of simulations where the average association is zero" in text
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
    assert f"about {c.min():.0f}% to {c.max():.0f}% of the time" in words(WORDS)
    extreme = pd.read_csv(CHECKS / "rates-coverage/coverage.csv").set_index(["arm", "interval", "truth", "crossing"])[
        "coverage"
    ]
    worst = extreme["heavy", "refits, percentile (published procedure)", "departments like them", "1 to 7"]
    harder = "other departments like these with a few extreme places among them"
    assert f"In a harder case, {harder}, they held it {worst:.0f}% of the time" in words(WORDS)
    slope = pd.read_csv(CHECKS / "part4-variance/pendientes.csv").set_index("termino").loc["Urban__urbana"]
    odds = [math.exp(slope[k]) for k in ("estimado", "ic_inf", "ic_sup")]
    assert "{:.2f} ({:.2f} to {:.2f})".format(*odds) in words(WORDS)
    women = pd.read_csv(CHECKS / "part4-variance/pendientes.csv").set_index("termino").loc["sex2"]
    average = "{:.2f} times ({:.2f}\u2013{:.2f})".format(*women[["or", "or_inf", "or_sup"]])
    assert f"in the average department, {average}" in words("docs/results-part4.md")  # the site links to the sources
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
    guess = "perhaps from answers of \u201cten years ago\u201d"  # a guess, and said as one
    assert f"Dates pile up on 2008, {guess}" in words("site/src/map/steps.ts")
    assert "The dates also pile up on 2008" in words("docs/results-part4.md")


def links_off_main(text: str) -> list[str]:
    """Return the links to a page of the repository that name another branch, or a commit, than main."""
    links = re.findall(r"/(?:blob|tree|raw|edit|commits?|compare)/[\w./-]+", text)
    return [link for link in links if not re.match(r"/(?:blob|tree)/main/projects/", link)]


def test_the_site_links_to_the_repository_on_main() -> None:
    """The study's branch goes away one day, and a visitor should land on the published version."""
    site = ROOT / "site"
    files = [*site.glob("src/**/*.ts*"), *site.glob("public/data/*.json"), site / "index.html"]
    texts = {p.name: p.read_text(encoding="utf-8") for p in files}
    assert {name: bad for name, text in texts.items() if (bad := links_off_main(text))} == {}
    assert sum("/blob/main/projects/guatemala-emigration" in text for text in texts.values()) == 3
    assert links_off_main("x/blob/feat/guatemala-emigration/projects/a.md")
    assert links_off_main("x/tree/3a0bbf94/projects")


# What the reading of 29 December 2026 found, each point against the files.


def test_los_amates_carries_a_note_that_its_interval_includes_zero() -> None:
    notes = {a["qid"]: a for a in json.loads(words("site/public/data/mesa.json"))["respuestas"]}
    asked = [a for a in notes.values() if "Los Amates" in a["question"]]
    row = pd.read_csv(ROOT / "reports/gap_map.csv").set_index(["y", "n"]).loc[(460, 13937)]
    low, high = row["brecha_lo"], row["brecha_hi"]
    assert low < 0 < high
    assert row["marca"] == "ninguno"
    assert asked[0]["nota_editor"] == (
        f"The 90% interval, {low:.2f} to {high:.2f} points, includes zero, so the map shows no clear gap here."
    )
    assert "development departments" not in " ".join(a["nota_editor"] or "" for a in notes.values())


def test_the_site_says_which_audit_checks_stay_failed() -> None:
    fails = json.loads((ROOT / "docs/checks/open_fails.json").read_text(encoding="utf-8"))
    each = [f for card in fails.values() for f in card.values()]
    logs = [f for f in each if re.search(r"\blogs?\b|not saved", f["reason"])]
    assert (len(each), len(logs)) == (6, 5)
    text = words("site/src/limits/Limits.tsx")
    assert "Six audit checks stay failed, five because a log is missing or proves nothing." in text
    assert "docs/checks/open_fails.json" in text
    unproved = " ".join(f["not_claimed"] for f in each)
    assert "a log proves the locked departments were opened only once" in unproved
    assert "a log proves the sealed questions were opened only once" in unproved


def test_the_site_gives_the_check_of_the_yearly_rates_on_the_test_departments() -> None:
    t = pd.read_csv(ROOT / "reports/part4_bloqueados/bloqueados_cruce_1.csv")
    short = 100 * (1 - t["p_modelo"] / t["tasa_observada"])
    men = short[(t["sex"] == 1) & t["age_b"].between(15, 25)]
    women = short[(t["sex"] == 2) & t["age_b"].between(15, 20)]
    text = words(WORDS)
    assert f"{men.min():.0f}% to {men.max():.0f}% fewer for men aged 15 to 29" in text
    assert f"{women.min():.0f}% to {women.max():.0f}% fewer for women aged 15 to 24" in text
    observed, expected = t["eventos"].sum(), (t["p_modelo"] * t["persona_anios"]).sum()
    fewer = f"{100 * (1 - expected / observed):.1f}%"
    assert f"predicted {fewer} fewer departures than observed" in text
    page = words("docs/results-part4.md")
    assert f"| {expected:,.0f} against {observed:,.0f} (\u2212{fewer}) |" in page
    assert f"the model is calibrated and under-predicts by \u2212{fewer}" in page
    assert "scored with a fit later found faulty, and not scored again" in text


def test_the_opening_line_of_the_yearly_rates_is_the_listed_rate() -> None:
    t = pd.read_csv(ROOT / "reports/probabilidades/cruce_1.csv")
    rows = t[(t["sex"] == 1) & t["age_b"].between(15, 25)]
    rate = 100 * rows["eventos"].sum() / rows["persona_anios"].sum()
    assert (
        f"Men aged 15 to 29 left at about {rate:.1f}% a year, as households listed them, and probably more."
        in words(WORDS)
    )


def test_the_desk_says_what_always_refusing_would_have_passed() -> None:
    assert "would pass four bars (H3, H5, H6 and H7)" in words("docs/results-agent.md")
    assert "always refusing would have passed four bars" in words("README.md")
    desk = words("site/src/desk/DeskTickets.tsx")
    low = "That is a low score: a program that refused every question would have passed four of the seven."
    assert f"{low} A fault in the program may" in desk


def test_the_site_does_not_say_that_exploratory_checks_had_no_rule() -> None:
    """The checks behind the site's exploratory figures each had a rule; what came late is the question."""
    for name in ("municipal-history", "finding3", "committee"):
        assert (CHECKS / name / "RULE.md").is_file()
    lead = words("site/src/findings/Findings.tsx")
    assert "no rule was set" not in lead
    assert "\u201cexploratory\u201d one that answers a question asked only then" in lead


def test_the_site_says_that_no_condition_passes_holm_with_alike_neighbours() -> None:
    t = pd.read_csv(CHECKS / "neighbour-intervals/real_conditions.csv").query("method == 'spatial_slope'")
    assert len(t) == 12
    assert t["holm"].min() > 0.05
    assert "Allowing for alike neighbours, no condition passes Holm" in words("README.md")
    said = (
        "Allowing for alike neighbours in the intervals too, no condition passes the correction for 12 tests "
        "(exploratory, computed after)."
    )
    assert said in words(LIST)


def test_the_desk_note_on_the_part_4_models_says_that_their_fit_was_corrected() -> None:
    answers = json.loads(words("site/public/data/mesa.json"))["respuestas"]
    asked = next(a for a in answers if a["qid"] == "q030")
    table = words("docs/checks/part4-variance/README.md")
    row = re.search(r"\| Corrected \| 0\.011132 \| [^|]+ \| 0\.011217; slope ([\d.]+) \(\u2212([\d.]+)\) \|", table)
    assert row, "the corrected row of docs/checks/part4-variance/README.md"
    assert 0.9 <= float(row[1]) <= 1.1  # the limits of docs/prereg-part4.md: it still qualifies
    assert float(row[2]) <= 0.1
    assert asked["nota_editor"].endswith(
        " The logistic regression's scores quoted here come from a fit later found faulty; "
        "with the corrected fit it is still the winner."
    )
