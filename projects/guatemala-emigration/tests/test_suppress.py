"""Tests for src/suppress.py (B-052): the suppression audit plants recoverable cells and must catch each one."""

import json
import tempfile
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pytest
import yaml

from src import part4_tables as tb
from src import remittances as rm
from src import suppress as sp
from src.publish_aggregates import build

FAMILIES = json.loads(Path("config/suppression_families.json").read_text(encoding="utf-8"))


def write(tmp_path, name: str, df: pd.DataFrame) -> str:
    """Write a CSV under tmp_path; return its name relative to tmp_path."""
    df.to_csv(tmp_path / name, index=False)
    return name


def test_load_long_melts_filters_and_marks_hidden(tmp_path):
    """Wide period columns become rows; blanks are hidden; filters keep only matching rows; keys are text."""
    df = pd.DataFrame({"sexo": ["h", "m", "x"], "edad": [1, 2, 3], "p1": [12, None, 40], "p2": [30, 11, 50]})
    spec = {
        "path": write(tmp_path, "t.csv", df),
        "keys": ["sexo", "edad"],
        "melt": ["p1", "p2"],
        "melt_key": "periodo",
        "filter": {"edad": "1"},
    }
    t = sp.load_long(spec, tmp_path)
    assert list(t.columns) == ["sexo", "edad", "periodo", "valor", "mostrado"]
    assert t[["sexo", "edad", "periodo"]].values.tolist() == [["h", "1", "p1"], ["h", "1", "p2"]]
    spec.pop("filter")
    t = sp.load_long(spec, tmp_path)
    assert len(t) == 6 and t["mostrado"].tolist() == [True, False, True, True, True, True]
    assert np.isnan(t.loc[1, "valor"]) and t.loc[0, "valor"] == 12.0


def test_load_long_value_column_without_keys(tmp_path):
    """A single value column with no keys (a published total) is one cell."""
    df = pd.DataFrame({"tipo": ["1", "todos"], "indicador": ["remesas", "remesas"], "si": [5, 99]})
    spec = {"path": write(tmp_path, "b.csv", df), "value": "si", "filter": {"tipo": "todos"}}
    t = sp.load_long(spec, tmp_path)
    assert list(t.columns) == ["valor", "mostrado"] and t["valor"].tolist() == [99.0]


def test_cell_matrix_matches_on_keys_only():
    """A cell covers the fine cells equal to it on its own keys; no keys covers all."""
    fine = pd.DataFrame({"a": ["1", "1", "2", "2"], "b": ["x", "y", "x", "y"]})
    cells = pd.DataFrame({"a": ["2", "1"]})
    assert sp.cell_matrix(cells, ["a"], fine).tolist() == [[0, 0, 1, 1], [1, 1, 0, 0]]
    assert sp.cell_matrix(pd.DataFrame(index=[0]), [], fine).tolist() == [[1, 1, 1, 1]]


def grid() -> pd.DataFrame:
    """Fine cells: 2 sexes x 3 departments."""
    return pd.DataFrame([(s, d) for s in ("h", "m") for d in ("1", "2", "3")], columns=["sexo", "dep"])


def long(keys: list[str], rows: list[tuple]) -> pd.DataFrame:
    """Cells in long form; a None value is hidden."""
    if keys:
        df = pd.DataFrame([r[:-1] for r in rows], columns=keys).astype(str)
    else:
        df = pd.DataFrame(index=range(len(rows)))
    df["valor"] = [np.nan if r[-1] is None else float(r[-1]) for r in rows]
    df["mostrado"] = df["valor"].notna()
    return df.reset_index(drop=True)


def test_single_hidden_cell_with_a_published_total_is_exact():
    """Plant 1: one hidden cell in a line whose total is published is recovered exactly."""
    full = long(
        ["sexo", "dep"],
        [("h", "1", 20), ("h", "2", None), ("h", "3", 30), ("m", "1", 15), ("m", "2", 25), ("m", "3", 35)],
    )
    total = long(["sexo"], [("h", 57), ("m", 75)])
    r = sp.feasible_ranges([("full", full, ["sexo", "dep"]), ("tot", total, ["sexo"])], grid())
    assert r["minimo"].tolist() == pytest.approx([7.0]) and r["maximo"].tolist() == pytest.approx([7.0])
    assert r.loc[0, "tabla"] == "full" and r.loc[0, "celda"] == "sexo=h, dep=2"


def test_cross_table_subtraction_is_exact():
    """Plant 2: a department table with one hidden cell, recovered from a fully shown table by sex (same total)."""
    by_dep = long(["dep"], [("1", 35), ("2", None), ("3", 65)])
    by_sex = long(["sexo"], [("h", 57), ("m", 75)])
    r = sp.feasible_ranges([("dep", by_dep, ["dep"]), ("sexo", by_sex, ["sexo"])], grid())
    assert r["minimo"].iloc[0] == pytest.approx(32.0) and r["maximo"].iloc[0] == pytest.approx(32.0)


def test_two_hidden_cells_are_protected():
    """Clean look-alike: two hidden cells sharing the remainder have a wide range and are not flagged."""
    by_dep = long(["dep"], [("1", 100), ("2", None), ("3", None)])
    total = long([], [(130,)])
    r = sp.feasible_ranges([("dep", by_dep, ["dep"]), ("tot", total, [])], grid())
    assert r["minimo"].tolist() == pytest.approx([0.0, 0.0]) and r["maximo"].tolist() == pytest.approx([30.0, 30.0])


def test_hidden_cell_without_any_relation_is_unbounded():
    """A hidden cell no shown cell constrains has no upper bound."""
    by_dep = long(["dep"], [("1", 100), ("2", None), ("3", 4)])
    r = sp.feasible_ranges([("dep", by_dep, ["dep"])], grid())
    assert r["minimo"].iloc[0] == pytest.approx(0.0) and r["maximo"].iloc[0] == np.inf


def test_inconsistent_shown_cells_are_refused():
    """Shown cells that cannot all hold together are an error, not a pass."""
    by_dep = long(["dep"], [("1", 10), ("2", None), ("3", 10)])
    total = long([], [(5,)])
    with pytest.raises(ValueError):
        sp.feasible_ranges([("dep", by_dep, ["dep"]), ("tot", total, [])], grid())


def family(tmp_path, dep_values: list, minimum: int) -> dict:
    """Write a family: a department table (with a minimum) and a table by sex."""
    write(tmp_path, "dep.csv", pd.DataFrame({"dep": [1, 2, 3], "n": dep_values}))
    write(tmp_path, "sexo.csv", pd.DataFrame({"sexo": ["h", "m"], "n": [57, 75]}))
    return {
        "levels": {"sexo": ["h", "m"], "dep": ["1", "2", "3"]},
        "tables": [
            {"name": "dep", "path": "dep.csv", "keys": ["dep"], "value": "n", "minimum": minimum},
            {"name": "sexo", "path": "sexo.csv", "keys": ["sexo"], "value": "n"},
        ],
    }


def test_audit_family_reports_recoverable_and_small_cells(tmp_path):
    """The audit lists the exact hidden cell and a shown cell under the minimum."""
    r = sp.audit_family(family(tmp_path, [35, None, 65], 40), tmp_path)
    assert r["ocultas"] == 1
    assert r["recuperables"] == ["dep: recoverable"]
    assert r["bajo_minimo"] == ["dep: a shown cell under its minimum"]


def test_audit_family_reports_a_range_narrower_than_the_minimum(tmp_path):
    """Two hidden cells sharing a remainder of 2 are not exact, but far narrower than "under 10"."""
    fam = family(tmp_path, [130, None, None], 10)
    assert sp.audit_family(fam, tmp_path)["recuperables"] == ["dep: recoverable"]
    assert sp.audit_family(family(tmp_path, [122, None, None], 10), tmp_path)["recuperables"] == []


def test_audit_family_refuses_a_dropped_row(tmp_path):
    """A row left out of a table is a hidden cell nobody marked."""
    fam = family(tmp_path, [35, 32, 65], 10)
    write(tmp_path, "dep.csv", pd.DataFrame({"dep": [1, 3], "n": [35, 65]}))
    with pytest.raises(ValueError, match="missing from the table"):
        sp.audit_family(fam, tmp_path)


def test_audit_family_refuses_an_unknown_level(tmp_path):
    """A cell on a level the family does not know covers nothing, so its value was never checked."""
    fam = family(tmp_path, [35, 32, 65], 10)
    write(tmp_path, "sexo.csv", pd.DataFrame({"sexo": ["h", "mujer"], "n": [57, 75]}))
    with pytest.raises(ValueError, match="no known level"):
        sp.audit_family(fam, tmp_path)


def test_audit_family_refuses_a_filter_that_matches_nothing(tmp_path):
    """A renamed filter value must not turn the table into a pass."""
    fam = family(tmp_path, [35, 32, 65], 10)
    fam["tables"][1]["filter"] = {"sexo": "x"}
    with pytest.raises(ValueError, match="no cell left"):
        sp.audit_family(fam, tmp_path)


def test_audit_family_checks_shown_cells_when_nothing_is_hidden(tmp_path):
    """Totals that disagree are an error even with no hidden cell."""
    with pytest.raises(ValueError, match="inconsistent"):
        sp.audit_family(family(tmp_path, [35, 32, 66], 10), tmp_path)


def test_audit_family_accepts_a_table_filtered_on_its_key(tmp_path):
    """Clean look-alike: a table filtered to one level is complete at that level."""
    fam = family(tmp_path, [35, 32, 65], 10)
    fam["tables"][1]["filter"] = {"sexo": "h"}
    assert sp.audit_family(fam, tmp_path)["recuperables"] == []


def test_audit_family_accepts_declared_partial_cover_only(tmp_path):
    """`covers` names the levels a table holds; a row missing inside them still fails."""
    fam = family(tmp_path, [35, 32, 65], 10)
    write(tmp_path, "dep.csv", pd.DataFrame({"dep": [1, 3], "n": [35, 65]}))
    fam["tables"][0]["covers"] = {"dep": ["1", "3"]}
    assert sp.audit_family(fam, tmp_path)["recuperables"] == []
    fam["tables"][0]["covers"] = {"dep": ["1", "2", "3"]}
    with pytest.raises(ValueError, match="missing from the table"):
        sp.audit_family(fam, tmp_path)


def test_audit_family_clean(tmp_path):
    """No hidden cells and every shown cell at or above the minimum: nothing reported."""
    r = sp.audit_family(family(tmp_path, [35, 32, 65], 32), tmp_path)
    assert r == {"ocultas": 0, "bajo_minimo": [], "recuperables": []}


def test_main_exit_codes_and_report(tmp_path, capsys):
    """Exit 1 with a problem, 0 without; the report is written either way."""
    f = tmp_path / "f.json"
    out = tmp_path / "r.json"
    f.write_text(json.dumps({"emig": family(tmp_path, [35, None, 65], 0)}))
    assert sp.main([str(f), str(tmp_path), str(out)]) == 1
    assert json.loads(out.read_text())["emig"]["recuperables"] == ["dep: recoverable"]
    assert json.loads(capsys.readouterr().out) == {"familias": 1, "ocultas": 1, "problemas": 1}
    f.write_text(json.dumps({"emig": family(tmp_path, [35, 32, 65], 0)}))
    assert sp.main([str(f), str(tmp_path), str(out)]) == 0


def test_main_refuses_wrong_argument_count():
    """The CLI refuses a wrong argument count."""
    with pytest.raises(ValueError):
        sp.main(["a"])


def test_load_long_reads_a_json_total_and_adds_constant_keys(tmp_path):
    """A published JSON summary is one row; const adds a fixed key column, after the table's own keys."""
    (tmp_path / "r.json").write_text(json.dumps({"hogares_si": 46, "municipios": 4}))
    t = sp.load_long({"path": "r.json", "value": "hogares_si", "const": {"conjunto": "desarrollo"}}, tmp_path)
    assert list(t.columns) == ["conjunto", "valor", "mostrado"]
    assert t.values.tolist() == [["desarrollo", 46.0, True]]


def test_audit_family_fine_cells_from_a_table(tmp_path):
    """fine_from builds the fine cells from the real combinations only; a set total then exposes a lone hidden cell."""
    write(
        tmp_path,
        "m.csv",
        pd.DataFrame(
            {"muni": [101, 102, 103, 201, 202], "set": ["d", "d", "d", "p", "p"], "si": [10, None, 30, None, None]}
        ),
    )
    write(tmp_path, "tot.csv", pd.DataFrame({"tipo": ["1", "todos"], "si": [5, 60]}))
    fam = {
        "fine_from": {"path": "m.csv", "columns": ["set", "muni"]},
        "tables": [
            {"name": "m", "path": "m.csv", "keys": ["set", "muni"], "value": "si"},
            {"name": "tot", "path": "tot.csv", "value": "si", "filter": {"tipo": "todos"}, "const": {"set": "d"}},
        ],
    }
    r = sp.audit_family(fam, tmp_path)
    assert r["ocultas"] == 3 and r["recuperables"] == ["m: recoverable"]


def test_check_rows_flags_small_counts_and_missing_bases() -> None:
    rows = [
        {"muni_2002": 101, "y": 12, "n": 5000},
        {"muni_2002": 102, "y": 9, "n": 5000},
        {"muni_2002": 103, "y": 15, "n": 900},
        {"muni_2002": 104, "y": 15},
        {"muni_2002": 105, "y": None, "n": 600},
        {"si": 11, "hogares_base": 2000, "eventos": 9, "persona_anios": 999.5},
        {"y": float("nan"), "n": 10},
    ]
    assert sp.check_rows(rows) == [
        "row 1: y under 10",
        "row 2: y without a base of 1000",
        "row 3: y without a base of 1000",
        "row 5: eventos under 10",
        "row 5: persona_anios under 1000",
    ]


def test_check_rows_passes_the_real_agent_tables() -> None:
    tables = yaml.safe_load(Path("config/agent.yaml").read_text(encoding="utf-8"))["allowed_tables"]
    with tempfile.TemporaryDirectory() as d:
        db = f"{d}/a.duckdb"
        build(tables, db)
        con = duckdb.connect(db, read_only=True)
        for t in tables:
            cur = con.execute(f"SELECT * FROM {t['name']}")  # noqa: S608 - names from the allow-list
            cols = [c[0] for c in cur.description]
            rows = [dict(zip(cols, r, strict=True)) for r in cur.fetchall()]
            assert sp.check_rows(rows) == [], t["name"]
        con.close()


def test_check_rows_minimum_for_si_and_base_of_exactly_1000() -> None:
    """Catches a lower minimum for si, and a base of exactly 1,000 households being refused."""
    assert sp.check_rows([{"si": 9, "base": 2000}]) == ["row 0: si under 10"]
    assert sp.check_rows([{"si": 10, "base": 1000}, {"y": 10, "n": 1000}]) == []


def test_main_fails_on_a_small_shown_cell_with_nothing_recoverable(tmp_path, capsys):
    """Catches an exit code that counts only recoverable cells and lets a shown cell under its minimum through."""
    f = tmp_path / "f.json"
    f.write_text(json.dumps({"emig": family(tmp_path, [35, 32, 65], 33)}))
    assert sp.main([str(f), str(tmp_path), str(tmp_path / "r.json")]) == 1
    assert json.loads(capsys.readouterr().out) == {"familias": 1, "ocultas": 0, "problemas": 1}


def test_a_part_above_its_total_is_refused_with_nothing_hidden():
    """Catches a consistency check that allows negative cells: 10 in a part of 5 needs a cell of -5."""
    part = long(["dep"], [("1", 10)])
    total = long([], [(5,)])
    with pytest.raises(ValueError, match="inconsistent"):
        sp.feasible_ranges([("dep", part, ["dep"]), ("tot", total, [])], grid())


@pytest.mark.parametrize("status", [1, 4], ids=["iteration limit", "numerical trouble"])
@pytest.mark.parametrize("call", [0, 1, 2])
def test_a_solver_that_gave_up_is_not_read_as_an_answer(monkeypatch, status, call):
    """Catches a feasibility check or a range taken from a linprog run that stopped without a solution."""
    real, calls = sp.linprog, []

    def gives_up(*args, **kwargs):
        res = real(*args, **kwargs)
        if len(calls) == call:
            res.status, res.fun = status, 123.0
        calls.append(call)
        return res

    monkeypatch.setattr(sp, "linprog", gives_up)
    with pytest.raises(RuntimeError, match=f"status {status}"):
        sp.feasible_ranges([("dep", long(["dep"], [("1", None), ("2", 3)]), ["dep"])], grid())


def test_check_rows_reports_a_low_count_and_its_missing_base_together() -> None:
    """A made-up count under its minimum does not hide that the row shows no base."""
    assert sp.check_rows([{"y": 3}]) == ["row 0: y under 10", "row 0: y without a base of 1000"]


def test_complementary_repeats_until_no_line_has_a_single_hidden_cell():
    """The rule is repeated until it holds in every row and column, on an invented table."""
    t = pd.DataFrame([[np.nan, 10, 98, 99], [20, 50, 60, 70], [40, 30, 80, 90]])
    want = pd.DataFrame([[np.nan, np.nan, 98, 99], [np.nan, np.nan, 60, 70], [np.nan, np.nan, 80, 90]])
    pd.testing.assert_frame_equal(sp.complementary(t), want.astype(float))


def test_check_rows_refuses_a_count_of_zero_and_a_base_of_999() -> None:
    """Both limits are exact, on invented rows."""
    assert sp.check_rows([{"y": 0, "n": 5000}]) == ["row 0: y under 10"]
    assert sp.check_rows([{"y": 10, "n": 999}, {"si": 10, "hogares_base": 999}]) == [
        "row 0: y without a base of 1000",
        "row 1: si without a base of 1000",
    ]


def remittances(tmp_path, counts: list[int], shown: list[int], base: int = 6000, first_base: int | None = None) -> dict:
    """Audit invented places in the real family, published by the study's own remittance rule; `counts` are hidden."""
    si = [*shown, *counts, 50, 60]
    places = len(shown) + len(counts)
    n = [base] * len(si)
    n[len(shown)] = first_base or base
    c = pd.DataFrame({"muni_2002": range(101, 101 + len(si)), "departamento": [1] * places + [2, 2], "si": si})
    table = rm.publish(c.assign(no=np.array(n) - c["si"], no_declarado=0), {2})
    assert table.loc[~table["mostrado"], "muni_2002"].tolist() == [101 + len(shown) + i for i in range(len(counts))]
    for folder in ("remesas", "tipos_hogares"):
        (tmp_path / "reports" / folder).mkdir(parents=True)
    table.to_csv(tmp_path / "reports/remesas/remesas_municipio.csv", index=False)
    total = pd.DataFrame({"tipo": ["todos"], "indicador": ["remesas"], "si": [sum(si[:places])]})
    total.to_csv(tmp_path / "reports/tipos_hogares/bienes.csv", index=False)
    (tmp_path / "reports/remesas/resumen.json").write_text(json.dumps({"hogares_si": sum(si)}))
    return sp.audit_family(FAMILIES["remesas"], tmp_path)


@pytest.mark.parametrize(
    ("counts", "found"),
    [([9, 9, 9], True), ([9, 9, 8], True), ([2, 5, 8], False), ([0, 0, 0], True), ([9, 9, 9, 1], True)],
)
def test_counts_known_to_be_small_must_all_stay_possible(tmp_path, counts, found):
    """Three or more invented counts, all under 10 by the rule: a total near the most or least they can hold fails."""
    assert remittances(tmp_path, counts, [100, 300])["recuperables"] == (
        ["remesas_municipio: recoverable"] if found else []
    )


def test_two_hidden_counts_may_hold_the_added_cell(tmp_path):
    """Clean look-alike: 9 and 9 share 18, but 4 and 14 would look the same, since the rule may have added one."""
    assert remittances(tmp_path, [9, 9], [100, 300])["recuperables"] == []


def test_the_added_cell_is_no_larger_than_the_smallest_shown(tmp_path):
    """The rule adds the smallest shown count: beside a shown 50, a rest of 55 leaves 5 to 9 for the small one."""
    assert remittances(tmp_path, [6, 49], [50, 300])["recuperables"] == ["remesas_municipio: recoverable"]


def test_a_place_hidden_for_its_few_households_is_not_taken_as_small(tmp_path):
    """An invented place of 900 households may hold any count; with it, two others under 10 stay open."""
    assert remittances(tmp_path, [400, 9, 9], [500, 700], first_base=900)["recuperables"] == []


def test_a_count_hidden_for_its_few_no_answers_is_not_taken_as_small(tmp_path):
    """An invented place where all but 4 of 1,000 say yes is hidden too, and must not make the cells inconsistent."""
    assert remittances(tmp_path, [996, 5, 4], [997, 998], base=1000 + 10, first_base=1000)["recuperables"] == []


def test_too_many_cases_are_refused_not_skipped():
    with pytest.raises(RuntimeError, match="cases"):
        sp._product([[(0.0, 9.0), (991.0, 1000.0)]] * 13)


def test_a_failing_report_names_no_cell_and_no_value(tmp_path):
    """The report is a tracked file: a failure names the table only."""
    f, out = tmp_path / "f.json", tmp_path / "r.json"
    f.write_text(json.dumps({"emig": family(tmp_path, [7, None, 65], 10)}))
    assert sp.main([str(f), str(tmp_path), str(out)]) == 1
    assert json.loads(out.read_text())["emig"] == {
        "bajo_minimo": ["dep: a shown cell under its minimum"],
        "ocultas": 1,
        "recuperables": ["dep: recoverable"],
    }


@pytest.mark.parametrize("shown", ["7*", "<10", "1,200"])
def test_a_shown_cell_that_is_not_a_plain_number_is_refused(tmp_path, shown):
    """An invented "7*" can be read by anyone; it is not a hidden cell."""
    write(tmp_path, "t.csv", pd.DataFrame({"dep": ["1", "2"], "n": ["100", shown]}))
    with pytest.raises(ValueError, match="not a plain number") as error:
        sp.load_long({"path": "t.csv", "keys": ["dep"], "value": "n"}, tmp_path)
    assert shown not in str(error.value)


def test_a_blank_cell_is_hidden_not_refused(tmp_path):
    """Clean look-alike: empty and white space are hidden cells."""
    write(tmp_path, "t.csv", pd.DataFrame({"dep": ["1", "2", "3"], "n": ["100", "", "  "]}))
    t = sp.load_long({"path": "t.csv", "keys": ["dep"], "value": "n"}, tmp_path)
    assert t["mostrado"].tolist() == [True, False, False]


def crossings(small: bool) -> pd.DataFrame:
    """Invented person-year cells; with `small`, four groups of women under 20 have fewer than 10 departures."""
    keys = ["sex", "age_b", "area", "ident"]
    c = pd.MultiIndex.from_product([[1, 2], range(10, 60, 5), [1, 2], [1, 2, 3, 4]], names=keys).to_frame(index=False)
    c = c.assign(py=2000, ev=20 + np.arange(len(c)) % 37)
    few = {(2, 15, 1, 2): 7, (2, 15, 2, 3): 4, (2, 10, 1, 2): 5, (2, 10, 2, 3): 6}
    return c.assign(
        ev=[
            few.get(k, e) if small else e
            for k, e in zip(c[keys].itertuples(index=False, name=None), c["ev"], strict=True)
        ]
    )


@pytest.mark.parametrize("small", [True, False])
def test_crossings_that_share_totals_are_audited_together(tmp_path, small):
    """Crossing 4 hides two groups in a row, and crossings 2 and 3 give each back; with none small, nothing fails."""
    (tmp_path / "reports/probabilidades").mkdir(parents=True)
    c = crossings(small)
    for n in (1, 2, 3, 4):
        table = tb.table(c, np.full(len(c), 0.01), None, *tb.CROSSINGS[n])
        table.to_csv(tmp_path / f"reports/probabilidades/cruce_{n}.csv", index=False)
    got = sp.audit_family(FAMILIES["cruces_1_a_4_eventos"], tmp_path)
    assert got["recuperables"] == (["cruce_4: recoverable"] if small else [])
    alone = {"levels": FAMILIES["cruces_1_a_4_eventos"]["levels"], "tables": []}
    alone["levels"] = {k: v for k, v in alone["levels"].items() if k != "age_b"}
    alone["levels"]["age_g"] = ["10-14", "15-19", "20-29", "30-44", "45-59"]
    alone["tables"] = [t for t in FAMILIES["cruces_1_a_4_eventos"]["tables"] if t["name"] == "cruce_4"]
    assert sp.audit_family(alone, tmp_path)["recuperables"] == []  # why they must be audited together


@pytest.mark.parametrize("hide", [True, False])
def test_emigrant_tables_are_audited_together(tmp_path, hide):
    """The three tables share their totals by period: one invented empty cell by area comes back from the others."""
    fam = FAMILIES["emigrantes_por_periodo"]
    (tmp_path / "reports/emigrantes").mkdir(parents=True)
    for spec in fam["tables"]:
        grid = pd.MultiIndex.from_product([fam["levels"][k] for k in spec["keys"]], names=spec["keys"])
        t = pd.DataFrame(3600 // len(grid), index=grid, columns=spec["melt"]).astype(object)
        if hide and spec["keys"] == ["area"]:
            t.iloc[0, 0] = None
        t.reset_index().to_csv(tmp_path / spec["path"], index=False)
    got = sp.audit_family(fam, tmp_path)["recuperables"]
    assert got == (["emigrantes_area: recoverable"] if hide else [])


def test_check_rows_knows_the_emigrant_columns() -> None:
    """Invented rows: a small count by year or period is refused; households with no answer are not emigrants."""
    assert sp.check_rows([{"emigrantes": 3}, {"2008-2012": 3, "2013-2018": 40, "no_declarado": 9}]) == [
        "row 0: emigrantes under 10",
        "row 1: 2008-2012 under 10",
        "row 1: no_declarado under 10",
    ]
    assert sp.check_rows([{"emigrantes": 10}, {"hogares_base": 5000, "no_declarado": 3}]) == []


@pytest.mark.parametrize("more", [{"filter": {"k": "y"}}, {"melt": ["v"], "melt_key": "m"}])
def test_reasons_are_refused_when_their_rows_would_not_match(tmp_path: Path, more: dict) -> None:
    """load_long drops the rows of k = x, so the bases 10 and 20 stood beside the counts of the other two rows."""
    pd.DataFrame({"k": ["x", "x", "y", "y"], "g": [1, 2, 1, 2], "v": [5, 6, 7, 8], "n": [10, 20, 1000, 2000]}).assign(
        s="a"
    ).to_csv(tmp_path / "t.csv", index=False)
    spec = {"name": "t", "path": "t.csv", "keys": ["g"], "value": "v", "hidden_by": {"base": "n", "set": "s"}}
    assert sp.load_reasons(spec, tmp_path)["base"].tolist() == [10, 20, 1000, 2000]
    with pytest.raises(ValueError, match="hidden_by can't be used with filter or melt"):
        sp.load_reasons(spec | more, tmp_path)


def test_the_second_reason_is_kept_up_to_its_first_count():
    """Of 2,000 homes, 1,991 to 2,000 leave fewer than 10 "no" answers; a top of 1,990 rules them all out."""
    assert sp.small_branches(2000, 1991, 10, 1000) == [(0, 9), (1991, 2000)]
    assert sp.small_branches(2000, 1990, 10, 1000) == [(0, 9)]
    assert sp.small_branches(1000, 1000, 10, 1000) == [(0, 9), (991, 1000)]
    assert sp.small_branches(999, 999, 10, 1000) == [(0, 999)]


@pytest.mark.parametrize(
    ("bases", "shown", "added"),
    [
        ((2000, 500), 30, [((10, 30), (0, 500))]),  # only the first can be the added cell
        ((2000, 3000), 30, [((10, 30), (0, 9)), ((0, 9), (10, 30))]),
        ((1000, 500), 995, [((10, 990), (0, 500))]),  # at the least base, and no more than its base allows
        ((2000, 500), 10, [((10, 10), (0, 500))]),
        ((2000, 500), 9, []),
        ((2000, 500, 0), 30, [((10, 30), (0, 500), (0, 0))]),  # an empty place does not count as a hidden cell
    ],
)
def test_the_added_cell_is_looked_for_in_its_own_set(bases: tuple, shown: int, added: list) -> None:
    """The smallest shown count of another set (12) says nothing about this one."""
    hidden = pd.DataFrame({"valor": np.nan, "mostrado": False, "base": bases, "grupo": "a"})
    seen = pd.DataFrame({"valor": [shown, 1990.0, 12.0], "mostrado": True, "base": 2000, "grupo": ["a", "a", "b"]})
    first = tuple((0, b) if b < 1000 else (0, 9) for b in bases)
    got = sp.reader_cases(pd.concat([seen, hidden], ignore_index=True), [100.0] * len(bases), 10, 1000)
    assert got == [first, *added]


def test_a_small_place_keeps_all_its_counts_and_any_other_its_reason():
    assert sp.stays_open({0, 1, 2, 3}, [(0, 3)], 10, 1000, 3)
    assert not sp.stays_open({0, 1, 2}, [(0, 3)], 10, 1000, 3)
    assert not sp.stays_open(set(range(20, 30)), [(0, 9)], 10, 1000, 1000)
