"""Round six of the re-read (docs/checks/reread, RULE-6.md): order, places, acceptance and the proposals."""

import json
import struct

import pandas as pd
import pytest

from tests.test_study_checks import ROOT, load

HERE = ROOT / "docs/checks/reread"


@pytest.fixture
def sample6(monkeypatch: pytest.MonkeyPatch):
    """Return the script that draws round six."""
    monkeypatch.syspath_prepend(str(HERE))
    return load(monkeypatch, "docs/checks/reread/sample6.py")


@pytest.fixture
def compare6(monkeypatch: pytest.MonkeyPatch):
    """Return the script that decides round six."""
    monkeypatch.syspath_prepend(str(HERE))
    return load(monkeypatch, "docs/checks/reread/compare6.py")


def test_the_order(sample6) -> None:
    """Both readers get the 74 empty cells and 74 published controls, in two orders, and no set-aside department."""
    kept = pd.read_csv(HERE / "sample6.csv")
    assert sample6.draw().equals(kept)
    long = pd.read_csv(ROOT / "data/ine2002/censo2002_municipios_formato_largo.csv")
    empty = long[(long["cuadro"] == "A3") & long["valor"].isna()]
    ids = set(empty["cuadro"] + "|" + empty["departamento"] + "|" + empty["fila"].astype(str) + "|" + empty["variable"])
    for _, part in kept.groupby("reader"):
        assert part["role"].value_counts().to_dict() == {"new": 74, "control": 74}
        assert set(part.loc[part["role"] == "new", "cell_id"]) == ids
        assert part["cell_id"].is_unique
    a, b = (part["cell_id"].to_list() for _, part in kept.groupby("reader"))
    assert a != b
    assert not kept["cell_id"].str.split("|").str[1].isin(sample6.five.two.one.SET_ASIDE).any()


def test_the_places(sample6) -> None:
    """Every cell and control has one place, and all stand in the page's first tile, the blurred one."""
    places = pd.concat([pd.read_csv(HERE / f"boxes{n}.csv") for n in (5, 6)]).set_index("cell_id")
    assert places.index.is_unique
    mine = places.loc[sample6.cells()["cell_id"]]
    assert (mine["right"] < sample6.TILE[0]).all()
    assert (mine["down"] + 0.006 < sample6.TILE[1]).all()


def test_the_empty_part_is_taken_out(sample6) -> None:
    """Of two tiles of two parts, the part of zeros goes, its tile then counts one part, and the lengths are right."""

    def part(tile: int, k: int, of: int, body: bytes) -> bytes:
        return b"\xff\x90" + struct.pack(">HHIBB", 10, tile, 12 + len(body), k, of) + body

    head = b"\xff\x4f\xff\x51\x00\x02"
    good = [part(0, 0, 2, b"\xff\x93ab"), part(1, 0, 2, b"\xff\x93cd"), part(1, 1, 2, b"\xff\x93ef")]
    code = head + good[0] + good[1] + part(0, 0, 0, bytes(50)) + good[2] + b"\xff\xd9"
    got = sample6.without_empty_part(struct.pack(">I", len(code) + 8) + b"jp2c" + code)
    wanted = head + part(0, 0, 1, b"\xff\x93ab") + good[1] + good[2] + b"\xff\xd9"
    assert got == struct.pack(">I", len(wanted) + 8) + b"jp2c" + wanted
    assert sample6.without_empty_part(wanted) == wanted


def made_up(numbers: list[str], controls: list[str]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Return two rows with two empty cells each (true: 10, 20 and 30, 45), two controls, and their printed totals."""
    cells = [f"A3|X|{r}|{v}" for r in (0, 1) for v in ("a", "b")] + [f"A3|X|{r}|c" for r in (0, 1)]
    read = pd.DataFrame({"cell_id": cells, "role": ["new"] * 4 + ["control"] * 2, "number": [*numbers, *controls]})
    total = "poblacion_locales_particulares"
    rows = [("A3", r, v, n) for r in (0, 1) for v, n in (("a", None), ("b", None), ("c", 53 + r), (total, 1))]
    rows += [("D1", 0, "poblacion_particulares", 83), ("D1", 1, "poblacion_particulares", 129)]
    long = pd.DataFrame(rows, columns=["cuadro", "fila", "variable", "valor"]).assign(departamento="X")
    sums = pd.DataFrame({"variable": ["a", "b", "c"], "valor": [40, 65, 107]}).assign(cuadro="A3", departamento="X")
    return read, long, sums


def test_what_is_proposed(compare6) -> None:
    """Both totals, one total, a broken total, no total, and controls that stop every proposal."""

    def run(numbers: list[str], controls: tuple[str, str] = ("53", "54")) -> tuple[list[str], dict]:
        new, counts = compare6.decide(*made_up(numbers, list(controls)))
        return new["verdict"].to_list(), counts

    assert run(["10", "20", "30", "45"])[0] == ["both totals"] * 4
    # one cell unread: its row and its column cannot be added, and it is not filled in
    assert run(["10", "20", "30", "?"])[0] == ["both totals", "row total", "column total", "not agreed"]
    # a misread breaks its row and its column, and takes the cells beside it with it
    assert run(["16", "20", "30", "45"])[0] == ["contradicted", "contradicted", "contradicted", "both totals"]
    assert run(["10", "?", "?", "45"])[0] == ["not confirmed", "not agreed", "not agreed", "not confirmed"]
    # two misreads that cancel in the row are found by the columns
    assert run(["16", "14", "30", "45"])[0] == ["contradicted"] * 4
    assert run(["10", "20", "30", "45"], ("58", "55"))[1]["proposed"] == 0
    assert run(["10", "20", "30", "45"], ("54", "53"))[1]["passed"] is False  # two misreads that cancel
    assert run(["10", "20", "30", "45"], ("?", "54"))[1]["proposed"] == 4


def test_the_planted_errors(compare6) -> None:
    """Each planted error changes one digit, never the first to a zero."""
    for number in (8, 90, 1234, 56789, 7):
        for k in range(30):
            changed = str(compare6.planted(number, f"cell {k}"))
            assert len(changed) == len(str(number))
            assert sum(a != b for a, b in zip(changed, str(number), strict=True)) == 1


def test_looks_on_made_up_readings(compare6) -> None:
    """A ? is seen again by the same reader; two unlike looks give no number; a wrong name gives none."""
    cells = [f"A3|X|{r}|a" for r in range(3)]
    first = pd.DataFrame({"reader": ["A"] * 3 + ["B"] * 3, "cell_id": cells * 2, "slot": [1, 2, 3] * 2, "role": "new"})
    first["reading"], first["name"] = ["?", "5", "7", "4", "5", "7"], ["Uno", "Dos", "Tres"] * 2
    asked = compare6.questions(first)
    assert asked.loc[asked["reader"] == "A", "cell_id"].isin(cells).sum() == 2
    assert cells[0] in set(asked["cell_id"])
    second = pd.DataFrame({"reader": "A", "cell_id": cells[:2], "role": "new", "reading": ["4", "6"], "name": "Uno"})
    second.loc[1, "name"] = "Dos"
    names = pd.DataFrame(
        {"cuadro": "A3", "departamento": "X", "fila": range(3), "municipio_ocr": ["Uno", "Dos", "Tres"]}
    )
    assert compare6.agreed(first, second, names)["number"].to_list() == ["4", "?", "7"]
    assert compare6.agreed(first.replace("Tres", "Uno"), second, names)["number"].to_list() == ["4", "?", "?"]


def test_the_committed_readings_give_the_page(compare6, sample6) -> None:
    """The readings in git give the committed proposals, no published cell is among them, and the page prints them."""
    asked = compare6.questions(compare6.look(pd.read_csv(HERE / "sample6.csv"), "first"))
    assert asked.equals(pd.read_csv(HERE / "again6.csv"))
    table, counts = compare6.outcome()
    assert counts == json.loads((HERE / "summary6.json").read_text(encoding="utf-8"))
    assert table.to_csv(index=False, lineterminator="\n") == (HERE / "proposals6.csv").read_text(encoding="utf-8")
    proposed = table[table["proposal"] != ""]
    assert (len(table), len(proposed), counts["passed"]) == (74, counts["proposed"], True)
    assert (proposed["reader_a"] == proposed["reader_b"]).all()

    page = (HERE / "README.md").read_text(encoding="utf-8").split("## Round six")[1].split("## Not covered")[0]
    of = counts["verdicts"]
    assert of["both totals"] == of["column total"] == 0
    assert f"its printed total | **{of['row total']}** |" in page
    for words, k in (
        ("total could be made", "not confirmed"),
        ("not add up", "contradicted"),
        ("number", "not agreed"),
    ):
        assert f"{words} | {of[k]} |" in page
    shared = int((proposed["unsettled_cells_in_row"] > 0).sum())
    assert f"**{shared} of the {len(proposed)} share their row**" in page
    held, planted = counts["controls"], counts["planted"]
    assert f"agreed on {held['agreed']} of them, and all {held['agreed']} are" in page
    assert (held["misread"], planted["missed"]) == (0, 0)
    assert f"{planted['caught']} were caught, none was missed, and {planted['not_read']} were not tested" in page
    look = counts["second_look"]
    first = sum(counts["first_look_asked"].values())
    assert f"{first} of 296 first answers were `?`, and {look['asked']} of {look['read']} second ones" in page
    assert counts["after_the_fact"]["by_hand"] == {"same": len(proposed)}
    for row in proposed["cell_id"].str.split("|").str[1:3].map(tuple).unique():
        names = compare6.five.published().query("cuadro == 'A3' and departamento == @row[0]")
        assert names.loc[names["fila"] == int(row[1]), "municipio_ocr"].iloc[0] in page

    places = pd.read_csv(HERE / "boxes5.csv").set_index("cell_id").loc[pd.read_csv(HERE / "verdicts5.csv")["cell_id"]]
    sharp = (places["left"] > sample6.TILE[0]) | (places["down"] - sample6.five.four.HALF > sample6.TILE[1])
    assert f"{int(sharp.sum())} of the {len(places)} cells that round five left unsettled lie wholly" in page
