"""Acceptance tests for src/knn_graph.py (brief B-016): the k = 5 nearest-neighbour graph of prereg-part2 §5."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import knn_graph as kg
from src.geo2018 import haversine_km

ROOT = Path(__file__).resolve().parents[1]
GEO = ROOT / "data/derived/geo_2002.csv"
DEV = ROOT / "data/derived/dataset_dev.csv"


def _geo(points: dict[int, tuple[float, float]]) -> pd.DataFrame:
    """Build a geo frame with muni_2002, lon, lat and an unused column (lon, lat in degrees)."""
    return pd.DataFrame({"muni_2002": list(points), "lon": [p[0] for p in points.values()],
                         "lat": [p[1] for p in points.values()], "departamento": 1})


# Points on the equator 0.1, 0.25, 0.45, 0.7, 1.0 and 1.4 degrees apart from the first: unequal gaps, no ties.
LINE = {11: (0.0, 0.0), 12: (0.1, 0.0), 13: (0.25, 0.0), 14: (0.45, 0.0), 15: (0.7, 0.0), 16: (1.0, 0.0),
        17: (1.4, 0.0)}


def test_constant() -> None:
    """The pre-registered k."""
    assert kg.K == 5


def test_line_k1_union() -> None:
    """With k = 1 on the line: each point's nearest, symmetrised as a union, one sorted row per edge."""
    e = kg.knn_edges(_geo(LINE), list(LINE), 1)
    assert list(e.columns) == ["muni_a", "muni_b", "km"]
    assert list(zip(e["muni_a"], e["muni_b"], strict=True)) == [(11, 12), (12, 13), (13, 14), (14, 15), (15, 16),
                                                                 (16, 17)]


def test_line_k2_exact() -> None:
    """With k = 2, the exact edge set, including edges only one end chose (17 picks 15, 15 does not pick 17)."""
    e = kg.knn_edges(_geo(LINE), list(LINE), 2)
    assert list(zip(e["muni_a"], e["muni_b"], strict=True)) == [
        (11, 12), (11, 13), (12, 13), (13, 14), (14, 15), (15, 16), (15, 17), (16, 17)]


def test_km_is_haversine_rounded() -> None:
    """The km column is the great-circle distance rounded to 3 decimals, as in vecinos_2002.csv."""
    g = _geo(LINE)
    e = kg.knn_edges(g, list(LINE), 2)
    s = g.set_index("muni_2002")
    want = [round(float(haversine_km(s.loc[a, "lon"], s.loc[a, "lat"], s.loc[b, "lon"], s.loc[b, "lat"])), 3)
            for a, b in zip(e["muni_a"], e["muni_b"], strict=True)]
    assert e["km"].tolist() == want
    assert e.loc[0, "km"] == pytest.approx(11.119, abs=1e-3)


def test_only_given_ids() -> None:
    """Only the given municipalities are used, in any order: 17 left out changes 16's neighbours."""
    e = kg.knn_edges(_geo(LINE), [16, 11, 12, 13, 14, 15], 1)
    assert list(zip(e["muni_a"], e["muni_b"], strict=True)) == [(11, 12), (12, 13), (13, 14), (14, 15), (15, 16)]


def test_ties_broken_by_code() -> None:
    """Two candidates at the same distance: the lower municipality code wins."""
    pts = {2: (-0.15, 0.0), 3: (-0.1, 0.0), 5: (0.0, 0.0), 9: (0.1, 0.0), 10: (0.15, 0.0)}
    # 3 and 9 each have a nearer neighbour (2, 10); 5 is equally far from 3 and 9, so its tie decides one edge.
    e = kg.knn_edges(_geo(pts), [10, 9, 5, 3, 2], 1)
    assert list(zip(e["muni_a"], e["muni_b"], strict=True)) == [(2, 3), (3, 5), (9, 10)]


def test_real_development_graph() -> None:
    """The 266 development municipalities: 833 edges, every node with at least 5, one edge over 100 km."""
    geo, dev = pd.read_csv(GEO), pd.read_csv(DEV)
    e = kg.knn_edges(geo, dev["muni_2002"].tolist(), kg.K)
    assert len(e) == 833
    deg = pd.concat([e["muni_a"], e["muni_b"]]).value_counts()
    assert len(deg) == 266 and deg.min() >= 5
    assert int((e["km"] > 100).sum()) == 1 and e["km"].max() == pytest.approx(103.9, abs=0.05)
    assert (e["muni_a"] < e["muni_b"]).all() and not e.duplicated(["muni_a", "muni_b"]).any()
    assert np.isclose(e["km"].sum(), round(e["km"].sum(), 3))


def test_main_writes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """CLI: geo_csv dataset_csv out_csv; writes the edges and prints a JSON summary."""
    out = tmp_path / "v.csv"
    assert kg.main([str(GEO), str(DEV), str(out)]) == 0
    e = pd.read_csv(out)
    assert len(e) == 833 and list(e.columns) == ["muni_a", "muni_b", "km"]
    assert json.loads(capsys.readouterr().out) == {"k": 5, "municipios": 266, "aristas": 833, "sobre_100_km": 1}
    assert out.read_bytes().endswith(b"\n") and b"\r" not in out.read_bytes()
