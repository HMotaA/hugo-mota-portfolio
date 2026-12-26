"""Acceptance tests for src/run_inputs.py and its five callers (brief B-135, final review F24): no stale resume."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import part4_bakeoff as bo
from src import part4_final as fn
from src import part4_folds as pf
from src import part4_robust as rb
from src import spatial_refits as sr
from src import summaries as su
from src.run_inputs import digest, guard


def table() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "dep": [1, 1, 2, 2, 3, 3],
            "muni_2002": [101, 101, 201, 201, 301, 301],
            "sex": [1, 2] * 3,
            "py": [10.0] * 6,
            "ev": [1.0] * 6,
        }
    )


def one_value_changed() -> pd.DataFrame:
    t = table()
    t.loc[4, "py"] = 10.000001
    return t


@pytest.mark.parametrize(
    "other",
    [
        one_value_changed(),
        table().rename(columns={"ev": "events"}),
        table().astype({"sex": "float64"}),
        table().iloc[::-1],
        table().iloc[:-1],
    ],
    ids=["value", "name", "type", "order", "rows"],
)
def test_digest_sees_every_change_of_a_table(other: pd.DataFrame) -> None:
    assert digest(table()) == digest(table())
    assert digest(table()) != digest(other)


def test_digest_reads_files_not_names(tmp_path: Path) -> None:
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    a.write_text("x\n1\n", encoding="utf-8")
    b.write_text("x\n1\n", encoding="utf-8")
    assert digest(a) == digest(b) != digest(str(a))
    b.write_text("x\n2\n", encoding="utf-8")
    assert digest(a) != digest(b)


def test_guard_resumes_on_the_same_inputs_and_refuses_others(tmp_path: Path) -> None:
    folder = tmp_path / "new" / "run"
    guard(folder, "p_*.npy", frame=table(), keys=["sex"])
    assert sorted(json.loads((folder / "inputs.json").read_text(encoding="utf-8"))) == ["frame", "keys"]
    guard(folder, "p_*.npy", frame=table(), keys=["dep"])  # nothing saved yet: new inputs are fine
    np.save(folder / "p_00.npy", np.zeros(2))
    guard(folder, "p_*.npy", frame=table(), keys=["dep"])
    before = (folder / "inputs.json").read_bytes()
    with pytest.raises(ValueError, match=r"other inputs \(frame\)"):
        guard(folder, "p_*.npy", frame=one_value_changed(), keys=["dep"])
    with pytest.raises(ValueError, match=r"other inputs \(extra, keys\)"):
        guard(folder, "p_*.npy", frame=table(), keys=["sex"], extra=1)
    with pytest.raises(ValueError, match=r"other inputs \(keys\)"):
        guard(folder, "p_*.npy", frame=table())
    assert (folder / "inputs.json").read_bytes() == before  # a refused run leaves the record alone


def test_guard_refuses_parts_of_unknown_origin(tmp_path: Path) -> None:
    np.save(tmp_path / "p_00.part.npy", np.zeros(2))
    guard(tmp_path, "p_*.npy", "a.json", keys=["sex"])  # an unfinished part is not reused, so it does not count
    np.save(tmp_path / "p_00.npy", np.zeros(2))
    with pytest.raises(ValueError, match=r"1 saved parts with no b\.json"):
        guard(tmp_path, "p_*.npy", "b.json", keys=["sex"])


def test_bakeoff_folds(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pf, "fit_predict", lambda name, tr, te, keys, work: (np.full(len(te), tr["py"].mean()), []))
    bo.fold_predictions(table(), ["sex"], tmp_path)
    bo.fold_predictions(table(), ["sex"], tmp_path)
    with pytest.raises(ValueError, match="frame"):
        bo.fold_predictions(one_value_changed(), ["sex"], tmp_path)
    with pytest.raises(ValueError, match="keys"):
        bo.fold_predictions(table(), ["dep"], tmp_path)


def test_final_refits(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(fn, "fit_full", lambda name, tr, te, *a: np.full(len(te), 0.01))
    t = table()
    fn.refits("boosting", t, t, ["sex"], (0.0, 1.0), tmp_path, count=2)
    assert fn.refits("boosting", t, t, ["sex"], (0.0, 1.0), tmp_path, count=3).shape == (6, 3)  # more refits: resumes
    for name, frame, target, keys, ab, said in [
        ("logistica", t, t, ["sex"], (0.0, 1.0), "name"),
        ("boosting", one_value_changed(), t, ["sex"], (0.0, 1.0), "frame"),
        ("boosting", t, one_value_changed(), ["sex"], (0.0, 1.0), "target"),
        ("boosting", t, t, ["dep"], (0.0, 1.0), "keys"),
        ("boosting", t, t, ["sex"], (0.1, 1.0), "ab"),
    ]:
        with pytest.raises(ValueError, match=rf"\({said}\)"):
            fn.refits(name, frame, target, keys, ab, tmp_path, count=2)


def test_robust_imputations(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cells = tmp_path / "cells"
    cells.mkdir()
    for i in range(rb.N_IMP):
        (cells / f"cells_b_{i:02d}.parquet").write_bytes(b"%d" % i)
    data = tuple(str(tmp_path / n) for n in ("dev.csv", "geo.csv", "themes.json", "test.json"))
    for p in data:
        Path(p).write_text("1", encoding="utf-8")
    monkeypatch.setattr(rb.po, "dev_frame", lambda *a: table())
    monkeypatch.setattr(rb, "predict", lambda *a: np.zeros(6))
    rb.b_predictions(str(cells), data, "mlp", True, tmp_path / "w", 1)  # type: ignore[arg-type]
    rb.b_predictions(str(cells), data, "mlp", True, tmp_path / "w", 2)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="recalibrate"):
        rb.b_predictions(str(cells), data, "mlp", False, tmp_path / "w", 1)  # type: ignore[arg-type]
    (cells / "cells_b_19.parquet").write_bytes(b"x")
    with pytest.raises(ValueError, match="files"):
        rb.b_predictions(str(cells), data, "mlp", True, tmp_path / "w", 1)  # type: ignore[arg-type]


def test_spatial_refits(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    d = Path("data/derived")
    script, near = tmp_path / "x.R", tmp_path / "near.csv"
    script.write_text("1", encoding="utf-8")
    near.write_text("a,b\n1,2\n", encoding="utf-8")
    monkeypatch.setattr(sr, "N_MODELS", 1)
    monkeypatch.setattr(sr.p2, "N_SUB", 2)
    monkeypatch.setattr(sr.sp, "run_r", lambda *a: pd.DataFrame({"termino": ["t"], "estimado": [1.0]}))
    argv = [str(d / "dataset_dev.csv"), str(d / "geo_2002.csv"), "config/themes.json", str(script), str(tmp_path / "w")]
    assert sr.main([*argv, "1", f"g={near}"]) == 0
    assert sr.main([*argv, "2", f"g={near}", f"h={near}"]) == 0  # another graph has its own folder and record
    near.write_text("a,b\n1,3\n", encoding="utf-8")
    with pytest.raises(ValueError, match="neighbours"):
        sr.main([*argv, "1", f"g={near}"])


def test_errors_per_department_stop_on_a_missing_count() -> None:
    """F25: on the published predictions, which blank the hidden counts, the mean would silently skip them."""
    published = pd.read_csv("reports/prediccion/predicciones.csv")
    assert published["y"].isna().any()
    with pytest.raises(ValueError, match="missing"):
        su.per_department(published)
    for col in ("pred", "n"):
        broken = published.dropna(subset=["y"]).reset_index(drop=True)
        broken.loc[0, col] = np.nan
        with pytest.raises(ValueError, match="missing"):
            su.per_department(broken)


def test_digest_reads_a_file_to_its_end(tmp_path: Path) -> None:
    """Catches a hash of the first block only: two long files that differ in their last byte."""
    a, b = tmp_path / "a.parquet", tmp_path / "b.parquet"
    a.write_bytes(b"0" * 1_000_000 + b"1")
    b.write_bytes(b"0" * 1_000_000 + b"2")
    assert digest(a) != digest(b)


def test_digest_sees_types_of_equal_values_and_ignores_the_index() -> None:
    """Catches a type left out where the values hash alike, a row index that blocks a resume, and 1 read as "1"."""
    t = table()
    assert digest(t) != digest(t.astype({"sex": "int32"}))
    assert digest(t) == digest(t.set_index(pd.Index(range(10, 16))))
    assert digest(1) != digest("1")
