"""Round five of the re-read (docs/checks/reread, RULE-5.md): order, places, third looks and comparison."""

import json

import pandas as pd
import pytest

from tests.test_study_checks import ROOT, load

HERE = ROOT / "docs/checks/reread"


@pytest.fixture
def sample5(monkeypatch: pytest.MonkeyPatch):
    """Return the script that draws round five."""
    monkeypatch.syspath_prepend(str(HERE))
    return load(monkeypatch, "docs/checks/reread/sample5.py")


@pytest.fixture
def compare5(monkeypatch: pytest.MonkeyPatch):
    """Return the script that compares round five."""
    monkeypatch.syspath_prepend(str(HERE))
    return load(monkeypatch, "docs/checks/reread/compare5.py")


def test_the_order(sample5) -> None:
    """Every cell stands in two batches of different readers, and no set-aside cell or row beside one is in any."""
    kept = pd.read_csv(HERE / "sample5.csv")
    assert sample5.draw().equals(kept)
    read, out = sample5.to_read()
    new = kept[kept["role"] == "new"]
    assert (len(read), len(out)) == (700, 15)
    assert sorted(new["cell_id"]) == sorted([*read["cell_id"]] * 2)
    assert (new.groupby("cell_id")["reader"].nunique() == 2).all()
    assert (kept.groupby("batch").size() == 108).all()
    rows = kept["cell_id"].str.split("|")
    assert not rows.str[1].isin(sample5.two.one.SET_ASIDE).any()
    assert not {tuple(r[:3]) for r in rows} & sample5.three.UNPAINTED
    assert set(pd.read_csv(HERE / "left_out5.csv")["cell_id"]) == set(out["cell_id"])


def test_the_places(sample5) -> None:
    """Each cell has one place, numbers of a row stand left to right, and no crop reaches a set-aside row."""
    places = pd.read_csv(HERE / "boxes5.csv")
    assert sorted(places["cell_id"]) == sorted(sample5.to_read()[0]["cell_id"])
    assert (places["left"] < places["right"]).all()
    for _, row in places.groupby(places["cell_id"].str.rsplit("|", n=1).str[0], sort=False):
        assert (row["left"].to_numpy()[1:] > row["right"].to_numpy()[:-1]).all()
        assert (row["name_right"] < row["left"]).all()
    half = sample5.four.HALF + 0.002  # the widest crop
    for page, (top, bottom, fall) in sample5.ASIDE.items():
        part = places[places["page"] == page]
        for middle, across in ((part["down"], part["left"]), (part["name_down"], part["name_left"])):
            above, below = top + fall * across, bottom + fall * across
            assert ((middle + half < above) | (middle - half > below)).all()


def test_third_looks_on_made_up_readings(compare5) -> None:
    """A ? goes to the reader who saw neither slot, two ? also to a first reader, and two equal readings settle."""
    cells = [f"A3|Jutiapa|{i}|nieto" for i in range(12)]
    first = pd.DataFrame({"cell_id": cells, "reader": "A", "reading": "5", "name": "Jutiapa"})
    slots = pd.concat([first, first.assign(reader="B")], ignore_index=True).assign(role="new")
    slots.loc[0, "reading"] = "?"  # one ?
    slots.loc[[1, 13], "reading"] = "?"  # two ?
    slots.loc[2, "reading"] = "6"  # two numbers
    slots["asked"] = slots["reading"] == "?"
    calm = slots.assign(cell_id=slots["cell_id"] + "x", reader=slots["reader"].map({"A": "B", "B": "C"}))
    calm[["reading", "asked"]] = ["5", False]
    asked = compare5.questions(pd.concat([slots, calm], ignore_index=True))
    got = asked[asked["cell_id"].isin(cells[:3])].groupby("cell_id")["reader"].agg("".join)
    assert got.to_dict() == {cells[0]: "C", cells[1]: "AC", cells[2]: "C"}
    third = pd.DataFrame({"cell_id": [cells[0], cells[1], cells[1], cells[2]], "reading": ["5", "7", "?", "8"]})
    done = compare5.settled(slots, third.assign(name="Jutiapa")).set_index("cell_id")["reading"]
    assert done[cells[:4]].to_list() == ["5", "?", "?", "5"]


def test_the_committed_readings_give_the_page(compare5) -> None:
    """The readings in git give the committed summary, and the page prints its figures."""
    verdicts = pd.read_csv(HERE / "verdicts5.csv")
    found = compare5.summary(
        compare5.slots_read(),
        compare5.third_looks(pd.read_csv(HERE / "again5.csv")),
        compare5.published(),
        dict(zip(verdicts["cell_id"], verdicts["verdict"], strict=True)),
    )
    assert found == json.loads((HERE / "summary5.json").read_text(encoding="utf-8"))
    assert sorted(found["odd_cells"]) == sorted(verdicts["cell_id"])
    assert (found["published_wrong"], found["all_numbers"]["not_ours"], found["planted"]["passed"]) == (0, 0, True)
    page = (HERE / "README.md").read_text(encoding="utf-8")
    assert "| **All** | **700** | **605** | **0** | **95** |" in page
    for table, row in (("A3", "page 89 | 476 | 381 | 0 | 95"), ("B3", "page 180 | 144 | 144 | 0 | 0")):
        cells, unsettled = found["by_table"][table].values()
        assert f"| {table}, {row} |" in page
        assert row.endswith(f"| {cells} | {cells - unsettled} | 0 | {unsettled}")
    left = 3 + len(pd.read_csv(HERE / "left_out5.csv"))
    others = json.loads((HERE / "summary4.json").read_text(encoding="utf-8"))
    read = 15425 + others["read"] + found["cells"]
    since = json.loads((HERE / "summary7.json").read_text(encoding="utf-8"))["outcomes"]["confirmed"]
    unsettled = 2 + others["unsettled"] + found["unsettled"] - since
    line = f"{read:,} of {read + left:,} published municipal values of the 18 development departments were read"
    assert line in page
    assert f"None was found wrong, {unsettled} are unsettled, {left} were not read." in page
