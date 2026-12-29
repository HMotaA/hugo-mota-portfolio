"""Acceptance tests for src/row_reader.py (M1 T-111, brief B-058). Synthetic index rows only."""

import copy

import pytest

from src import row_reader as rr


def cell(  # noqa: PLR0913 - one keyword per index field keeps the fixtures readable
    cid, dep="Zacapa", fila=2, page=70, cuadro="A3", box=(0.30, 0.40, 0.34, 0.41), value=123
):
    """One synthetic index row; value is the truth, which the reader must never use."""
    return {
        "cell_id": cid,
        "cuadro": cuadro,
        "departamento": dep,
        "municipio_ocr": dep,
        "fila": fila,
        "page": page,
        "box": None if box is None else list(box),
        "value": value,
        "variable": cid,
    }


ROW = [
    cell("a", box=(0.50, 0.401, 0.54, 0.411)),
    cell("c", box=(0.10, 0.400, 0.14, 0.410)),
    cell("b", box=(0.30, 0.402, 0.34, 0.412)),
]


def test_constants():
    """Constants."""
    assert rr.PAD == 0.004
    assert rr.KEY == ("cuadro", "page", "departamento", "fila")


def test_groups_sorted_left_to_right_and_keyed():
    """Groups sorted left to right and keyed."""
    g = rr.row_groups(ROW, {"b"})
    assert list(g) == ["A3|70|Zacapa|2"]
    assert [c["cell_id"] for c in g["A3|70|Zacapa|2"]] == ["c", "b", "a"]


def test_groups_only_rows_with_a_wanted_cell():
    """Groups only rows with a wanted cell."""
    other = [cell("x", fila=3, box=(0.1, 0.5, 0.2, 0.51)), cell("y", fila=3, box=(0.3, 0.5, 0.4, 0.51))]
    g = rr.row_groups(ROW + other, {"a"})
    assert list(g) == ["A3|70|Zacapa|2"]
    assert rr.row_groups(ROW + other, set()) == {}


def test_groups_keep_unwanted_cells_of_a_wanted_row():
    """Groups keep unwanted cells of a wanted row."""
    g = rr.row_groups(ROW, {"a"})
    assert len(g["A3|70|Zacapa|2"]) == 3


def test_groups_split_by_page_department_table_and_row():
    """Groups split by page department table and row."""
    rows = [cell("p1"), cell("p2", page=71), cell("d2", dep="Jalapa"), cell("t2", cuadro="A4"), cell("f2", fila=0)]
    g = rr.row_groups(rows, {r["cell_id"] for r in rows})
    assert sorted(g) == ["A3|70|Jalapa|2", "A3|70|Zacapa|0", "A3|70|Zacapa|2", "A3|71|Zacapa|2", "A4|70|Zacapa|2"]
    assert all(len(v) == 1 for v in g.values())


def test_groups_drop_a_row_with_a_boxless_cell():
    """Groups drop a row with a boxless cell."""
    rows = [*ROW, cell("d", box=None)]
    assert rr.row_groups(rows, {"a"}) == {}


def test_groups_unicode_names_and_tie_on_left_edge():
    """Groups unicode names and tie on left edge."""
    rows = [cell("z2", dep="Sololá", box=(0.2, 0.4, 0.3, 0.41)), cell("z1", dep="Sololá", box=(0.2, 0.4, 0.25, 0.41))]
    g = rr.row_groups(rows, {"z2"})
    assert [c["cell_id"] for c in g["A3|70|Sololá|2"]] == ["z1", "z2"]


def test_groups_never_use_the_truth_value():
    """Groups never use the truth value."""
    spy = copy.deepcopy(ROW)
    for i, r in enumerate(spy):
        r["value"] = [999, None, "x"][i]
    a = [[c["cell_id"] for c in v] for v in rr.row_groups(ROW, {"a"}).values()]
    b = [[c["cell_id"] for c in v] for v in rr.row_groups(spy, {"a"}).values()]
    assert a == b


def test_groups_do_not_change_their_input():
    """Groups do not change their input."""
    before = copy.deepcopy(ROW)
    rr.row_groups(ROW, {"a"})
    assert before == ROW


def test_strip_box_union_with_pad():
    """Strip box union with pad."""
    b = rr.strip_box(rr.row_groups(ROW, {"a"})["A3|70|Zacapa|2"])
    assert b == pytest.approx((0.096, 0.400, 0.544, 0.412))


def test_strip_box_clamped_to_page():
    """Strip box clamped to page."""
    cells = [cell("l", box=(0.001, 0.2, 0.05, 0.21)), cell("r", box=(0.95, 0.19, 0.998, 0.205))]
    assert rr.strip_box(cells) == pytest.approx((0.0, 0.19, 1.0, 0.21))


@pytest.mark.parametrize(
    ("text", "want"),
    [
        ("1,234 56 7", [1234, 56, 7]),
        ("  942,348\t461,220\n481,128 ", [942348, 461220, 481128]),
        ("0", [0]),
        ("1,234,567 8", [1234567, 8]),
        ("12345 6", [12345, 6]),
    ],
)
def test_parse_row_numbers(text, want):
    """Parse row numbers."""
    assert rr.parse_row(text) == want


@pytest.mark.parametrize(
    "text",
    [
        "",
        "   ",
        "The numbers are 1 2 3",
        "1 2 3.",
        "1,23 4",
        "12.345 6",
        "1, 2, 3",
        "1 - 3",
        "1,2345",
        "-5 6",
        "1 2\nThat is all",
        "\uff11\uff12 3",
    ],
)
def test_parse_row_refuses_anything_else(text):
    """Parse row refuses anything else."""
    assert rr.parse_row(text) == []


def test_map_row_by_position():
    """Map row by position."""
    cells = rr.row_groups(ROW, {"a"})["A3|70|Zacapa|2"]
    assert rr.map_row(cells, [5, 6, 7]) == {"c": 5, "b": 6, "a": 7}


@pytest.mark.parametrize("values", [[], [5, 6], [5, 6, 7, 8]])
def test_map_row_count_mismatch_gives_all_none(values):
    """Map row count mismatch gives all none."""
    cells = rr.row_groups(ROW, {"a"})["A3|70|Zacapa|2"]
    assert rr.map_row(cells, values) == {"a": None, "b": None, "c": None}
