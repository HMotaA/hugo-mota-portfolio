"""Acceptance tests for src/part4_data.py (brief B-029): the Part 4 model frame."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import part4_data as p4
from src import predict_base as pb
from src.themes import load_config

ROOT = Path(__file__).resolve().parents[1]


def _real() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Load the development dataset, the 2002 geography and the themes config from the repo."""
    return (pd.read_csv(ROOT / "data/derived/dataset_dev.csv"), pd.read_csv(ROOT / "data/derived/geo_2002.csv"),
            load_config(ROOT / "config/themes.json"))


def test_constants() -> None:
    """Core and extended keys from design-part4 §2."""
    assert p4.CORE == ["sex", "age_b", "t", "area", "ident", "size_b", "kids_b"]
    assert p4.EXTENDED == [*p4.CORE, "school"]


def test_inputs_match_part2() -> None:
    """With every row in development, the inputs are Part 2's (fold_frames with no department held out), z-scored."""
    data, geo, config = _real()
    got = p4.municipal_inputs(data, geo, config, pd.Series(True, index=data.index))
    assert list(got.columns) == ["muni_2002", *pb.INPUTS] and len(got) == 266
    raw, _ = pb.fold_frames(data, geo, config, -1)
    want = (raw[pb.INPUTS] - raw[pb.INPUTS].mean()) / raw[pb.INPUTS].std(ddof=0)
    assert np.allclose(got[pb.INPUTS].to_numpy(), want.to_numpy(), atol=1e-12)
    assert np.allclose(got[pb.INPUTS].mean(), 0, atol=1e-12) and np.allclose(got[pb.INPUTS].std(ddof=0), 1)


def test_inputs_fit_on_development_only() -> None:
    """Rows outside `dev` get inputs from the development fit and statistics; they do not move the development rows."""
    data, geo, config = _real()
    dev = data["departamento"] != 1
    got = p4.municipal_inputs(data, geo, config, dev)
    alone = p4.municipal_inputs(data[dev].reset_index(drop=True), geo, config,
                                pd.Series(True, index=range(int(dev.sum()))))
    assert np.allclose(got.loc[dev.to_numpy(), pb.INPUTS].to_numpy(), alone[pb.INPUTS].to_numpy(), atol=1e-12)
    assert np.allclose(got.loc[dev.to_numpy(), pb.INPUTS].mean(), 0, atol=1e-12)
    assert not np.allclose(got.loc[~dev.to_numpy(), pb.INPUTS].mean(), 0, atol=1e-3)


def _cells() -> pd.DataFrame:
    """Cells over two municipalities, one with an unlisted household."""
    base = {"dep": 1, "sex": 1, "age_b": 20, "t": 2010, "area": 1, "ident": 3, "size_b": "3-4", "kids_b": "0"}
    rows = [{**base, "muni_2002": 102, "school": 2, "unlisted": 0, "py": 10, "ev": 1},
            {**base, "muni_2002": 102, "school": 3, "unlisted": 0, "py": 5, "ev": 0},
            {**base, "muni_2002": 102, "school": 3, "unlisted": 1, "py": 7, "ev": 2},
            {**base, "muni_2002": 101, "school": 1, "unlisted": 0, "py": 4, "ev": 0, "sex": 2}]
    return pd.DataFrame(rows)


def test_collapse() -> None:
    """Core keys sum over schooling and unlisted; extended keeps schooling; dropping unlisted removes those rows."""
    core = p4.collapse(_cells(), p4.CORE, False)
    assert list(core.columns) == ["dep", "muni_2002", *p4.CORE, "py", "ev"]
    assert core[["muni_2002", "sex", "py", "ev"]].values.tolist() == [[101, 2, 4, 0], [102, 1, 22, 3]]
    ext = p4.collapse(_cells(), p4.EXTENDED, True)
    assert ext[["muni_2002", "school", "py", "ev"]].values.tolist() == [[101, 1, 4, 0], [102, 2, 10, 1],
                                                                       [102, 3, 5, 0]]


def test_frame() -> None:
    """Inputs joined per municipality; a municipality without inputs is an error."""
    inputs = pd.DataFrame({"muni_2002": [101, 102], **{c: [float(i), -float(i)] for i, c in enumerate(pb.INPUTS)}})
    f = p4.frame(_cells(), inputs, p4.CORE, False)
    assert len(f) == 2 and f.loc[f["muni_2002"] == 102, pb.INPUTS[3]].item() == -3.0
    with pytest.raises(ValueError, match="without 2002 inputs"):
        p4.frame(_cells(), inputs.iloc[:1], p4.CORE, False)


def test_frame_refuses_a_municipality_with_two_rows_of_inputs() -> None:
    """Catches a join that doubles a municipality's person-years when its inputs are listed twice."""
    inputs = pd.DataFrame({"muni_2002": [101, 102, 102], **dict.fromkeys(pb.INPUTS, 0.0)})
    with pytest.raises(ValueError, match="many-to-one"):
        p4.frame(_cells(), inputs, p4.CORE, False)
