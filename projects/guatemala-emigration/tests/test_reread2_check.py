"""The second round of the re-read (docs/checks/reread, RULE-2.md): its sample and comparison, on made-up readings."""

import json
import random
from pathlib import Path

import pandas as pd
import pytest
from scipy.stats import hypergeom

from tests.test_study_checks import ROOT, load

HERE = ROOT / "docs/checks/reread"


@pytest.fixture
def sample2(monkeypatch: pytest.MonkeyPatch):
    """Return the script that draws the second round."""
    return load(monkeypatch, "docs/checks/reread/sample2.py")


@pytest.fixture
def compare2(monkeypatch: pytest.MonkeyPatch):
    """Return the script that compares the second round."""
    monkeypatch.syspath_prepend(str(HERE))
    return load(monkeypatch, "docs/checks/reread/compare2.py")


@pytest.fixture
def made_up(compare2) -> pd.DataFrame:
    """Return the slots with perfect made-up readings: our own values, copied. No real reading is opened."""
    long = pd.read_csv(compare2.one.LONG)
    long.index = pd.Index(compare2.one.with_ids(long))
    slots = pd.read_csv(HERE / "sample2.csv")
    slots["name"] = slots["cell_id"].map(long["municipio_ocr"])
    slots["reading"] = slots["cell_id"].map(long["valor"]).astype("int64").astype(str)
    return slots.assign(reader="R" + (slots["batch"] % 10).astype(str), asked=False)


def judged(compare2, slots: pd.DataFrame, verdicts: dict[str, str] | None = None) -> dict:
    """Return the summary of made-up readings."""
    return compare2.summary(compare2.compared(slots, pd.read_csv(compare2.one.LONG)), verdicts or {})


def test_the_second_sample(sample2) -> None:
    """The seed gives the committed list; no cell of round one is new, none is set aside, and pairs share 5 cells."""
    first, kept = pd.read_csv(HERE / "sample.csv"), pd.read_csv(HERE / "sample2.csv")
    cells = sample2.one.index()
    assert sample2.draw(cells, first).equals(kept)
    read = set(first.loc[first["stratum"] != "planted", "cell_id"])
    new = kept[kept["role"] == "new"]
    assert (len(new), new["cell_id"].nunique()) == (4000, 4000)
    assert not set(new["cell_id"]) & read
    assert set(kept.loc[kept["role"] == "planted", "cell_id"]) <= read
    assert set(kept["cell_id"]) <= set(sample2.one.population(cells)["cell_id"])
    assert not kept["cell_id"].str.split("|").str[1].isin(sample2.one.SET_ASIDE).any()
    assert not kept["cell_id"].str.contains("actividad_economica").any()
    assert (kept.groupby("batch").size() == 108).all()
    home = new.set_index("cell_id")["batch"]
    again = kept[kept["role"] == "repeat"]
    assert len(again) == 200
    assert (((again["cell_id"].map(home) - 1) ^ 1) + 1 == again["batch"]).all()


def test_the_bound_is_exact(compare2) -> None:
    """One more wrong cell than the bound would give so few with a chance under the tail; the rule's figures hold."""
    for bad in (0, 2):
        most = compare2.most_wrong(14495, 4105, bad, 0.025)
        assert hypergeom.cdf(bad, 14495, most, 4105) >= 0.025 > hypergeom.cdf(bad, 14495, most + 1, 4105)
    assert compare2.most_wrong(795, 795, 0, 0.025) == 0
    full = {"twice": 4105, "column": 795}
    assert [compare2.joint(full, {"twice": k, "column": 0})["at_most_wrong"] for k in range(4)] == [11, 17, 22, 27]
    assert compare2.joint(compare2.FIRST, {"twice": 0, "column": 0})["at_most_wrong"] == 130


def test_perfect_readings_give_the_rule_s_figure(compare2, made_up) -> None:
    """With no error, every planted one is caught, every pair agrees, and the bound is 11."""
    found = judged(compare2, made_up)
    assert found["planted"] == {"read": 120, "caught": 120, "read_right": 120, "passed": True}
    assert (found["read_twice"]["cells"], found["read_twice"]["unlike"]) == (200, 0)
    assert found["both_rounds"]["at_most_wrong"] == 11
    assert found["this_round_alone"] == {"cells": 14390, "at_most_wrong": 12}
    assert (found["twice"]["differ"], found["column"]["differ"]) == (0, 0)


def test_a_misread_counts_until_it_is_settled(compare2, made_up) -> None:
    """A wrong number, a wrong name, a ? and a repeat that differs are each one cell in disagreement."""
    new = made_up[(made_up["role"] == "new") & (made_up["stratum"] == "twice")]
    once = new.index[~new["cell_id"].isin(made_up.loc[made_up["role"] == "repeat", "cell_id"])]
    made_up.loc[once[0], "reading"] += "1"
    made_up.loc[once[1], "name"] = "Zzz"
    made_up.loc[once[2], "reading"] = "?"
    repeat = made_up.index[(made_up["role"] == "repeat") & (made_up["stratum"] == "twice")][0]
    made_up.loc[repeat, "reading"] += "1"
    found = judged(compare2, made_up)
    assert (found["twice"]["differ"], found["twice"]["unsettled"], found["read_twice"]["unlike"]) == (4, 4, 1)
    cells = [made_up.at[i, "cell_id"] for i in (*once[:3], repeat)]
    settled = judged(compare2, made_up, dict.fromkeys(cells, "reader_wrong") | {cells[0]: "published_wrong"})
    assert (settled["twice"]["published_wrong"], settled["twice"]["reader_wrong"]) == (1, 3)
    assert settled["both_rounds"]["at_most_wrong"] == 17
    listed = compare2.to_settle(compare2.compared(made_up, pd.read_csv(compare2.one.LONG)))
    assert len(listed) == 8


def test_a_reader_who_misses_planted_errors_gives_no_bound(compare2, made_up) -> None:
    """Two missed of 120 pass; three do not, and then no bound is given."""
    plants = made_up.index[made_up["role"] == "planted"]
    made_up.loc[plants[:2], "reading"] = "?"
    assert judged(compare2, made_up)["planted"]["passed"]
    made_up.loc[plants[2], "reading"] = "?"
    found = judged(compare2, made_up)
    assert not found["planted"]["passed"]
    assert "both_rounds" not in found


def test_a_stop_and_a_reader_with_both_halves(compare2, made_up) -> None:
    """Ten batches give a wider bound; one reader with batches 1 and 2 stops the comparison."""
    found = judged(compare2, made_up[made_up["batch"] <= 10])
    assert found["batches"] == 10
    assert found["both_rounds"]["at_most_wrong"] > 11
    made_up["reader"] = "R1"
    with pytest.raises(ValueError, match="both halves"):
        judged(compare2, made_up)


def test_a_planted_value_differs_in_one_digit(compare2) -> None:
    """The changed value has as many digits, one of them different, and is never the true one."""
    for value in (0, 1, 7, 10, 98, 1047, 291883):
        for seed in range(20):
            new = str(compare2.planted_value(value, random.Random(seed)))  # noqa: S311 - made-up changes
            assert len(new) == len(str(value))
            assert sum(a != b for a, b in zip(new, str(value), strict=True)) == 1


def test_the_form_check_and_the_second_look(compare2, tmp_path: Path) -> None:
    """A good file loads; a comma, a missing slot or a missing reader is told; a second look replaces a ?."""
    rows = [f"{i}\tMixco\t{i}" for i in range(1, 109)]
    text = "\n".join(["# reader R1", "slot\tname\treading", *rows]) + "\n"
    faults = compare2.check_batch.faults
    assert faults(text) == []
    assert faults(text.replace("\t108\n", "\t1,080\n")) != []
    assert faults(text.replace("50\tMixco\t50\n", "")) != []
    assert faults(text.replace("# reader R1\n", "")) != []
    (tmp_path / "batch_01.tsv").write_text(text.replace("\t7\n", "\t?\n"), encoding="utf-8")
    sample = pd.read_csv(HERE / "sample2.csv")
    again = pd.DataFrame({"batch": [1], "slot": [7], "name": ["Mixco"], "reading": ["7"]})
    slots = compare2.joined(sample, compare2.load_readings(tmp_path), again).set_index("slot")
    assert (len(slots), slots.at[7, "reading"], int(slots["asked"].sum())) == (108, "7", 1)


def test_readings_must_be_committed(compare2, tmp_path: Path) -> None:
    """A committed file passes; one git does not hold is refused."""
    assert compare2.committed([HERE / "readings.tsv"])
    new = tmp_path / "batch_01.tsv"
    new.write_text("x", encoding="utf-8")
    assert not compare2.committed([new])


@pytest.fixture
def compare3(monkeypatch: pytest.MonkeyPatch):
    """Return the script that compares round three."""
    monkeypatch.syspath_prepend(str(HERE))
    return load(monkeypatch, "docs/checks/reread/compare3.py")


def test_round_three_reads_all_that_is_left(monkeypatch: pytest.MonkeyPatch) -> None:
    """With the three left out, the rounds hold each of the 15,428 cells once; pairs share cells."""
    monkeypatch.syspath_prepend(str(HERE))
    script = load(monkeypatch, "docs/checks/reread/sample3.py")
    cells, kept = script.two.one.index(), pd.read_csv(HERE / "sample3.csv")
    assert script.draw(cells).equals(kept)
    first, second = pd.read_csv(HERE / "sample.csv"), pd.read_csv(HERE / "sample2.csv")
    out = pd.read_csv(HERE / "left_out3.csv")["cell_id"]
    new = kept[kept["role"] == "new"]
    read = [first.loc[first["stratum"] != "planted", "cell_id"], second.loc[second["role"] == "new", "cell_id"]]
    every = pd.concat([*read, new["cell_id"], out])
    assert (len(new), len(out)) == (10387, 3)
    assert sorted(every) == sorted(script.two.one.population(cells)["cell_id"])
    assert (kept.groupby("batch").size() == 108).all()
    again, home = kept[kept["role"] == "repeat"], new.set_index("cell_id")["batch"]
    assert (((again["cell_id"].map(home) - 1) ^ 1) + 1 == again["batch"]).all()


def test_all_rounds_give_a_count(compare3, made_up) -> None:
    """Made-up readings of both rounds: a full reading gives a count, a missing batch a bound, a failed bar no use."""
    two = compare3.two
    long = pd.read_csv(two.one.LONG)
    long.index = pd.Index(two.one.with_ids(long))
    slots = pd.read_csv(HERE / "sample3.csv")
    slots["name"] = slots["cell_id"].map(long["municipio_ocr"])
    slots["reading"] = slots["cell_id"].map(long["valor"]).astype("int64").astype(str)
    slots = slots.assign(reader="R" + (slots["batch"] % 26).astype(str), asked=False)
    second = two.summary(two.compared(made_up, long), {})
    whole = compare3.every_round(second, two.summary(two.compared(slots, long), {}))
    assert (whole["read"], whole["not_read"], whole["published_wrong"], whole["unsettled"]) == (15425, 3, 0, 0)
    assert whole["read_in_full"]
    assert "bound" not in whole
    assert whole["planted"]["caught"] == whole["planted"]["read"] == 448
    part = slots[slots["batch"] != 104 + 100].copy()
    some = compare3.every_round(second, two.summary(two.compared(part, long), {}))
    assert (some["read_in_full"], some["bound"]["cells"]) == (False, 15428)
    slots.loc[slots.index[slots["role"] == "planted"][:6], "reading"] = "?"
    failed = compare3.every_round(second, two.summary(two.compared(slots, long), {}))
    assert (failed["read"], failed["read_in_full"]) == (5038, False)


def test_the_page_says_what_the_three_rounds_give(compare3) -> None:
    """The counts are recomputed from the committed readings and verdicts, and each stands on the page."""
    two = compare3.two
    long = pd.read_csv(two.one.LONG)
    second = two.summary(two.compared(compare3.slots_of(2), long), compare3.verdicts_of(2))
    third = two.summary(two.compared(compare3.slots_of(3), long), compare3.verdicts_of(3))
    found = compare3.every_round(second, third)
    kept = json.loads((HERE / "summary3.json").read_text(encoding="utf-8"))
    assert found == kept["all_rounds"]
    assert second == json.loads((HERE / "summary2.json").read_text(encoding="utf-8"))
    assert (found["read"], found["published_wrong"], found["unsettled"], found["not_read"]) == (15425, 0, 2, 3)
    assert (third["twice"]["differ"], third["twice"]["reader_wrong"]) == (13, 11)
    page = (HERE / "README.md").read_text(encoding="utf-8")
    for number, name in ((second, "Two, random"), (third, "Three, all the rest")):
        row, plants, pairs = number["twice"], number["planted"], number["read_twice"]
        read = row["read_now"] + number["column"]["read_now"]
        assert f"| {name} | {read:,} | {row['published_wrong']} | {row['unsettled']} |" in page
        assert f"| {plants['caught']} of {plants['read']} | {pairs['unlike']} of {pairs['cells']} |" in page
    planted = found["planted"]
    assert f"**{planted['caught']} of {planted['read']}** ({100 * planted['low']:.1f}% to 100%)" in page
    assert f"at {second['both_rounds']['at_most_wrong']} of 15,428" in page


def test_the_unsettled_cells_rest_on_printed_sums(compare3) -> None:
    """For the two blotted cells the row and the column add up; the last reader read ours in the other eleven."""
    verdicts = pd.read_csv(HERE / "verdicts3.csv")
    blotted = verdicts.loc[verdicts["verdict"] == "unsettled", "cell_id"].to_list()
    assert blotted == ["B4|Zacapa|1|alumbrado_electrico", "D5|Quetzaltenango|5|total_viviendas"]
    long = pd.read_csv(compare3.two.one.LONG)
    for cell in blotted:
        table, dept, fila, name = cell.split("|")
        block = long[(long["cuadro"] == table) & (long["departamento"] == dept)]
        printed = pd.read_csv(ROOT / f"data/ine2002/cuadro_{table}_departamentos.csv").set_index("departamento")
        assert block.loc[block["variable"] == name, "valor"].sum() == printed.at[dept, name]
        row = block[block["fila"] == int(fila)].set_index("variable")["valor"]
        parts = row[row.index.str.startswith("alumbrado_")] if table == "B4" else row.drop(name)
        assert parts.sum() == row["total_hogares" if table == "B4" else name]
    last = pd.read_csv(HERE / "readings3/settled.tsv", sep="\t", dtype={"reading": str})
    cells = pd.read_csv(HERE / "cells3.csv").merge(last, on=["batch", "slot"], suffixes=("", "_last"))
    assert len(cells) == 26
    others = cells[~cells["cell_id"].isin(blotted)]
    assert (others["reading_last"] == others["published"].astype(str)).all()
    assert (cells.loc[cells["cell_id"].isin(blotted), "reading_last"] == "?").all()


def test_a_second_look_that_lacks_a_slot_stops_the_run(compare2) -> None:
    """A half-filled file of second looks was taken as whole: the slots it lacks counted as read twice and unsettled."""
    sample = pd.DataFrame({"batch": [1, 1, 1], "slot": [1, 2, 3], "cell_id": ["a", "b", "c"]})
    readings = pd.DataFrame({"batch": 1, "slot": [1, 2, 3], "name": "Mixco", "reading": ["5", "?", "?"]})
    again = pd.DataFrame({"batch": [1, 1], "slot": [2, 3], "name": "Mixco", "reading": ["6", "?"]})
    assert compare2.joined(sample, readings, again)["reading"].to_list() == ["5", "6", "?"]
    with pytest.raises(ValueError, match="no second look at batch 1, slot 3"):
        compare2.joined(sample, readings, again[:1])
