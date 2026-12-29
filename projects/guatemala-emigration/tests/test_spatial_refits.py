"""Tests for src/spatial_refits.py (B-049): resumable, parallel spatial stability refits. R is replaced by a fake."""

import json
import subprocess
import threading
from pathlib import Path

import pandas as pd
import pytest

from src import part2 as p2
from src import spatial_refits as sr

ROOT = Path(__file__).resolve().parents[1]
CALLS: list[tuple] = []
LOCK = threading.Lock()


def fake_run_r(r_script, mode, frame, neighbours, terms, name=""):
    """Stand-in for spatial.run_r: one row per term, encoding the rows and departments; Broken fails without 3."""
    with LOCK:
        CALLS.append((mode, str(neighbours), name, tuple(terms), tuple(sorted(frame["departamento"].unique()))))
    if name == "Broken" and 3 not in set(frame["departamento"]):
        raise subprocess.CalledProcessError(1, ["Rscript"], "", "Error in gam: planted failure\n")
    est = float(len(frame)) + 0.001 * sum(int(d) for d in frame["departamento"].unique())
    return pd.DataFrame({"modelo": name, "termino": list(terms), "estimado": [est] * len(terms),
                         "ee": [0.1] * len(terms), "edf_espacial": [5.0] * len(terms)})


@pytest.fixture(autouse=True)
def fake_r(monkeypatch):
    """Replace R for every test and reset the call record."""
    CALLS.clear()
    monkeypatch.setattr(sr.sp, "run_r", fake_run_r)


def frame() -> pd.DataFrame:
    """Twelve municipalities in six departments."""
    return pd.DataFrame({"muni_2002": range(101, 113), "departamento": [1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6],
                         "y": [10] * 12, "n": [100] * 12})


SPECS = [("Alpha", ["a1", "a2"]), ("Broken", ["b1"])]
DROPS = [(1, 2, 3), (2, 4, 6), (4, 5, 6)]


def test_job_path_layout(tmp_path):
    """Results live in work/grafo/modelo/kkk.csv."""
    assert sr.job_path(tmp_path, "knn5", "Alpha", 7) == tmp_path / "knn5" / "Alpha" / "007.csv"


def test_run_job_drops_departments_and_writes_k(tmp_path):
    """One refit sees every department but the dropped three, and its file carries k."""
    p = sr.run_job(frame(), (1, 2, 3), "delaunay", Path("nb.csv"), "Alpha", ["a1", "a2"], 4, Path("x.R"), tmp_path)
    assert p == tmp_path / "delaunay" / "Alpha" / "004.csv"
    assert CALLS == [("sens", "nb.csv", "Alpha", ("a1", "a2"), (4, 5, 6))]
    t = pd.read_csv(p)
    assert t["termino"].tolist() == ["a1", "a2"] and t["k"].tolist() == [4, 4]
    assert t["estimado"].tolist() == pytest.approx([6.015, 6.015])


def test_run_job_resumes_without_refitting(tmp_path):
    """A second call with the result present does not call R and leaves the file unchanged."""
    args = (frame(), (1, 2, 3), "delaunay", Path("nb.csv"), "Alpha", ["a1"], 0, Path("x.R"), tmp_path)
    p = sr.run_job(*args)
    before = p.read_bytes()
    assert sr.run_job(*args) == p and len(CALLS) == 1 and p.read_bytes() == before


def test_run_job_records_a_failure_once(tmp_path):
    """A failed fit leaves a .fail file with R's error and no .csv; it is not retried."""
    args = (frame(), (1, 2, 3), "delaunay", Path("nb.csv"), "Broken", ["b1"], 2, Path("x.R"), tmp_path)
    p = sr.run_job(*args)
    assert p == tmp_path / "delaunay" / "Broken" / "002.fail"
    assert "planted failure" in p.read_text()
    assert not (tmp_path / "delaunay" / "Broken" / "002.csv").exists()
    assert sr.run_job(*args) == p and len(CALLS) == 1


def test_no_part_files_left(tmp_path):
    """Results and failures are renamed from part files; none remain."""
    sr.run_all(frame(), DROPS, {"g": Path("nb.csv")}, SPECS, Path("x.R"), tmp_path, 1)
    assert not [p for p in tmp_path.rglob("*") if ".part" in p.name]


def test_run_all_order_and_count(tmp_path):
    """Graph, then model, then subset; one path per job; each graph's own neighbours file."""
    graphs = {"delaunay": Path("d.csv"), "knn5": Path("k.csv")}
    paths = sr.run_all(frame(), DROPS, graphs, SPECS, Path("x.R"), tmp_path, 1)
    assert len(paths) == 2 * 2 * 3
    assert paths[0] == tmp_path / "delaunay" / "Alpha" / "000.csv"
    assert paths[3] == tmp_path / "delaunay" / "Broken" / "000.fail"
    assert paths[5] == tmp_path / "delaunay" / "Broken" / "002.csv"
    assert paths[6] == tmp_path / "knn5" / "Alpha" / "000.csv"
    assert {c[1] for c in CALLS if c[2] == "Alpha"} == {"d.csv", "k.csv"}
    assert sum(p.suffix == ".fail" for p in paths) == 2


def test_workers_do_not_change_results(tmp_path):
    """Serial and 4-worker runs write the same files with the same bytes, returned in the same order."""
    a, b = tmp_path / "a", tmp_path / "b"
    pa = sr.run_all(frame(), DROPS, {"g": Path("nb.csv")}, SPECS, Path("x.R"), a, 1)
    pb = sr.run_all(frame(), DROPS, {"g": Path("nb.csv")}, SPECS, Path("x.R"), b, 4)
    assert [p.relative_to(a) for p in pa] == [p.relative_to(b) for p in pb]
    for p, q in zip(pa, pb, strict=True):
        assert p.read_bytes() == q.read_bytes()


def test_run_all_refuses_zero_workers(tmp_path):
    """Workers below 1 are refused."""
    with pytest.raises(ValueError):
        sr.run_all(frame(), DROPS, {"g": Path("nb.csv")}, SPECS, Path("x.R"), tmp_path, 0)


def test_main_on_real_inputs_with_fake_r(tmp_path, capsys):
    """The CLI builds the real frame, the 200 pre-registered subsets and the first 10 models, for each graph."""
    d = ROOT / "data" / "derived"
    script = tmp_path / "x.R"
    script.write_text("# fake", encoding="utf-8")
    argv = [str(d / "dataset_dev.csv"), str(d / "geo_2002.csv"), str(ROOT / "config" / "themes.json"), str(script),
            str(tmp_path), "8", f"delaunay={d / 'vecinos_2002.csv'}"]
    assert sr.main(argv) == 0
    out = json.loads(capsys.readouterr().out)
    assert out == {"ajustes": 10 * 200, "fallidos": 0}
    models = [m for m, _ in p2.model_specs()[:10]]
    assert sorted(p.name for p in (tmp_path / "delaunay").iterdir()) == sorted(models)
    dev = sorted(set(pd.read_csv(d / "dataset_dev.csv")["departamento"]))
    drops = p2.subsets(dev, 200, 3, 20261208)
    first = pd.read_csv(tmp_path / "delaunay" / models[0] / "000.csv")
    seen = [c for c in CALLS if c[2] == models[0]]
    assert len(seen) == 200 and first["k"].iloc[0] == 0
    assert {frozenset(c[4]) for c in seen} == {frozenset(set(dev) - set(x)) for x in drops}
    dd = pd.read_csv(d / "dataset_dev.csv")["departamento"]
    kept = dd[~dd.isin(drops[0])]
    assert first["estimado"].iloc[0] == pytest.approx(len(kept) + 0.001 * sum(set(kept)))


@pytest.mark.parametrize("bad", [["a"] * 6, ["a"] * 6 + ["noequals"], ["a"] * 6 + ["g=x", "g=y"]])
def test_main_refuses_bad_arguments(bad):
    """Too few arguments, a graph without a path, or a repeated graph name are refused."""
    with pytest.raises(ValueError):
        sr.main(bad)
