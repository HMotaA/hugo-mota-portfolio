"""Tests for src/spatial_stability.py (B-053): reading the spatial stability refits, on synthetic refit files."""

import json

import numpy as np
import pandas as pd
import pytest

from src import part2 as p2
from src import spatial_stability as ss


def put(work, grafo: str, modelo: str, k: int, rows: list[tuple[str, float]] | None) -> None:
    """Write one refit file (rows of termino, estimado) or, with None, its failure file."""
    d = work / grafo / modelo
    d.mkdir(parents=True, exist_ok=True)
    if rows is None:
        (d / f"{k:03d}.fail").write_text("error", encoding="utf-8")
    else:
        pd.DataFrame({"modelo": modelo, "termino": [t for t, _ in rows], "estimado": [e for _, e in rows],
                      "ee": 0.1, "edf_espacial": 5.0}).to_csv(d / f"{k:03d}.csv", index=False)


def test_load_refits_counts_failures_and_keeps_k(tmp_path):
    """Successes keep modelo, termino, estimado and k; failures are counted per model."""
    put(tmp_path, "g", "Age", 0, [("Age", 0.5), ("m_Age", 1.0)])
    put(tmp_path, "g", "Age", 1, None)
    put(tmp_path, "g", "Farm", 0, [("Farm", -0.2)])
    put(tmp_path, "g", "Farm", 1, [("Farm", -0.3)])
    est, fails = ss.load_refits(tmp_path, "g", ["Age", "Farm"], 2)
    assert fails == {"Age": 1, "Farm": 0}
    assert list(est.columns) == ["modelo", "termino", "estimado", "k"]
    assert est.values.tolist() == [["Age", "Age", 0.5, 0], ["Age", "m_Age", 1.0, 0], ["Farm", "Farm", -0.2, 0],
                                   ["Farm", "Farm", -0.3, 1]]


def test_load_refits_refuses_an_incomplete_run(tmp_path):
    """A refit with neither a result nor a failure file means the run is not finished."""
    put(tmp_path, "g", "Age", 0, [("Age", 0.5)])
    with pytest.raises(ValueError):
        ss.load_refits(tmp_path, "g", ["Age"], 2)


def full_and_part2() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Full spatial fits (own and other terms) and Part 2's stable calls."""
    full = pd.DataFrame({"modelo": ["Age", "Age", "Farm", "Labour"], "termino": ["Age", "m_Age", "Farm", "Labour"],
                         "estimado": [0.5, 9.0, -0.4, 0.3], "ee": [0.1, 0.1, 0.1, 0.2], "edf_espacial": 5.0})
    part2 = pd.DataFrame({"modelo": ["Age", "Farm", "Labour"], "termino": ["Age", "Farm", "Labour"],
                          "estable": [True, True, False]})
    return full, part2


def refits(values: dict[str, list[float]]) -> pd.DataFrame:
    """Refit estimates per model (own term only), k = 0, 1, ..."""
    return pd.DataFrame([{"modelo": m, "termino": m, "estimado": v, "k": k}
                         for m, vs in values.items() for k, v in enumerate(vs)])


def test_stability_reads_held_changed_and_own_terms_only():
    """Own terms only; sign share against the full fit; held when stable in both, changed when not."""
    full, part2 = full_and_part2()
    r = refits({"Age": [0.4, 0.6, 0.3, -0.1, 0.2], "Farm": [-0.1, 0.2, 0.3, -0.2, 0.1],
                "Labour": [0.1, 0.2, 0.3, 0.4, 0.5]})
    t = ss.stability(full, r, {"Age": 0, "Farm": 0, "Labour": 0}, part2, 5)
    assert list(t.columns) == ss.COLUMNS
    assert t["termino"].tolist() == ["Age", "Farm", "Labour"]
    assert t["signo_estable"].tolist() == pytest.approx([0.8, 0.4, 1.0])
    assert t["ic_inf"].tolist() == pytest.approx([0.5 - ss.Z95 * 0.1, -0.4 - ss.Z95 * 0.1, 0.3 - ss.Z95 * 0.2])
    assert t["estable_espacial"].tolist() == [True, False, False]
    assert t["estable_parte2"].tolist() == [True, True, False]
    assert t["lectura"].tolist() == ["se mantiene", "cambia", ""]
    assert t["ajustes_ok"].tolist() == [5, 5, 5] and t["ajustes_fallidos"].tolist() == [0, 0, 0]


def test_stability_not_assessable_above_ten_percent_failures():
    """More than 10% failed refits: no reading and no spatial call; exactly 10% is still read."""
    full, part2 = full_and_part2()
    r = refits({"Age": [0.4] * 18, "Farm": [-0.5] * 17, "Labour": [0.1] * 20})
    t = ss.stability(full, r, {"Age": 2, "Farm": 3, "Labour": 0}, part2, 20)
    assert t["lectura"].tolist() == ["se mantiene", "no evaluable", ""]
    assert t["estable_espacial"].isna().tolist() == [False, True, False]
    assert t["ajustes_fallidos"].tolist() == [2, 3, 0] and t["ajustes_ok"].tolist() == [18, 17, 20]


def test_stability_interval_must_exclude_zero():
    """A sign share of 1 is not enough when the full fit's 95% interval includes 0."""
    full, part2 = full_and_part2()
    full.loc[0, "ee"] = 0.3
    r = refits({"Age": [0.4] * 5, "Farm": [-0.5] * 5, "Labour": [0.1] * 5})
    t = ss.stability(full, r, {"Age": 0, "Farm": 0, "Labour": 0}, part2, 5)
    assert t["estable_espacial"].tolist() == [False, True, False]
    assert t["lectura"].tolist() == ["cambia", "se mantiene", ""]


def test_summary_counts():
    """The summary counts per graph, failures once per model."""
    t = pd.DataFrame({"modelo": ["A", "A", "B"], "estable_parte2": [True, False, True],
                      "estable_espacial": pd.array([True, False, pd.NA], dtype="boolean"),
                      "lectura": ["se mantiene", "", "no evaluable"], "ajustes_fallidos": [2, 2, 30]})
    assert ss.summary(t) == {"terminos": 3, "estables_parte2": 2, "estables_espaciales": 1, "se_mantiene": 1,
                             "cambia": 0, "no_evaluable": 1, "ajustes_fallidos": 32}


def test_main_writes_one_table_per_graph(tmp_path, monkeypatch, capsys):
    """Main reads every graph's refits for the first 10 models and writes the tables and the summary."""
    monkeypatch.setattr(p2, "N_SUB", 2)
    modelos = [n for n, _ in p2.model_specs()[:10]]
    rows, part2 = [], []
    for m in modelos:
        for term in p2.NODES[m]:
            rows.append({"modelo": m, "termino": term, "estimado": 1.0, "ee": 0.1, "edf_espacial": 5.0})
            part2.append({"modelo": m, "termino": term, "estable": True})
        for g in ("a", "b"):
            for k in range(2):
                put(tmp_path / "w", g, m, k, [(term, 0.5) for term in p2.NODES[m]])
    pd.DataFrame(rows).to_csv(tmp_path / "full.csv", index=False)
    pd.DataFrame(part2).to_csv(tmp_path / "p2.csv", index=False)
    out = tmp_path / "out"
    assert ss.main([str(tmp_path / "w"), str(tmp_path / "p2.csv"), str(out), f"a={tmp_path / 'full.csv'}",
                    f"b={tmp_path / 'full.csv'}"]) == 0
    for g in ("a", "b"):
        t = pd.read_csv(out / f"estabilidad_{g}.csv")
        assert len(t) == len(rows) and set(t["lectura"]) == {"se mantiene"}
    res = json.loads((out / "resumen.json").read_text())
    assert set(res) == {"a", "b"} and res["a"]["se_mantiene"] == len(rows)
    assert json.loads(capsys.readouterr().out) == res
    assert np.isfinite(t["signo_estable"]).all()


def test_main_refuses_too_few_arguments():
    """At least one graph is required."""
    with pytest.raises(ValueError):
        ss.main(["w", "p", "o"])
