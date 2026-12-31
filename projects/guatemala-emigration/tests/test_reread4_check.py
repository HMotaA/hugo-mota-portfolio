"""Round four of the re-read (docs/checks/reread, RULE-4.md): order, placing and comparison, on made-up data."""

import json

import numpy as np
import pandas as pd
import pytest

from tests.test_study_checks import ROOT, load

HERE = ROOT / "docs/checks/reread"


@pytest.fixture
def sample4(monkeypatch: pytest.MonkeyPatch):
    """Return the script that draws round four."""
    monkeypatch.syspath_prepend(str(HERE))
    return load(monkeypatch, "docs/checks/reread/sample4.py")


@pytest.fixture
def compare4(monkeypatch: pytest.MonkeyPatch):
    """Return the script that compares round four."""
    monkeypatch.syspath_prepend(str(HERE))
    return load(monkeypatch, "docs/checks/reread/compare4.py")


@pytest.fixture
def kept() -> pd.DataFrame:
    """Return the committed order."""
    return pd.read_csv(HERE / "sample4.csv.gz")


def test_the_order(sample4, kept: pd.DataFrame) -> None:
    """Every cell stands once as new, none is set aside or used by a model, and pairs share cells."""
    assert sample4.draw().equals(kept)
    read, out = sample4.to_read()
    new = kept[kept["role"] == "new"]
    assert sorted(new["cell_id"]) == sorted(read["cell_id"])
    assert len(new) == 44431
    assert out["reason"].value_counts().to_list() == [682, 74, 27, 6]
    departments = kept["cell_id"].str.split("|").str[1]
    assert not departments.isin(sample4.two.one.SET_ASIDE).any()
    assert not set(new["cell_id"]) & set(sample4.two.one.population(sample4.two.one.index())["cell_id"])
    assert (kept.groupby("batch").size() == 108).all()
    assert new.groupby("wave").size().to_list() == [10000, 10000, 10000, 10000, 4431]
    home, again = new.set_index("cell_id")["batch"], kept[kept["role"] == "repeat"]
    other = again["cell_id"].map(home)
    assert ((other - again["batch"]).abs() == 1).all()


def made(kept: pd.DataFrame, script) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return wave 1 with perfect made-up readings, and the published values."""
    long = pd.read_csv(script.two.one.LONG).dropna(subset="valor")
    long["municipio_ocr"] = long["municipio_ocr"].map(script.once)
    by = long.set_index(pd.Index(script.two.one.with_ids(long)))
    slots = kept[kept["wave"] == 1].copy()
    slots["name"] = slots["cell_id"].map(by["municipio_ocr"])
    slots["reading"] = slots["cell_id"].map(by["valor"]).astype("int64").astype(str)
    return slots.assign(reader="R" + ((slots["batch"] - 301) % 25 + 41).astype(str), asked=False), long


def test_wave_one_on_made_up_readings(compare4, kept: pd.DataFrame) -> None:
    """Perfect readings give the rule's bound; one misread counts until settled; a failed bar gives no bound."""
    slots, long = made(kept, compare4)
    found = compare4.summary(compare4.two.compared(slots, long), {})
    assert (found["read"], found["differ"], found["bound"]["at_most_wrong"]) == (10000, 0, 14)
    assert found["in_no_row_sum"]["differ"] == 0
    assert (found["planted"]["caught"], found["read_twice"]) == (300, {"cells": 500, "unlike": 0, "high": 0.0073506})
    at = slots.index[slots["role"] == "new"][0]
    slots.loc[at, "reading"] += "1"
    cells = compare4.two.compared(slots, long)
    assert compare4.summary(cells, {})["bound"]["at_most_wrong"] == 22
    assert compare4.summary(cells, {slots.at[at, "cell_id"]: "reader_wrong"})["bound"]["at_most_wrong"] == 14
    slots.loc[slots.index[slots["role"] == "planted"][:6], "reading"] = "?"
    assert "bound" not in compare4.summary(compare4.two.compared(slots, long), {})


def test_an_incomplete_wave_is_refused(compare4, kept: pd.DataFrame) -> None:
    """A missing batch stops the comparison, and a name held twice is halved."""
    slots, _ = made(kept, compare4)
    readings = slots[["batch", "slot", "name", "reading", "reader"]]
    with pytest.raises(ValueError, match="batches not read"):
        compare4.slots_of(kept[kept["wave"] == 1], readings[readings["batch"] != 317], None)
    assert compare4.once("San Juan Uno San Juan Uno") == "San Juan Uno"
    assert compare4.once("San Juan San Pedro") == "San Juan San Pedro"


def test_the_number_is_found_when_its_box_is_not_on_it(sample4) -> None:
    """On a made-up tilted table, a box shifted to the next column, and one two rows high, give the right one."""
    place, size = sample4.place, (6000, 4600)
    ink, h, w = np.zeros(size, dtype=bool), *size
    rows, middles = 10, [0.4, 0.5, 0.6, 0.7]
    cells = []
    for fila in range(rows):
        for k, x in enumerate([0.3, *middles]):
            y = 0.3 + 0.0112 * fila - 0.01 * x
            half = 0.05 if k == 0 else 0.01
            across = slice(int((x - half) * w), int((x + half) * w))
            ink[int((y - 0.0028) * h) : int((y + 0.0028) * h), across] = True
            if k:
                box = [x - 0.014, y - 0.0048, x + 0.014, y + 0.0048]
                cells.append({"cuadro": "Z1", "departamento": "Z", "fila": fila, "variable": f"v{k}", "box": box})
    cells[9]["box"] = [b + 0.04 * (i % 2 == 0) for i, b in enumerate(cells[9]["box"])]
    cells[22]["box"][3] += 0.0088
    block = place.blocks_of(ink, pd.DataFrame(cells))["Z1", "Z"]
    assert block.counted == rows
    for cell in (cells[9], cells[22], cells[39]):
        k = int(cell["variable"][1:])
        number, name, found = place.cell_place(ink, block, cell["fila"], cell["variable"])
        assert found
        assert (number[0] + number[2]) / 2 == pytest.approx(middles[k - 1], abs=0.001)
        assert number[1] == pytest.approx(0.3 + 0.0112 * cell["fila"] - 0.01 * middles[k - 1], abs=0.0005)
        assert name[0] == pytest.approx(0.25, abs=0.001)


def test_the_committed_readings_give_the_page(compare4, kept: pd.DataFrame) -> None:
    """The readings in git give the committed summary, and the page prints its figures."""
    two = compare4.two
    looks = [pd.read_csv(f, sep="\t", dtype={"name": str, "reading": str}) for f in HERE.glob("readings4/again_*.tsv")]
    slots = compare4.slots_of(kept, two.load_readings(HERE / "readings4"), pd.concat(looks))
    long = pd.read_csv(two.one.LONG).dropna(subset="valor")
    long["municipio_ocr"] = long["municipio_ocr"].map(compare4.once)
    cells = two.compared(slots, long)
    verdicts = pd.read_csv(HERE / "verdicts4.csv")
    assert set(verdicts["cell_id"]) == set(two.odd_cells(cells))
    found = compare4.summary(cells, dict(zip(verdicts["cell_id"], verdicts["verdict"], strict=True)))
    assert found == json.loads((HERE / "summary4.json").read_text(encoding="utf-8"))
    assert (found["read"], found["published_wrong"], found["unsettled"]) == (44431, 0, 8)
    assert "bound" not in found
    page = (HERE / "README.md").read_text(encoding="utf-8")
    assert "| **All** | **44,431** | **0** | **8** | **1,335 of 1,335** (99.7% to 100%) | **2 of 2,294** |" in page
    still = set(verdicts.loc[verdicts["verdict"] == "unsettled", "cell_id"])
    by_wave = kept[kept["cell_id"].isin(still) & (kept["role"] == "new")].groupby("wave").size()
    assert by_wave.to_dict() == {1: 2, 2: 3, 4: 2, 5: 1}
    numbers = cells[(cells["role"] != "planted") & (cells["reading"] != "?")]
    assert numbers["agrees"].all()  # no reading gave a number different from ours
