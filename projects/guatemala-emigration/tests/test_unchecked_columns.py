"""The blind re-read of the nine unchecked 2002 columns: which cells are read, and how each is grouped."""

import json
from pathlib import Path

import pytest
from PIL import Image

pytest.importorskip("pypdfium2", reason="the sheets are cut on the Mac only")
from scripts import unchecked_score as us
from scripts import unchecked_sheets as sheets
from scripts.unchecked_sheets import LEFT, RIGHT, STILL_CUT, cells, grid_box, last_cells, widened


def write_read(root: Path, name: str, values: dict[str, str]) -> None:
    """Write one pass as its readers would, with its key."""
    (root / "keys").mkdir(exist_ok=True)
    (root / "keys" / f"{name}.json").write_text(json.dumps(list(values)))
    (root / name / "r01").mkdir(parents=True)
    lines = [f"{i}\t{v}" for i, v in enumerate(values.values(), 1)]
    (root / name / "r01" / "answers.tsv").write_text("\n".join(lines) + "\n")


def test_the_cells_are_the_nine_columns() -> None:
    every = cells()
    assert (len(every), sum(1 for c in every if c["box"])) == (2979, 2947)
    ours = us.published()
    assert {c: ours[c] for c in us.KNOWN} == {
        "C2|Chimaltenango|7|actividad_economica_rural": 9,
        "C2|Chimaltenango|12|actividad_economica_rural": 1,
        "C2|Santa Rosa|5|actividad_economica_rural": 6,
        "C2|Santa Rosa|6|actividad_economica_rural": 9,
        "C2|Jutiapa|12|actividad_economica_urbana": 9,
        "C2|Jutiapa|15|actividad_economica_urbana": 6,
    }


@pytest.mark.parametrize(
    ("text", "value"), [("1,234", 1234), (" 7 ", 7), ("-", 0), ("?", None), ("", None), ("12a", None)]
)
def test_number(text: str, value: int | None) -> None:
    assert us.number(text) == value


@pytest.mark.parametrize(
    ("first", "second", "expected"),
    [(5, 5, "agrees"), (5, 6, "control_miss"), (6, 6, "likely_misread"), (6, 5, "unsettled"), (6, 8, "unsettled"),
     (None, None, "unsettled"), (6, None, "unsettled"), (5, None, "control_miss")],
)  # fmt: skip
def test_group(first: int | None, second: int | None, expected: str) -> None:
    assert us.group("x", first, second, 5) == expected


def test_a_crop_is_widened_only_where_ink_touches_the_edge() -> None:
    page, box = Image.new("L", (1000, 1000), 255), [0.2, 0.2, 0.3, 0.25]
    assert widened(page, box) == box
    page.paste(0, (190, 210, 215, 240))
    assert widened(page, box) == pytest.approx([0.2 - LEFT, 0.2, 0.3, 0.25])
    page.paste(0, (290, 210, 320, 240))
    assert widened(page, box) == pytest.approx([0.2 - LEFT, 0.2, 0.3 + RIGHT, 0.25])


def test_the_last_cells_are_those_without_a_box_and_the_cut_one() -> None:
    last = {c["cell_id"]: c["box"] for c in last_cells(cells())}
    assert len(last) == 33
    assert STILL_CUT in last
    top, low = (
        grid_box("C2|El Progreso|0|actividad_economica_rural"),
        grid_box("C2|El Progreso|7|actividad_economica_rural"),
    )
    assert (round((top[1] + top[3]) / 2 * 1742), round((low[1] + low[3]) / 2 * 1742)) == (776, 906)


def test_a_missing_or_repeated_label_stops_the_scoring(tmp_path: Path) -> None:
    write_read(tmp_path, "first", {"a": "1", "b": "2"})
    path = tmp_path / "first" / "r01" / "answers.tsv"
    path.write_text("1\t1\n")
    with pytest.raises(ValueError, match="1 labels have no answer"):
        us.answers(tmp_path, "first")
    path.write_text("1\t1\n1\t2\n")
    with pytest.raises(ValueError, match="label 1 is repeated"):
        us.answers(tmp_path, "first")


def test_report_end_to_end(tmp_path: Path) -> None:
    """A swap that both passes see is supported by its column; a lone difference is against it."""
    ours = us.published()
    boxed = [c["cell_id"] for c in cells() if c["box"]]
    first = {c: str(ours[c]) for c in boxed}
    a, b = [c for c in boxed if c.startswith("C1|Guatemala|") and c.endswith("|ceguera")][:2]
    lone, odd = "C1|Jalapa|1|sordera", "C1|Jalapa|2|sordera"
    first |= {a: str(ours[a] + 3), b: str(ours[b] - 3), lone: str(ours[lone] + 1), odd: "?"}
    write_read(tmp_path, "first", first)
    ids = us.second_ids(us.answers(tmp_path, "first"), ours)
    assert len(ids) == 4 + 6 + us.CONTROLS
    write_read(tmp_path, "second", {c: first[c] for c in ids})
    assert us.amended_ids(us.answers(tmp_path, "first"), us.answers(tmp_path, "second"), ours) == [odd]
    write_read(tmp_path, "third", {odd: "?"})
    write_read(tmp_path, "fourth", {odd: str(ours[odd])})
    late = {c["cell_id"]: str(ours[c["cell_id"]]) for c in last_cells(cells())}
    miss = "C2|El Progreso|0|actividad_economica_rural"
    write_read(tmp_path, "fifth", late)
    write_read(tmp_path, "sixth", late | {miss: "?"})
    s = us.report(tmp_path, tmp_path / "out")
    assert (s["likely_misreads_new"], s["supported_new"], s["groups"]["unsettled"]) == (3, 2, 1)
    assert (s["control_misses"], s["control_ok"], s["cells_base"], s["cells_read"]) == (0, True, 2973, 2979)
    assert s["share"] == pytest.approx(3 / 2973)
    assert (s["share_low"], s["share_high"]) == pytest.approx((0.000343, 0.002963), abs=2e-6)
    assert len((tmp_path / "out" / "cells.csv").read_text().splitlines()) == 1 + 160 + 33


def test_score_refuses_wrong_arguments(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Every wrong or missing argument ends with exit 2 and says what is wrong; nothing is written."""
    (tmp_path / "keys").mkdir()
    read, out = str(tmp_path), str(tmp_path / "out")
    for argv, says in (
        ([], "required: READ_DIR, command"),
        ([read], "required: command"),
        ([read, "reprot", out], "invalid choice: 'reprot'"),
        ([read, "report"], "report needs OUT_DIR"),
        ([read, "second-ids", out], "second-ids takes no OUT_DIR"),
        ([str(tmp_path / "gone"), "report", out], "READ_DIR has no keys folder"),
        ([read, "report", out, "more"], "unrecognized arguments: more"),
    ):
        with pytest.raises(SystemExit) as stop:
            us.main(argv)
        assert stop.value.code == 2
        assert says in capsys.readouterr().err
    assert not (tmp_path / "out").exists()


def test_sheets_refuses_wrong_arguments(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The same for the sheet builder: pass names, the ids file and the PDF are checked before any page is drawn."""
    pdf, ids, out = tmp_path / "a.pdf", tmp_path / "ids.json", str(tmp_path / "out")
    pdf.write_bytes(b"%PDF")
    ids.write_text("[]", encoding="utf-8")
    for argv, says in (
        ([], "required: pdf, out_dir, PASS"),
        ([str(pdf), out], "required: PASS"),
        ([str(pdf), out, "frist"], "invalid choice: 'frist'"),
        ([str(pdf), out, "second"], "the second pass needs IDS_JSON"),
        ([str(pdf), out, "first", str(ids)], "the first pass takes no IDS_JSON"),
        ([str(pdf), out, "third", str(tmp_path / "no.json")], "no such file"),
        ([str(tmp_path / "no.pdf"), out, "first"], "no such file"),
    ):
        with pytest.raises(SystemExit) as stop:
            sheets.main(argv)
        assert stop.value.code == 2
        assert says in capsys.readouterr().err
    assert not (tmp_path / "out").exists()


def test_sheets_refuses_ids_that_name_no_cell(tmp_path: Path) -> None:
    """An unknown cell id was dropped in silence, and an empty list drew nothing."""
    every = cells()
    boxed = [c["cell_id"] for c in every if c["box"]]
    ids = tmp_path / "ids.json"
    ids.write_text(json.dumps(boxed[:2]), encoding="utf-8")
    assert [c["cell_id"] for c in sheets.choose("second", every, ids)] == boxed[:2]
    for content, says in ((json.dumps([boxed[0], "C1|x"]), "not cells of a boxed column"), ("[]", "holds no cell")):
        ids.write_text(content, encoding="utf-8")
        with pytest.raises(ValueError, match=says):
            sheets.choose("second", every, ids)


def test_the_published_report_comes_from_the_committed_answers(tmp_path: Path) -> None:
    """Scoring the committed readings again gives the same files, and the results doc shows the same nine cells."""
    root = Path(us.__file__).resolve().parents[1]
    us.report(root / "data" / "eval" / "reads" / "unchecked", tmp_path)
    kept = root / "reports" / "extraction" / "unchecked"
    for name in ("cells.csv", "summary.json"):
        assert (tmp_path / name).read_bytes() == (kept / name).read_bytes()
    doc = (root / "docs" / "results-unchecked-columns.md").read_text(encoding="utf-8")
    shown = 0
    for line in (kept / "cells.csv").read_text(encoding="utf-8").splitlines():
        _, dept, fila, variable, ours, first, _, _, column, known = line.split(",")
        if column == "supported":
            new = "" if known == "True" else " (new)"
            assert f"| {dept}{new} | `{variable}` | {fila} | {ours} | {first} |" in doc
            shown += 1
    assert shown == 9


def test_the_sentences_of_the_page_come_from_the_committed_summary() -> None:
    """The counts and shares outside the table of nine cells, filled from summary.json and cells.csv."""
    root = Path(us.__file__).resolve().parents[1]
    kept = root / "reports" / "extraction" / "unchecked"
    s = json.loads((kept / "summary.json").read_text(encoding="utf-8"))
    doubted = [line.split(",") for line in (kept / "cells.csv").read_text(encoding="utf-8").splitlines()[1:]]
    every = cells()
    first, cut, last = s["groups_before_amendment"], s["groups_after_amendment_1"], s["groups"]
    read, new, known = s["cells_read"], s["likely_misreads_new"], len(s["known"])
    boxed = sum(1 for c in every if c["box"])
    controls = first["agrees"] + first["control_miss"]
    again = first["unsettled"] + first["control_miss"]
    in_c2 = sum(c["cell_id"].startswith("C2|") for c in every)
    unsettled = [c for c in doubted if c[7] == "unsettled"]
    bound = 1.96**2 / (controls + 1.96**2)  # Wilson's upper bound when none of them differs
    assert (len(every), len(unsettled), s["cells_base"], cut.get("control_miss", 0)) == (read, 1, read - known, 0)
    assert {c[0] for c in doubted if c[8] == "supported"} == {"C2"}
    page = " ".join((root / "docs" / "results-unchecked-columns.md").read_text(encoding="utf-8").split())
    for said in (
        f"All {read:,} cells of the nine columns were read.",
        f"**In all, {known + new} of the {read:,} cells look misread ({(known + new) / read:.2%}):**",
        f"{new} of {s['cells_base']:,} cells, {s['share']:.2%} (95% interval {s['share_low']:.2%} to "
        f"{s['share_high']:.2%}), leaving out",
        f"which holds {in_c2} of the cells. The other {read - in_c2:,} cells, in B4 and C1, have none.",
        f"**Unsettled:** {last['unsettled']} cell (C2, {unsettled[0][1]}, row {unsettled[0][2]})",
        f"{s['control_misses']} of {controls} differ, after the {first['control_miss']} misses described below",
        f"and {read - boxed} cells had no crop",
        f"| As the rule was written | {boxed:,} | {first['likely_misread']} | {first['unsettled']} | "
        f"{first['control_miss']} |",
        f"| After Amendment 1 ({again} cells cut again) | {boxed:,} | {cut['likely_misread']}, one of them a cut "
        f"digit | {cut['unsettled']} | {cut.get('control_miss', 0)} |",
        f"| After Amendment 3 ({read - boxed} unread cells and the cut one) | {read:,} | {last['likely_misread']} | "
        f"{last['unsettled']} | {s['control_misses']} |",
        f"With {s['control_misses']} of {controls} controls differing, up to {bound:.1%} of the cells",
        f"(95% Wilson bound), so {s['share']:.2%} is a floor",
    ):
        assert said in page
