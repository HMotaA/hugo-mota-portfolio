"""Rows, imputations, folds and arguments that used to disappear without a word now stop the run (M9)."""

import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pytest

from src import agent_questions, cells, log_stats, publish_aggregates, seed_check, summaries
from src import budget_run as br
from src import emigrant_tables as et
from src import eval_agent as ea
from src import part4_bakeoff as bo
from src import part4_final as fn
from src import part4_folds as pf
from src import part4_robust as rb
from src import part4_tables as tb
from src import rebuild as rb18
from src import target2018 as t18
from src.run_inputs import digest


def _emigrants(path: Path, rows: list[tuple[int, int, int]]) -> Path:
    lines = [f"1,{area},{sex},{age},2010" for area, sex, age in rows]
    path.write_text("DEPARTAMENTO,AREA,PEI3,PEI4,PEI5\n" + "\n".join(lines) + "\n", encoding="utf-8")
    return path


@pytest.mark.parametrize(("row", "column"), [((1, 9, 20), "sexo"), ((3, 1, 20), "area"), ((1, 1, -5), "edad")])
def test_emigrant_codes_outside_the_dictionary(tmp_path: Path, row: tuple[int, int, int], column: str) -> None:
    """The cross-tabulations group by these columns, and a group-by leaves a missing key out."""
    good = [(1, 1, 20), (2, 2, 99)]
    assert len(et.load(_emigrants(tmp_path / "good.csv", good), {1})) == 2
    with pytest.raises(ValueError, match=column):
        et.load(_emigrants(tmp_path / "bad.csv", [*good, row]), {1})


def test_an_emigrant_whose_household_is_missing() -> None:
    house = pd.DataFrame({"muni": [101], "viv": [1], "hogar": [1], "pei1": [1], "pei2": [1], "pei2_e": [1]})
    e = pd.DataFrame({"muni": [101, 101], "viv": [1, 2], "hogar": [1, 1], "year": [2010, 2010]})
    assert t18.household_flags(house, e[:1], {})["n08"].tolist() == [1]
    with pytest.raises(ValueError, match="1 households of the emigrant file"):
        t18.household_flags(house, e, {})


@pytest.mark.parametrize("heads", [0, 2])
def test_a_household_without_exactly_one_head(heads: int) -> None:
    """The inner join on the head dropped a household with none and counted one with two twice."""

    def build(n: int) -> duckdb.DuckDBPyConnection:
        con = duckdb.connect()
        con.execute(
            "CREATE TABLE h (mun INT, viv INT, hog INT, area INT, pei1 INT, pei2 INT, pei2e INT, "
            "muni_2002 INT, dep INT)"
        )
        con.execute("INSERT INTO h VALUES (101, 1, 1, 1, 2, 0, 0, 101, 1)")
        con.execute(
            "CREATE TABLE p (mun INT, viv INT, hog INT, pcp5 INT, sex INT, age INT, pcp12 INT, pcp15 INT, pcp17a INT)"
        )
        con.executemany("INSERT INTO p VALUES (101, 1, 1, ?, 1, 40, 5, NULL, 3)", [[1]] * n + [[3]])
        con.execute("CREATE TABLE m (mun INT, viv INT, hog INT, sex INT, age INT, yr INT)")
        return con

    con = build(1)
    rb18.household_traits(con)
    assert con.execute("SELECT count(*) FROM ht").fetchone() == (1,)
    with pytest.raises(ValueError, match="have no head, or more than one"):
        rb18.household_traits(build(heads))


def test_two_box_records_for_one_cell(tmp_path: Path) -> None:
    box = {"cuadro": "A1", "departamento": "Jalapa", "fila": 1, "variable": "hombres", "box": [0, 0, 1, 1]}
    f = tmp_path / "boxes.jsonl"
    f.write_text(json.dumps(box) + "\n", encoding="utf-8")
    assert len(cells.load_boxes(f)) == 1
    f.write_text(f"{json.dumps(box)}\n{json.dumps(box | {'box': [5, 5, 6, 6]})}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="1 box records repeat a cell"):
        cells.load_boxes(f)


def test_long_arrays_that_differ_in_the_middle_have_different_digests() -> None:
    """The repr of an array of more than 1,000 values shows its ends only."""
    a = np.zeros(5000)
    b = a.copy()
    b[2500] = 1
    assert digest(a) == digest(a.copy()) != digest(b)
    assert digest(pd.Series(a)) != digest(pd.Series(b))
    assert digest(a) != digest(a.reshape(50, 100))
    assert digest(a) != digest(a.astype(np.float32))
    with pytest.raises(TypeError, match="no stable digest"):
        digest(np.array([object()]))


def test_a_map_from_an_unfinished_bakeoff(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(fn, "FOLDS_DIR", tmp_path)
    monkeypatch.setattr(fn, "pooled_map", lambda name, folder: (0.1, 0.9))
    frame = pd.DataFrame({"dep": [1, 1, 2]})
    (tmp_path / "fold_00.parquet").write_bytes(b"")
    with pytest.raises(RuntimeError, match="1 fold files for 2 departments"):
        fn.final_map("mlp", frame, ["sex"], True, tmp_path)
    assert fn.final_map("mlp", frame, ["sex"], False, tmp_path) == (0.0, 1.0)
    (tmp_path / "fold_01.parquet").write_bytes(b"")
    assert fn.final_map("mlp", frame, ["sex"], True, tmp_path) == (0.1, 0.9)


def test_a_fold_cut_off_while_saving_is_not_read_back(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A run killed in the middle of a write left a file that the next run would take as finished."""
    frame = pd.DataFrame({"dep": [1, 2], "sex": [1, 2], "py": [10.0, 20.0], "ev": [1.0, 2.0]})
    monkeypatch.setattr(pf, "fit_predict", lambda name, tr, te, *a: (np.full(len(te), 0.1), []))
    real = pd.DataFrame.to_parquet

    def killed(self: pd.DataFrame, path: Path, **kw: object) -> None:
        Path(path).write_bytes(b"half")
        raise KeyboardInterrupt

    monkeypatch.setattr(pd.DataFrame, "to_parquet", killed)
    with pytest.raises(KeyboardInterrupt):
        bo.fold_predictions(frame, ["sex"], tmp_path)
    assert list(tmp_path.glob("fold_*.parquet")) == []
    monkeypatch.setattr(pd.DataFrame, "to_parquet", real)
    assert len(bo.fold_predictions(frame, ["sex"], tmp_path)) == 2


def test_no_imputation_leaves_the_mean_of_run_b(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """One imputation with 5 events in a group used to be masked by its own counts and left out of mean and range."""
    base = pd.DataFrame(
        {"sex": [1, 1, 2, 2], "age_b": [20, 30, 20, 30], "area": 1, "ident": 1, "size_b": "1-2", "kids_b": "0"}
    ).assign(t=2010, dep=1, py=5000)
    events = {0: [5, 50, 50, 50], 1: [15, 50, 50, 50]}
    monkeypatch.setattr(rb.po, "dev_frame", lambda path, *a: base.assign(ev=events[int(Path(path).stem[-2:])]))
    paths = []
    for i, p in enumerate((0.001, 0.003)):
        paths.append(tmp_path / f"p_{i:02d}.npy")
        np.save(paths[-1], np.full(4, p))
    for n in range(1, 9):
        keys = [k for part in tb.CROSSINGS[n] for k in part]
        groups = base.assign(age_g=base["age_b"].map(tb.AGE_GROUP))[keys].drop_duplicates()
        groups.assign(mostrado=True).to_csv(tmp_path / f"cruce_{n}.csv", index=False)
    rb.write_b(paths, "cells", ("", "", "", ""), tmp_path, tmp_path)
    got = pd.read_csv(tmp_path / "b_cruce_1.csv").set_index(["sex", "age_b"]).loc[(1, 20)]
    assert got["tasa_observada_media"] == pytest.approx((5 + 15) / 2 / 5000)
    assert (got["p_modelo_min"], got["p_modelo_max"]) == pytest.approx((0.001, 0.003))


def test_refits_folder_that_holds_something_else_is_not_emptied(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(br, "refit", lambda *a: pytest.fail("the folder was emptied and the refits began"))
    keep = tmp_path / "thesis.docx"
    keep.write_text("x", encoding="utf-8")
    with pytest.raises(ValueError, match="not emptied"):
        br.main(["abc1234", str(tmp_path), str(tmp_path)])
    assert keep.exists()


def test_repeated_answers_are_refused(tmp_path: Path) -> None:
    """A dict by id kept the last of two answers and scored it as if it were the only one."""
    q, a = tmp_path / "q.jsonl", tmp_path / "a.jsonl"
    q.write_text('{"id": "x"}\n', encoding="utf-8")
    a.write_text('{"answer": {"qid": "x"}}\n' * 2, encoding="utf-8")
    with pytest.raises(ValueError, match="repeated answers"):
        ea.main([str(q), str(a), str(tmp_path / "r.json"), str(tmp_path / "r.md")])


def test_a_mistyped_mode_is_not_run_as_ari(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="unknown mode gpp"):
        seed_check.main(["gpp", "a", "b", "c", "d", str(tmp_path)])


@pytest.mark.parametrize("module", [summaries, log_stats, publish_aggregates, agent_questions])
def test_an_extra_argument_is_refused(module: object) -> None:
    with pytest.raises(ValueError, match="expected"):
        module.main(["a", "b", "c", "d", "e"])  # type: ignore[attr-defined]
