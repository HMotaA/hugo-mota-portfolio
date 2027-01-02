"""Round seven of the re-read (docs/checks/reread, RULE-7.md): the sharp part of page 89."""

import json
import struct

import pandas as pd
import pytest

from tests.test_study_checks import ROOT, load

HERE = ROOT / "docs/checks/reread"


@pytest.fixture
def sample7(monkeypatch: pytest.MonkeyPatch):
    """Return the script that draws round seven."""
    monkeypatch.syspath_prepend(str(HERE))
    return load(monkeypatch, "docs/checks/reread/sample7.py")


@pytest.fixture
def compare7(monkeypatch: pytest.MonkeyPatch):
    """Return the script that compares round seven."""
    monkeypatch.syspath_prepend(str(HERE))
    return load(monkeypatch, "docs/checks/reread/compare7.py")


def test_the_order(sample7) -> None:
    """Both readers get the 50 cells and 50 settled controls, all outside the blurred tile, in two orders."""
    kept = pd.read_csv(HERE / "sample7.csv")
    assert sample7.draw().equals(kept)
    unsettled = set(pd.read_csv(HERE / "verdicts5.csv")["cell_id"])
    places = pd.read_csv(HERE / "boxes5.csv").set_index("cell_id")
    orders = []
    for _, part in kept.groupby("reader"):
        assert part["role"].value_counts().to_dict() == {"new": 50, "control": 50}
        assert set(part.loc[part["role"] == "new", "cell_id"]) <= unsettled
        assert not set(part.loc[part["role"] == "control", "cell_id"]) & unsettled
        spots = places.loc[part["cell_id"]]
        assert ((spots["left"] * 1275 > 1024) | (spots["down"] * 1649 > 1024)).all()
        orders.append(part["cell_id"].to_list())
    assert sorted(orders[0]) == sorted(orders[1])
    assert orders[0] != orders[1]


def test_the_repair_left_the_sharp_tiles_alone(sample7) -> None:
    """The committed checks passed, and the helpers see a change where there is one."""
    found = json.loads((HERE / "tiles7.json").read_text(encoding="utf-8"))
    assert found["passed"]
    assert (found["half_size_other_tiles"], found["page_88_other_tiles"], found["two_decoders"]) == (0, 0, 1)
    assert min(found["full_size_other_tiles"], found["page_88_first_tile"]) > 100  # so a change would show

    one = sample7.np.zeros((6, 6, 3), dtype=int)
    two = one.copy()
    two[5, 0, 1] = 7
    assert sample7.apart(one, two, 4) == (0, 7)
    two[1, 1, 0] = 9
    assert sample7.apart(one, two, 4) == (9, 7)


def test_the_emptied_scan(sample7) -> None:
    """The last part of the first tile becomes zeros, and taking it out leaves the other tile's bytes."""

    def part(tile: int, number: int, body: bytes) -> bytes:
        return b"\xff\x90" + struct.pack(">HHIBB", 10, tile, 12 + len(body), number, 6) + body

    code = b"\xff\x4f\xff\x51\x00\x02" + part(0, 0, b"ab") + part(1, 0, b"cd") + part(0, 5, b"ef") + part(1, 5, b"gh")
    empty = sample7.emptied(code + b"\xff\xd9")
    assert sample7.parts(empty) == [(0, 0, b"ab"), (1, 0, b"cd"), (0, 5, b"\0\0"), (1, 5, b"gh")]
    assert sample7.parts(sample7.six.without_empty_part(empty)) == [(0, 0, b"ab"), (1, 0, b"cd"), (1, 5, b"gh")]


def made_up(numbers: list[str], controls: list[str]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Return two rows, 10 + 20 = 30 and 40 + empty, with the cells a of both read, and two controls in b and c."""
    total = "poblacion_locales_particulares"
    rows = [("A3", 0, "a", 10), ("A3", 0, "b", 20), ("A3", 0, total, 30)]
    rows += [("A3", 1, "a", 40), ("A3", 1, "b", None), ("A3", 1, total, 90)]
    rows += [("D1", 0, "poblacion_particulares", 30), ("D1", 1, "poblacion_particulares", 90)]
    long = pd.DataFrame(rows, columns=["cuadro", "fila", "variable", "valor"]).assign(departamento="X")
    sums = pd.DataFrame({"variable": ["a", total], "valor": [50, 120]}).assign(cuadro="A3", departamento="X")
    ids = ["A3|X|0|a", "A3|X|1|a", "A3|X|0|b", f"A3|X|1|{total}"]
    read = pd.DataFrame({"cell_id": ids, "role": ["new"] * 2 + ["control"] * 2, "number": [*numbers, *controls]})
    return read, long, sums


def test_the_outcomes(compare7) -> None:
    """Ours and both sums, a misread of ours, a ? and controls that stop the count."""

    def run(numbers: list[str], controls: tuple[str, str] = ("20", "90")) -> tuple[list[str], dict]:
        new, counts = compare7.decide(*made_up(numbers, list(controls)))
        return new["outcome"].to_list(), counts

    good, counts = run(["10", "40"])
    assert good == ["confirmed"] * 2
    assert (counts["confirmed_by_row"], counts["confirmed_by_column_alone"]) == (1, 1)
    # another number than ours breaks the column, and leaves the cell beside it in that column unsettled
    assert run(["16", "40"])[0] == ["looks wrong", "unsettled"]
    assert run(["?", "40"])[0] == ["unsettled", "confirmed"]
    assert run(["10", "40"], ("28", "98"))[0] == ["unsettled"] * 2
    assert run(["10", "40"], ("?", "90"))[0] == ["confirmed"] * 2


def test_the_committed_readings_give_the_page(compare7) -> None:
    """The readings in git give the committed table and counts, and the page prints them."""
    first = compare7.six.look(pd.read_csv(HERE / "sample7.csv"), "first", HERE / "readings7")
    asked = compare7.six.questions(first).to_csv(index=False, lineterminator="\n")
    assert asked == (HERE / "again7.csv").read_text(encoding="utf-8")
    table, counts = compare7.outcome()
    assert counts == json.loads((HERE / "summary7.json").read_text(encoding="utf-8"))
    assert table.to_csv(index=False, lineterminator="\n") == (HERE / "cells7.csv").read_text(encoding="utf-8")
    assert set(table["cell_id"]) <= set(pd.read_csv(HERE / "verdicts5.csv")["cell_id"])

    page = (HERE / "README.md").read_text(encoding="utf-8").split("## Round seven")[1].split("## Not covered")[0]
    of = counts["outcomes"]
    assert of["confirmed"] == counts["confirmed_by_row"] + counts["confirmed_by_column_alone"] == counts["cells"]
    assert f"printed total of table D1 | **{counts['confirmed_by_row']}** |" in page
    assert f"only the column could be added up | **{counts['confirmed_by_column_alone']}** |" in page
    assert f"| Looks wrong | {of['looks wrong']} |\n| Unsettled | {of['unsettled']} |" in page
    left = len(pd.read_csv(HERE / "verdicts5.csv")) - of["confirmed"]
    assert f"Of the 95 that round five left open, {left} remain" in page
    assert (counts["controls"]["misread"], counts["planted"]["missed"]) == (0, 0)
    assert f"{counts['planted']['caught']} of {counts['controls']['cells']} caught" in page
    assert f"**No `?`** in {counts['first_look']['read']} answers" in page
    assert counts["first_look"]["asked"] == counts["second_look"]["read"] == 0
