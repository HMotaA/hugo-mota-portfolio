"""Tests for src/remittances.py (B-050): municipal share of households receiving remittances. Synthetic files only."""

import json

import numpy as np
import pandas as pd
import pytest
from scipy.stats import binomtest

from src import remittances as rm


def hogar(tmp_path, rows: list[tuple[str, str]]) -> str:
    """Write a household file with MUNICIPIO and PCH15 (as text, padded like the real file) plus a decoy column."""
    p = tmp_path / "HOGAR.csv"
    df = pd.DataFrame({"DEPARTAMENTO": ["9"] * len(rows), "MUNICIPIO": [m for m, _ in rows],
                       "PCH15": [v for _, v in rows], "PEI1": ["1"] * len(rows)})
    p.write_text("﻿" + df.to_csv(index=False), encoding="utf-8")
    return str(p)


def test_load_codes_yes_no_and_other(tmp_path):
    """1 and 2 are kept; blanks, spaces and any other code become 0; MUNICIPIO is an integer."""
    h = rm.load(hogar(tmp_path, [(" 101", "1"), ("101", " 2 "), ("102", ""), ("102", "9"), ("103", "1")]))
    assert list(h.columns) == ["muni", "pch15"]
    assert h["muni"].tolist() == [101, 101, 102, 102, 103] and str(h["muni"].dtype) == "int64"
    assert h["pch15"].tolist() == [1, 2, 0, 0, 1]


def test_by_municipality_uses_parent_codes():
    """A 2018 municipality is counted in its 2002 parent; others keep their own code."""
    h = pd.DataFrame({"muni": [101, 101, 1021, 1002, 1002, 1002], "pch15": [1, 2, 1, 2, 0, 1]})
    c = rm.by_municipality(h, {1021: 1002})
    assert list(c.columns) == ["muni_2002", "departamento", "si", "no", "no_declarado"]
    assert c.to_dict("list") == {"muni_2002": [101, 1002], "departamento": [1, 10], "si": [1, 2], "no": [1, 1],
                                 "no_declarado": [0, 1]}


def test_wilson_matches_an_independent_implementation():
    """Wilson bounds agree with scipy's binomtest (method wilson)."""
    k, n = np.array([0, 3, 17, 250, 999]), np.array([12, 40, 17, 1000, 1000])
    lo, hi = rm.wilson(k, n, rm.Z95)
    for i in range(len(k)):
        ci = binomtest(int(k[i]), int(n[i])).proportion_ci(0.95, method="wilson")
        assert lo[i] == pytest.approx(ci.low, abs=1e-12) and hi[i] == pytest.approx(ci.high, abs=1e-12)


def counts(si: list[int], no: list[int], nd: list[int], munis: list[int]) -> pd.DataFrame:
    """Build a by_municipality-shaped frame."""
    return pd.DataFrame({"muni_2002": munis, "departamento": [m // 100 for m in munis], "si": si, "no": no,
                         "no_declarado": nd})


def test_publish_thresholds_on_and_past_the_boundary():
    """Shown only when si >= 10, no >= 10 and base >= 1000; hidden rows keep base and not-declared, blank the rest."""
    c = counts([10, 9, 10, 500, 400, 500, 300], [990, 991, 9, 500, 599, 500, 700], [1, 2, 3, 4, 5, 6, 7],
               [101, 102, 103, 104, 105, 201, 202])
    t = rm.publish(c, {2})
    assert list(t.columns) == rm.COLUMNS
    assert t["mostrado"].tolist() == [True, False, False, True, False, True, True]
    assert t["hogares_base"].tolist() == [1000, 1000, 19, 1000, 999, 1000, 1000]
    assert t["no_declarado"].tolist() == [1, 2, 3, 4, 5, 6, 7]
    assert t["conjunto"].tolist() == ["desarrollo"] * 5 + ["prueba"] * 2
    hidden = ~t["mostrado"]
    assert t.loc[hidden, ["cuota", "ic_inf", "ic_sup"]].isna().all().all()
    assert t.loc[hidden, "si"].isna().all()
    assert t.loc[0, "si"] == 10 and t.loc[3, "si"] == 500
    assert t.loc[3, "cuota"] == pytest.approx(0.5)
    lo, hi = rm.wilson(np.array([500]), np.array([1000]), rm.Z95)
    assert t.loc[3, "ic_inf"] == pytest.approx(lo[0]) and t.loc[3, "ic_sup"] == pytest.approx(hi[0])


def test_complementary_hides_the_smallest_shown_when_one_is_hidden():
    """One hidden municipality in a set: the shown one with the fewest si (first by code on a tie) is hidden too."""
    c = counts([5, 300, 200, 200, 400], [1995, 700, 800, 800, 600], [0] * 5, [101, 102, 103, 104, 201])
    t = rm.publish(c, {2})
    assert t["mostrado"].tolist() == [False, True, False, True, True]


def test_complementary_not_triggered_by_two_hidden_or_by_an_empty_base():
    """Two hidden in a set need nothing more; a hidden row with base 0 does not count as hidden."""
    two = rm.publish(counts([5, 6, 300, 200], [1995, 1994, 700, 800], [0] * 4, [101, 102, 103, 104]), set())
    assert two["mostrado"].tolist() == [False, False, True, True]
    empty = rm.publish(counts([0, 300, 200], [0, 700, 800], [3, 0, 0], [101, 102, 103]), set())
    assert empty["mostrado"].tolist() == [False, True, True]


def test_complementary_runs_per_set():
    """A single hidden test municipality is complemented within the test set only."""
    c = counts([300, 200, 5, 300, 250], [700, 800, 1995, 700, 750], [0] * 5, [101, 102, 201, 202, 203])
    t = rm.publish(c, {2})
    assert t["mostrado"].tolist() == [True, True, False, True, False]


def test_publish_never_reveals_a_small_count():
    """From any shown row, si and base - si are at least 10 and base at least 1000; no set has a single hidden row."""
    rng = np.random.default_rng(3)
    si = rng.integers(0, 60, 200).tolist()
    no = rng.integers(900, 1100, 200).tolist()
    t = rm.publish(counts(si, no, [0] * 200, list(range(101, 301))), {2})
    s = t[t["mostrado"]]
    assert (s["si"] >= rm.MIN_CELL).all() and ((s["hogares_base"] - s["si"]) >= rm.MIN_CELL).all()
    assert (s["hogares_base"] >= rm.MIN_BASE).all()
    assert t.loc[~t["mostrado"], "si"].isna().all()
    for c in ("desarrollo", "prueba"):
        x = t[(t["conjunto"] == c) & (t["hogares_base"] > 0)]
        assert (~x["mostrado"]).sum() != 1
    assert 0 < len(s) < 200


def test_main_writes_table_and_summary(tmp_path, capsys):
    """The CLI writes both files with national totals and prints the same summary."""
    rows = [("101", "1")] * 12 + [("101", "2")] * 990 + [("101", "")] * 2 + [("1021", "1")] * 3 + \
        [("1002", "2")] * 1040 + [("1305", "1")] * 11 + [("1305", "2")] * 989 + [("1306", "1")] * 20 + \
        [("1306", "2")] * 980
    xw = tmp_path / "xw.csv"
    xw.write_text("cod_2018,municipio_2018,departamento,cod_padre_2018,padre_2002,decreto,fuente_tipo\n"
                  "1021,X,Suchitepéquez,1002,Y,D,p\n", encoding="utf-8")
    tj = tmp_path / "t.json"
    tj.write_text(json.dumps({"test_departments": ["Suchitepéquez"]}), encoding="utf-8")
    out = tmp_path / "out"
    assert rm.main([hogar(tmp_path, rows), str(xw), str(tj), str(out)]) == 0
    t = pd.read_csv(out / "remesas_municipio.csv")
    assert t["muni_2002"].tolist() == [101, 1002, 1305, 1306]
    assert t["mostrado"].tolist() == [True, False, True, True]
    assert t["conjunto"].tolist() == ["desarrollo", "prueba", "desarrollo", "desarrollo"]
    assert t["hogares_base"].tolist() == [1002, 1043, 1000, 1000]
    s = json.loads((out / "resumen.json").read_text())
    assert s == {"hogares_si": 46, "hogares_no": 3999, "hogares_no_declarado": 2, "municipios": 4,
                 "municipios_mostrados": 3}
    assert json.loads(capsys.readouterr().out) == s


def test_main_refuses_wrong_argument_count():
    """The CLI refuses a wrong argument count."""
    with pytest.raises(ValueError):
        rm.main(["a", "b"])


def test_publish_hides_a_municipality_where_almost_everyone_receives():
    """The minimum of 10 holds for both answers, on invented counts."""
    t = rm.publish(counts([1991, 1990, 300, 1995], [9, 10, 700, 5], [0] * 4, [101, 102, 103, 104]), set())
    assert t["mostrado"].tolist() == [False, True, True, False]
    assert t.loc[[0, 3], ["si", "cuota", "ic_inf", "ic_sup"]].isna().all().all()
