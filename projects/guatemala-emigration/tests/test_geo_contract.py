"""Data contract for the geography inputs (data-audit, D-16): data/derived/geo_2002.csv and vecinos_2002.csv.

The hashes are written by hand from the audit (`shasum -a 256`), never by a script.
"""

import hashlib
from pathlib import Path

import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent.parent
GEO = HERE / "data/derived/geo_2002.csv"
NB = HERE / "data/derived/vecinos_2002.csv"
GEO_SHA256 = "2ea1ffdbe31c2a0584b6fc0f72102f5d971ed24177458793db892d1aff1989f5"
NB_SHA256 = "ccd2a4aa8f836993cc3a4ecbe5ca2c9f69d950581a1137d70adca2c1394a65dd"
TEST_DEPTS = {2, 10, 12, 15}
COLUMNS = [
    "muni_2002", "departamento", "hogares_con_coord", "hogares_sin_coord", "lon", "lat", "lon_lugares",
    "lat_lugares", "desplazamiento_km", "dist_capital_km", "dist_frontera_mx_km",
]


@pytest.fixture(scope="module")
def geo() -> pd.DataFrame:
    """Load the geography table."""
    return pd.read_csv(GEO)


@pytest.fixture(scope="module")
def nb() -> pd.DataFrame:
    """Load the neighbour list."""
    return pd.read_csv(NB)


def _components(nodes: set[int], edges: pd.DataFrame) -> int:
    """Count connected components among nodes, using only edges inside nodes."""
    parent = {n: n for n in nodes}

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in zip(edges["muni_a"], edges["muni_b"], strict=True):
        if a in nodes and b in nodes:
            parent[find(int(a))] = find(int(b))
    return len({find(n) for n in nodes})


def test_hashes_are_the_audited_files() -> None:
    """Both files are byte-identical to the audited ones."""
    assert hashlib.sha256(GEO.read_bytes()).hexdigest() == GEO_SHA256
    assert hashlib.sha256(NB.read_bytes()).hexdigest() == NB_SHA256


def test_schema_and_keys(geo: pd.DataFrame) -> None:
    """331 municipalities on 2002 boundaries, the same codes as the 2002 row key, no outcome columns."""
    assert list(geo.columns) == COLUMNS
    keys = set(pd.read_csv(HERE / "data/crosswalk/filas_2002_a_codigo.csv")["muni_2002"].dropna().astype(int))
    assert len(geo) == 331 and set(geo["muni_2002"]) == keys
    assert (geo["departamento"] == geo["muni_2002"] // 100).all()


def test_households_and_blanks_as_audited(geo: pd.DataFrame) -> None:
    """Every 2018 household is counted once; 28,782 have no coordinates; the worst municipality is 808."""
    assert int((geo["hogares_con_coord"] + geo["hogares_sin_coord"]).sum()) == 3_275_931
    assert int(geo["hogares_sin_coord"].sum()) == 28_782
    share = geo["hogares_sin_coord"] / (geo["hogares_con_coord"] + geo["hogares_sin_coord"])
    assert geo.loc[share.idxmax(), "muni_2002"] == 808 and round(float(share.max()), 3) == 0.277
    assert int((share > 0.05).sum()) == 9


def test_ranges(geo: pd.DataFrame) -> None:
    """Centres inside Guatemala's box; distances in plausible ranges; the capital is at 0."""
    assert geo["lon"].between(-92.3, -88.2).all() and geo["lat"].between(13.7, 17.9).all()
    assert geo["dist_frontera_mx_km"].between(3.0, 240.0).all()
    assert geo["dist_capital_km"].between(0.0, 300.0).all()
    assert geo.loc[geo["muni_2002"] == 101, "dist_capital_km"].iloc[0] == 0.0
    assert geo["desplazamiento_km"].between(0.0, 23.0).all()
    assert round(float(geo["desplazamiento_km"].median()), 3) == 0.882


def test_neighbour_graph(geo: pd.DataFrame, nb: pd.DataFrame) -> None:
    """976 unique edges; connected for all 331 and for the 266 development municipalities, each with 2 or more."""
    assert len(nb) == 976 and (nb["muni_a"] < nb["muni_b"]).all()
    assert not nb.duplicated(["muni_a", "muni_b"]).any()
    assert _components(set(geo["muni_2002"]), nb) == 1
    dev = set(geo.loc[~geo["departamento"].isin(TEST_DEPTS), "muni_2002"])
    assert len(dev) == 266 and _components(dev, nb) == 1
    inside = nb[nb["muni_a"].isin(dev) & nb["muni_b"].isin(dev)]
    degree = pd.concat([inside["muni_a"], inside["muni_b"]]).value_counts()
    assert set(degree.index) == dev and degree.min() >= 2
    assert int((nb["km"] > 100).sum()) == 11
