"""The sentences added after an outside reading: each figure comes from its table, on every page that states it."""

from pathlib import Path

import pandas as pd

HISTORY = Path("docs/checks/municipal-history")


def words(name: str) -> str:
    """Return a file's text on one line."""
    return " ".join(Path(name).read_text(encoding="utf-8").replace("**", "").split())


def test_the_2002_conditions_add_to_a_known_record() -> None:
    gains = pd.read_csv(HISTORY / "gains.csv").query("version == 'any' and base == 'h'").set_index("modelo")
    row = gains.loc["c+h"]
    assert row["beats"]
    assert row["gain"] > 0.5
    for name in ("README.md", "docs/model-card.md", "site/src/findings/FindingsList.tsx"):
        page = words(name)
        assert (
            f"does {row['gain']:.2f} points better than the record alone ({row['lo']:.2f} to {row['hi']:.2f}), over the"
            in page
        )
        assert "conditions do add" in page
        assert "uneven along th" in page
        assert "orecast" in page
    alone = pd.read_csv(HISTORY / "gains.csv").query("version == 'any' and base == 'b' and modelo == 'h'").iloc[0]
    card = words("docs/model-card.md")
    assert f"+{alone['gain']:.2f} ({alone['lo']:.2f} to {alone['hi']:.2f}). With it known" in card
    assert not gains.loc["d+h", "beats"]  # "boosting falls just short"
    assert "boosting falls just short" in card


def test_part_2_says_what_was_seen_before_its_rule() -> None:
    assert "correlation of 0.52 between departments' earlier emigration and this outcome" in words(
        "docs/results-part2.md"
    )
    assert "the correlation of 0.52 between the 1992\u20132002 rate and the 2018 target" in words(
        "docs/prereg-part2.md"
    )


def test_part_4_gives_the_outside_source_that_agrees_and_the_one_that_does_not() -> None:
    t = pd.read_csv("docs/checks/external-validation/departments.csv")
    t = t[(t["group"] == "18 departments") & (t["version"] == "rate per household")].set_index("source")
    agrees = t.loc["Returned from the United States, 2017"]
    not_shown = t.loc["IOM survey 2016, people abroad who send remittances"]
    assert (agrees["reading"], not_shown["reading"]) == ("ranks alike", "no agreement shown")
    page = words("docs/results-part4.md")
    assert "(rank correlation 0.95)" in page
    assert abs(agrees["rho"] - 0.95) < 0.006
    assert f"shows no such agreement ({not_shown['rho']:.2f})" in page


def test_the_21_corrected_cells_are_the_two_lists() -> None:
    rows, columns = (len(pd.read_csv(f"data/ine2002/correcciones_{k}_2002.csv")) for k in ("filas", "columnas"))
    page = words("README.md")
    assert (
        f"Of {rows + columns} misread cells corrected later, {rows} broke a printed row total. The other {columns}"
        in page
    )


def test_exceptions_to_rules_first_are_pointed_to() -> None:
    assert "except where a file's own disclosure or amendment says otherwise" in words("docs/REPRODUCE.md")
    assert "before it was committed, the judge ran" in words("docs/rule-full-cov.md")
    assert "after results" in words("docs/rule-row-totals.md")
    assert "Place is where the household lived in 2018" in words("docs/data-card.md")
