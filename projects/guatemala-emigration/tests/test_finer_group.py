"""People in the US survey with no close family there, and the gap by period, age and home (exploratory, 2027-01-01)."""

import importlib.util
import math
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
HERE = ROOT / "docs/checks/whole-households"
_spec = importlib.util.spec_from_file_location("finer_group", HERE / "finer.py")
f = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(f)
OUTSIDE = "docs/checks/external-validation/README.md"


def page(name: str) -> str:
    return " ".join((ROOT / name).read_text(encoding="utf-8").split())


@pytest.fixture(scope="module")
def data():
    return f.account.read()


@pytest.fixture(scope="module")
def groups(data):
    return f.groups(*data)


@pytest.fixture(scope="module")
def patterns(data):
    return f.patterns(data[1])


def test_saved_tables_are_what_the_script_makes(groups, patterns):
    for name, made in (("finer", groups), ("patterns", patterns)):
        pd.testing.assert_frame_equal(made.round(4), pd.read_csv(HERE / f"{name}.csv"), check_dtype=False)


def test_the_finer_group_by_hand(groups):
    """From the published counts alone: 28,539 women and 102,042 men there, 26,113 and 100,089 in the census."""
    t = groups.set_index("group").loc[f.NONE]
    assert (t["women"], t["men"]) == (28_539, 102_042)
    assert t["implied_or"] == pytest.approx(0.23 * (28_539 / 102_042) / (26_113 / 100_089))
    assert t["undercount_average"] == pytest.approx(t["implied_or"] * 0.90 / 0.99)
    assert t["survey_lo"] < t["implied_or"] < t["survey_hi"]
    assert t["both_lo"] < t["survey_lo"]
    assert t["both_hi"] > t["survey_hi"]


def test_everyone_matches_the_published_row(groups):
    first = pd.read_csv(ROOT / "docs/checks/external-validation/sex.csv").iloc[0]
    everyone = groups.iloc[0]
    assert (everyone["women"], everyone["men"]) == (first["women"], first["men"])
    assert everyone["implied_or"] == pytest.approx(first["implied_or"], abs=1e-4)


def test_the_crude_ratio_finds_a_planted_one():
    """Equal odds give 1; half the women's departures give about a half."""
    t = pd.DataFrame({"sex": [1, 2], "eventos": [100, 100], "persona_anios": [10_000, 10_000]})
    assert f.crude(t) == 1
    assert f.crude(t.assign(eventos=[100, 50])) == pytest.approx((50 / 9_950) / (100 / 9_900))


def test_a_hidden_rate_stops_the_script(data, monkeypatch):
    read = pd.read_csv
    monkeypatch.setattr(
        f.pd,
        "read_csv",
        lambda p, *a, **k: (t := read(p, *a, **k)).assign(**({"mostrado": False} if "mostrado" in t else {})),
    )
    with pytest.raises(ValueError, match="hidden"):
        f.patterns(data[1])


def test_the_page_states_the_groups(groups):
    text = page(OUTSIDE)
    names = ("Everyone", "No spouse there", "**No spouse, partner, parent or child there**",
             "The same, without people in group quarters")  # fmt: skip
    for name, t in zip(names, groups[groups["group"] != f.BEFORE].itertuples(), strict=True):
        b = "**" if name.startswith("**") else ""
        said = f"| {name} | {b}{t.women_share:.1%}{b} ({t.share_lo:.1%} to {t.share_hi:.1%}) | "
        said += f"{b}{t.implied_or:.2f}{b} ({t.both_lo:.2f} to {t.both_hi:.2f}) | {t.undercount_average:.2f} |"
        assert said in text
    t = groups.set_index("group").loc[f.BEFORE]
    assert (round(t["women"]), round(t["men"])) == (53_899, 131_387)
    said = "Leaving out only family that can predate leaving gives"
    assert f"{said} {t['women_share']:.1%} women and {t['implied_or']:.2f}." in text
    t = groups.set_index("group").loc[f.NONE]
    assert f"(exploratory) R is {t['recording_ratio']:.2f}, which it would also word as" in text
    assert f"{t['women']:,.0f} women and {t['men']:,.0f} men" in text
    assert f"{t['implied_or']:.2f} is {t['survey_lo']:.2f} to {t['survey_hi']:.2f}." in text
    assert f'"agrees" (R is {t["recording_ratio"]:.2f})' in text
    assert f.ext.reading_sex(t["recording_ratio"]).startswith("agrees")


def test_the_page_states_the_patterns(patterns):
    text, t = page(OUTSIDE), patterns.set_index(["what", "part"])
    for years in ("2008-2012", "2013-2018"):
        r = t.loc[("arrests by fiscal years", years)]
        said = f"fiscal years {years} | {r['women_share']:.1%} | {r['odds_ratio']:.2f}, if this mix were true |"
        assert said in text
    low, high = t.loc["arrests by fiscal years", "odds_ratio"]
    assert low < 0.23 < high
    assert f"{low:.2f} is below the census, {high:.2f} above it." in text
    back = t.loc["arrests of 2017-2018", "women_share"]
    for name, part in (
        ("Border arrests of 2017-2018, as counted", "as counted"),
        ("The same, less half of the people returned from the United States", "less half of the returns"),
        ("The same, less all of them", "less all returns"),
    ):
        assert f"| {name} | {back[part]:.1%} | |" in text
    for what, name in (
        (f.AGES, "by age at leaving, in bands of five years"),
        ("year", "by year of leaving, 2008 to 2017"),
    ):
        r = t.loc[what, "odds_ratio"]
        ends = f"{r.min():.2f} ({r.idxmin()}) to {r.max():.2f} ({r.idxmax()})"
        assert f"| Census, crude, {name} | | {ends} |" in text
    home = t.loc[f.AREAS, "odds_ratio"]
    assert f"| | {home['urban']:.2f} and {home['rural']:.2f} |" in text
    assert f"| Census, crude, all | | {t.loc[('census, crude', 'all'), 'odds_ratio']:.2f} |" in text


def test_the_model_has_no_term_that_lets_the_gap_differ():
    """The terms are added, never multiplied, in both programs that fitted it."""
    for name in ("src/part4_glm.R", "src/part4_coef.R", "docs/checks/part4-variance/fit.R"):
        code = (ROOT / name).read_text(encoding="utf-8")
        assert 'collapse = " + "' in code
        assert "sex:" not in code
        assert "sex *" not in code
    assert "no term for women by age, home or year" in page(OUTSIDE)


def test_the_range_on_part_4_is_for_the_first_groups(groups):
    text, t = page("docs/results-part4.md"), groups.set_index("group").loc[f.NONE]
    sensitivity = pd.read_csv(ROOT / "docs/checks/external-validation/sensitivity.csv")
    assert "For the groups compared first, the survey's own figure runs from 0.34 (non-citizens with no spouse" in text
    assert "to 0.68 (people aged 26\u201359 in 2018, as counted)" in text
    low = sensitivity.query("survey == '2016-2019 pooled'")["undercount_recent"].min()
    assert math.isclose(round(low, 2), 0.34)
    assert "falls below that range, with or without an undercount." in text
    assert max(t["implied_or"], t["undercount_average"], t["undercount_recent"]) < low


def test_the_phrase_found_too_strong_is_gone():
    """Only the changelog keeps it, in its older entries."""
    pages = [*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md"), *(ROOT / "site/src").rglob("*.ts*")]
    left = {
        p.name for p in pages if "closest to those a household can" in " ".join(p.read_text(encoding="utf-8").split())
    }
    assert left <= {"CHANGELOG.md"}


def test_the_two_intervals_of_the_first_row_are_explained(groups):
    """The same people, two methods: the page names both pairs of ends, and each comes from its own table."""
    here = groups.set_index("group").loc["everyone"]
    sex = pd.read_csv(ROOT / "docs/checks/external-validation/sex.csv").set_index("source")
    above = sex.loc["ACS 2018, entered 2008-2018, aged 10-59 (chosen after it was read)"]
    assert (here["women"], here["men"]) == (above["women"], above["men"])
    assert f"{here['share_lo']:.1%}" != f"{above['lo']:.1%}"
    ends = f"{above['lo']:.1%} to {above['hi']:.1%}; {above['or_lo']:.2f} to {above['or_hi']:.2f}"
    assert f"Why the first row's ends differ from those above** ({ends}): two methods." in page(OUTSIDE)
    # The ends above hold the error of 0.23 alone: as far apart, on the log scale, as the study's own.
    assert math.isclose(above["or_hi"] / above["or_lo"], f.ext.OR_HI / f.ext.OR_LO, rel_tol=1e-3)


def test_more_people_reported_than_the_finer_group_holds(groups):
    """account.csv gives each reading's people abroad and the median reported; the US share gives its two ends."""
    a = pd.read_csv(HERE / "account.csv").set_index(["base", "survey"])
    counted, low, high = a.loc[("everyone declared", "as counted")], *f.account.US_SHARE
    reported = [
        (counted["listed_men"] + counted["listed_women"]) * 2 * part / (low + high) for part in f.account.US_SHARE
    ]
    finer = groups.set_index("group").loc[f.NONE]
    group = [
        sum(finer[x] * r[f"abroad_{x}"] / counted[f"abroad_{x}"] for x in ("women", "men"))
        for _, r in a.loc["everyone declared"].iterrows()
    ]
    dated = a.loc[("dated only", "as counted")]
    year = dated["listed_men"] + dated["listed_women"]
    assert len(group) == len(f.account.SURVEYS)
    assert min(reported) > max(group)
    assert min(group) < year < max(group)
    text = page(OUTSIDE)
    first, last = (f"{round(x, -3):,.0f}" for x in reported)
    assert f"by our estimate, {first} to {last} of the people households reported" in text
    assert f"in all three readings of the survey, {round(min(group), -3):,.0f} to {round(max(group), -3):,.0f}." in text
    assert f"listed with a year, about {round(year, -3):,.0f}, it is not, if the survey misses newcomers most." in text
    assert f"we assume that {low:.0%} to {high:.0%} went there" in text
