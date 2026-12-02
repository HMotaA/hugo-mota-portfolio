"""B-020a: the galaxy re-encoded into site-data/v1 (M3 plan, section 5; decision M3-5: re-encode, don't rebuild)."""

import base64
import json

import numpy as np
import pandas as pd
import pytest

from spike.src.site_export import galaxy as G
from spike.tests.test_site_contract import validator

REPO = G.REPO
SOURCE = json.loads(G.SOURCE.read_text())


@pytest.fixture(scope="module")
def doc() -> dict:
    return G.to_site(SOURCE)


def test_decode_reads_one_record() -> None:
    positions, types, yes = G.decode_points("00010002999931" + "99990000000000")
    assert positions.dtype == np.int16 and types.dtype == np.uint8 and yes.dtype == np.uint8
    assert positions.tolist() == [[1, 2, 9999], [9999, 0, 0]]
    assert types.tolist() == [3, 0]
    assert yes.tolist() == [1, 0]


@pytest.mark.parametrize("points", ["0001000200039", "0001000200a301", "00010002000392"])
def test_decode_rejects_bad_records(points: str) -> None:
    with pytest.raises(ValueError):
        G.decode_points(points)


def test_decode_matches_the_story_preview_decoder() -> None:
    """The story preview reads x as +points.slice(o, o + 4) for record o; check a few real records the same way."""
    points = SOURCE["points"]
    positions, types, yes = G.decode_points(points)
    for i in (0, 1, 12345, len(yes) - 1):
        o = i * G.RECORD
        assert positions[i].tolist() == [int(points[o:o + 4]), int(points[o + 4:o + 8]), int(points[o + 8:o + 12])]
        assert types[i] == int(points[o + 12]) and yes[i] == int(points[o + 13])


def test_document_is_schema_valid(doc: dict) -> None:
    validator("galaxy").validate(doc)


def test_round_trip_is_lossless(doc: dict) -> None:
    positions, types, yes = G.decode_points(SOURCE["points"])
    back_positions, type_id, said_yes = G.from_site(doc)
    np.testing.assert_array_equal(back_positions, positions)
    np.testing.assert_array_equal(type_id, types + 1)
    np.testing.assert_array_equal(said_yes, yes)
    assert int(back_positions.min()) == 0 and int(back_positions.max()) == G.Q_MAX


def test_positions_are_little_endian_int16(doc: dict) -> None:
    raw = base64.b64decode(doc["positions"])
    assert len(raw) == G.N_POINTS * 3 * 2
    first = G.decode_points(SOURCE["points"][:G.RECORD])[0][0]
    assert raw[:6] == np.array(first, dtype="<i2").tobytes()


def test_layout_and_scale_are_copied_unchanged(doc: dict) -> None:
    assert doc["scale"] == {"min": SOURCE["scale"]["min"], "span": SOURCE["scale"]["span"], "q_max": 9999}
    assert doc["layout"] == {k: SOURCE[k] for k in ("anchors", "order", "height", "mixed_share")}
    assert list(doc) == ["contract", "n", "scale", "layout", "positions", "type_id", "said_yes"]


def test_points_follow_the_memberships_file() -> None:
    """Point i is customer row i: its type is that customer's highest membership, its outcome the real y."""
    memberships = pd.read_csv(REPO / "generated/simulator/memberships.csv.gz")
    _, type_id, said_yes = G.from_site(G.to_site(SOURCE))
    np.testing.assert_array_equal(type_id, memberships.filter(like="type_").to_numpy().argmax(1) + 1)
    raw = pd.read_csv(REPO / "data/raw/bank-additional-full.csv", sep=";", usecols=["y"])
    np.testing.assert_array_equal(said_yes, (raw.loc[memberships.customer_id, "y"] == "yes").to_numpy())


def test_wrong_point_count_is_refused() -> None:
    short = {**SOURCE, "points": SOURCE["points"][:-G.RECORD]}
    with pytest.raises(ValueError):
        G.to_site(short)


def test_committed_file_is_fresh_and_compact() -> None:
    text = G.OUT.read_text()
    assert text == json.dumps(G.to_site(SOURCE), separators=(",", ":")) + "\n"


def test_main_writes_the_file(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(G, "OUT", tmp_path / "v1" / "galaxy.json")
    assert G.main([]) == 0
    assert json.loads((tmp_path / "v1" / "galaxy.json").read_text())["n"] == G.N_POINTS
