"""Tests for the T-107 draws in src/eval_sets.py (page split, representative set, column sets, decoys). Synthetic."""

import subprocess

import numpy as np
import pytest

from src import eval_sets as es

OK = "verificado: suma de municipios = departamento"
A1 = "verificado A1: dos lectores + suma"


DEFAULTS = {"value": 5, "estado": OK, "box": True, "cuadro": "A1", "dept": "D", "var": "v", "tilted": False}


def cell(cid, page, value=5, **kw):
    o = {**DEFAULTS, "value": value, **kw}
    return {
        "cell_id": cid,
        "page": page,
        "value": o["value"],
        "estado": o["estado"],
        "box": [0, 0, 1, 1] if o["box"] else None,
        "cuadro": o["cuadro"],
        "departamento": o["dept"],
        "variable": o["var"],
        "tilted_page": o["tilted"],
        "lectores": "",
    }


def test_page_split_rule():
    cells = [cell(f"c{p}", p) for p in range(10, 60)]  # 50 pages
    cells += [cell("dud", 99, estado="dudoso: sin valor aceptado"), cell("nobox", 98, box=False)]
    cells += [cell("hard", 89, box=False, estado=A1)]
    split = es.page_split(cells, {"hard", "c11"})
    assert {p for p, s in split.items() if s == "test"} == {10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 11, 89}
    rest = sorted(p for p in range(10, 60) if p not in {10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 11})
    val = sorted(int(p) for p in np.random.default_rng(20261214).choice(rest, 4, replace=False))
    assert sorted(p for p, s in split.items() if s == "validation") == val
    assert sum(s == "train" for s in split.values()) == 35
    assert 99 not in split
    assert 98 not in split


@pytest.mark.parametrize(
    ("value", "stratum"), [(0, "1-2"), (7, "1-2"), (99, "1-2"), (100, "3"), (9999, "4"), (10000, "5+"), (942348, "5+")]
)
def test_digits(value, stratum):
    assert es.digits(value) == stratum


def test_allocate_minimum_then_largest_remainder():
    got = es.allocate({("A", 0, False): 10, ("A", 1, False): 100, ("B", 0, True): 1000, ("C", 2, False): 2000}, 400, 30)
    # minimums 10, 30, 30, 30 = 100; 300 left over room 0, 70, 970, 1970 (total 3010)
    assert got == {("A", 0, False): 10, ("A", 1, False): 37, ("B", 0, True): 127, ("C", 2, False): 226}
    assert sum(got.values()) == 400


def test_allocate_ties_go_in_key_order():
    got = es.allocate({("A", 0, False): 40, ("B", 0, False): 40, ("C", 0, False): 40}, 100, 30)
    assert got == {("A", 0, False): 34, ("B", 0, False): 33, ("C", 0, False): 33}


def test_representative_strata_exclusions():
    split = {1: "test", 2: "train"}
    cells = [
        cell("ok", 1, 12345),
        cell("a1", 1, 7, estado=A1 + " (relectura ciega)", tilted=True),
        cell("tr", 2),
        cell("nobox", 1, box=False),
        cell("hard", 1),
        cell("dud", 1, estado="dudoso: sin valor aceptado"),
        cell("der", 1, estado=OK + " (derivado de identidad de fila)"),
        cell("tom", 1, estado=OK + " (tomado de D1 (x))"),
        cell("res", 1, estado=OK + " (resuelto: lectura que cuadra la columna)"),
        cell("a4", 1, estado="verificado A4: identidad de fila + suma de columna"),
        cell("p89", 1, estado=A1 + " (página 89, captura)"),
        cell("b", 1, 100, cuadro="B3"),
    ]
    assert es.representative_strata(cells, split, {"hard"}) == {
        ("A", 0, True): ["a1"],
        ("A", 3, False): ["ok"],
        ("B", 1, False): ["b"],
    }


def test_representative_draws_counts_from_sorted_ids():
    cells = [cell(f"x{i:03d}", 1, 5) for i in range(3000)] + [cell(f"y{i}", 1, 123, cuadro="D4") for i in range(20)]
    rows = es.representative(cells, {1: "test"}, set(), np.random.default_rng(3))
    assert len(rows) == 2500
    assert len({r["cell_id"] for r in rows}) == 2500
    assert sum(r["stratum"] == "D|3|flat" for r in rows) == 20
    rng = np.random.default_rng(3)
    first = sorted(rng.choice(sorted(f"x{i:03d}" for i in range(3000)), 2480, replace=False))
    assert [r["cell_id"] for r in rows if r["stratum"] == "A|1-2|flat"] == first


def test_eligible_columns_whole_column_rule():
    split = {1: "test", 2: "validation"}
    cells = [
        cell("a", 1, var="ok"),
        cell("b", 1, var="ok"),
        cell("c", 1, var="mixed"),
        cell("d", 2, var="mixed"),
        cell("e", 1, var="nobox"),
        cell("f", 1, var="nobox", box=False),
        cell("g", 1, var="hard"),
        cell("h", 1, var="dud", estado="dudoso"),
        cell("i", 2, var="val"),
    ]
    assert es.eligible_columns(cells, split, "test", {"g"}) == [("A1", "D", "ok")]
    assert es.eligible_columns(cells, split, "validation", set()) == [("A1", "D", "val")]


def test_decoys_family_share_page89_and_no_reuse():
    split = {1: "test", 89: "test", 2: "train"}
    cells = [cell(f"a{i:02d}", 1) for i in range(40)] + [cell(f"p{i:02d}", 89, box=False, estado=A1) for i in range(40)]
    cells += [cell(f"b{i:02d}", 1, cuadro="B1") for i in range(40)] + [cell(f"t{i}", 2) for i in range(40)]
    set_rows = [cell(f"s{i}", 1) for i in range(30)] + [cell(f"q{i}", 89, box=False) for i in range(20)]
    set_rows += [cell(f"r{i}", 1, cuadro="B1") for i in range(4)]
    used = {"a00", "p00"}
    out = es.decoy_pool(cells, set_rows, used, split, np.random.default_rng(0))
    assert sum(x.startswith("a") for x in out) == 3
    assert sum(x.startswith("p") for x in out) == 2
    assert sum(x.startswith("b") for x in out) == 0  # round(0.4) = 0
    assert not any(x.startswith("t") for x in out)
    assert "a00" not in out
    assert "p00" not in out
    assert set(out) <= used


def test_printed_checks_and_column_set(tmp_path):
    (tmp_path / "cuadro_A3_departamentos.csv").write_text(
        "departamento,jefe_hogar,hijo\nTotal País,10,20\nZacapa,1684,\n", encoding="utf-8"
    )
    (tmp_path / "cuadro_16_hogares_con_emigrante_1992_2002_departamentos.csv").write_text(
        "departamento,pct_total,estado\nZacapa,3.1,verificado: dos lectores + suma + fila\n", encoding="utf-8"
    )
    checks = es.printed_checks(tmp_path)
    assert checks == {
        ("A3", "Total País", "jefe_hogar"): 10,
        ("A3", "Total País", "hijo"): 20,
        ("A3", "Zacapa", "jefe_hogar"): 1684,
    }
    keys = [("A3", f"d{i:03d}", "v") for i in range(200)]
    cells = [cell(f"{k[1]}-{j}", 1, cuadro="A3", dept=k[1]) for k in keys for j in range(2)]
    got = es.column_set(cells, keys, {k: 7 for k in keys}, np.random.default_rng(1))
    picks = sorted(int(i) for i in np.random.default_rng(1).choice(200, 120, replace=False))
    assert [g["departamento"] for g in got] == [keys[i][1] for i in picks]
    assert got[0]["cell_ids"] == [f"{got[0]['departamento']}-0", f"{got[0]['departamento']}-1"]
    assert got[0]["printed_check"] == 7


def test_draw_sets_stops_on_small_train():
    cells = [cell(f"c{p}", p) for p in range(1, 40)]
    with pytest.raises(RuntimeError, match="fewer than 30000"):
        es.draw_sets(cells, set(), {})


def test_prereg_commit_refuses_a_changed_file(tmp_path):
    def git(*a):
        subprocess.run(["git", "-C", str(tmp_path), *a], check=True, capture_output=True)  # noqa: S603, S607

    git("init", "-q")
    (tmp_path / "docs").mkdir()
    rule = tmp_path / es.PREREG
    rule.write_text("rule\n", encoding="utf-8")
    git("add", ".")
    git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "rule")
    assert len(es.prereg_commit(tmp_path)) >= 7
    rule.write_text("rule changed\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="differs from its last commit"):
        es.prereg_commit(tmp_path)
