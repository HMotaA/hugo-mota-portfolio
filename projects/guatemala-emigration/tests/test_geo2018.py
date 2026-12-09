"""Acceptance tests for src/geo2018.py (brief B-003): 2018 centres, distances and neighbours on 2002 municipalities."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import geo2018 as g

ROOT = Path(__file__).resolve().parents[1]
HOGAR = Path.home() / "Documents" / "Datos Guatemala" / "db_csv_" / "HOGAR_BDP.csv"
KM_DEG = 6371.0088 * np.pi / 180.0


def _write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def test_load_points_reads_three_columns_and_blanks(tmp_path: Path) -> None:
    """Only MUNICIPIO, Long and Lat are read; blank coordinates become NaN."""
    csv = _write(tmp_path / "h.csv", "﻿DEPARTAMENTO,MUNICIPIO,PEI1,Long,Lat\n"
                 "1,101,1,-90.5,14.6\n1,101,2, , \n5,514,1,-91.1,13.9\n")
    p = g.load_points(csv)
    assert list(p.columns) == ["muni", "lon", "lat"]
    assert p["muni"].dtype == "int64" and p["lon"].dtype == "float64" and p["lat"].dtype == "float64"
    assert p["muni"].tolist() == [101, 101, 514]
    assert np.isnan(p.loc[1, "lon"]) and np.isnan(p.loc[1, "lat"])
    assert p.loc[2, "lon"] == -91.1
    # No outcome column may be read: a file without the emigration questions must load the same way.
    bare = _write(tmp_path / "bare.csv", "MUNICIPIO,Long,Lat\n101,-90.5,14.6\n")
    assert g.load_points(bare)["muni"].tolist() == [101]


def test_load_border_never_joins_parts(tmp_path: Path) -> None:
    """Segments follow orden within each parte and never bridge two parts."""
    csv = _write(tmp_path / "b.csv", "parte,orden,lon,lat\n1,1,-89.0,16.0\n1,0,-90.0,16.0\n0,0,-91.0,15.0\n"
                 "0,1,-91.0,14.0\n0,2,-92.0,14.0\n")
    s = g.load_border(csv)
    assert s.shape == (3, 4)
    assert s.tolist() == [[-91.0, 15.0, -91.0, 14.0], [-91.0, 14.0, -92.0, 14.0], [-90.0, 16.0, -89.0, 16.0]]


def test_haversine_known_lengths() -> None:
    """One degree on a meridian and on the equator, zero length, and a real city pair."""
    assert g.haversine_km(0.0, 0.0, 0.0, 1.0) == pytest.approx(KM_DEG, abs=1e-6)
    assert g.haversine_km(0.0, 0.0, 1.0, 0.0) == pytest.approx(KM_DEG, abs=1e-6)
    d = g.haversine_km(np.array([-90.5, -90.5]), np.array([14.6, 14.6]), -90.5, 14.6)
    assert d.tolist() == [0.0, 0.0]
    # Guatemala City to Quetzaltenango, about 109.6 km in a straight line
    assert g.haversine_km(-90.5133, 14.6417, -91.5180, 14.8347) == pytest.approx(110.0, abs=1.5)


def test_border_km_perpendicular_endpoint_and_on_line() -> None:
    """Distance to a segment: perpendicular foot, beyond an end, and on the line."""
    seg = np.array([[-90.0, 15.0, -90.0, 16.0]])
    d = g.border_km(np.array([-89.9, -90.0, -90.0]), np.array([15.5, 17.0, 15.2]), seg)
    assert d[0] == pytest.approx(0.1 * KM_DEG * np.cos(np.radians(15.5)), rel=1e-9)
    assert d[1] == pytest.approx(KM_DEG, rel=1e-9)
    assert d[2] == pytest.approx(0.0, abs=1e-9)


def test_border_km_takes_the_nearest_segment_and_handles_a_point_segment() -> None:
    """The minimum over segments is taken and a zero-length segment is safe."""
    segs = np.array([[-92.0, 14.0, -92.0, 15.0], [-90.0, 14.0, -90.0, 14.0], [-91.0, 16.0, -90.0, 16.0]])
    d = g.border_km(np.array([-90.0]), np.array([14.5]), segs)
    assert d[0] == pytest.approx(0.5 * KM_DEG, rel=1e-9)


def test_centroids_weight_households_and_map_new_municipalities() -> None:
    """Centres weight households, place means count each point once, new codes map to parents."""
    pts = pd.DataFrame({
        "muni": [101, 101, 101, 101, 101, 507, 514, 514],
        "lon": [-90.0, -90.0, -90.0, -91.0, np.nan, -91.0, -91.4, -91.4],
        "lat": [15.0, 15.0, 15.0, 14.0, np.nan, 14.0, 13.9, 13.9],
    })
    c = g.centroids(pts, {514: 507})
    assert list(c.columns) == ["muni_2002", "departamento", "hogares_con_coord", "hogares_sin_coord", "lon", "lat",
                               "lon_lugares", "lat_lugares"]
    assert c["muni_2002"].tolist() == [101, 507]
    assert c["departamento"].tolist() == [1, 5]
    assert c["hogares_con_coord"].tolist() == [4, 3] and c["hogares_sin_coord"].tolist() == [1, 0]
    r = c.iloc[0]
    assert r["lon"] == pytest.approx(-90.25) and r["lat"] == pytest.approx(14.75)
    assert r["lon_lugares"] == pytest.approx(-90.5) and r["lat_lugares"] == pytest.approx(14.5)
    s = c.iloc[1]
    assert s["lon"] == pytest.approx((-91.0 - 91.4 - 91.4) / 3)
    assert s["lon_lugares"] == pytest.approx(-91.2)
    assert c["hogares_con_coord"].dtype == "int64"


def test_neighbours_delaunay_square_with_centre() -> None:
    """Delaunay on a square with a centre gives 8 sorted, unique edges."""
    cent = pd.DataFrame({"muni_2002": [505, 101, 202, 303, 404],
                         "lon": [-90.0, -90.1, -89.9, -89.9, -90.1],
                         "lat": [15.0, 15.1, 15.1, 14.9, 14.9]})
    nb = g.neighbours(cent)
    assert list(nb.columns) == ["muni_a", "muni_b", "km"]
    pairs = list(zip(nb["muni_a"], nb["muni_b"], strict=True))
    assert pairs == sorted(pairs) and all(a < b for a, b in pairs)
    assert len(pairs) == 8
    assert {(101, 505), (202, 505), (303, 505), (404, 505)} <= set(pairs)
    assert (101, 303) not in pairs and (202, 404) not in pairs
    row = nb[(nb["muni_a"] == 101) & (nb["muni_b"] == 505)].iloc[0]
    assert row["km"] == pytest.approx(round(float(g.haversine_km(-90.1, 15.1, -90.0, 15.0)), 3))


@pytest.mark.skipif(not HOGAR.exists(), reason="raw 2018 household file not on this machine")
def test_real_data_outputs(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Full 2018 file: counts, codes, distances, rounding and a connected neighbour list."""
    geo, nb = tmp_path / "geo.csv", tmp_path / "nb.csv"
    rc = g.main([str(HOGAR), str(ROOT / "data/crosswalk/crosswalk_2018_to_2002.csv"),
                 str(ROOT / "data/geo/frontera_mexico_ne10m.csv"), str(geo), str(nb)])
    assert rc == 0
    summary = json.loads(capsys.readouterr().out.strip())
    assert summary == {"municipios": 331, "aristas": 976, "hogares_sin_coord": 28782}
    d = pd.read_csv(geo)
    assert list(d.columns) == g.GEO_COLUMNS
    keys = set(pd.read_csv(ROOT / "data/crosswalk/filas_2002_a_codigo.csv")["muni_2002"].dropna().astype(int))
    assert set(d["muni_2002"]) == keys
    assert int((d["hogares_con_coord"] + d["hogares_sin_coord"]).sum()) == 3_275_931
    assert d.loc[d["muni_2002"] == 101, "dist_capital_km"].iloc[0] == 0.0
    assert d["dist_frontera_mx_km"].between(0, 300).all()
    assert d.loc[d["muni_2002"] == 1217, "dist_frontera_mx_km"].iloc[0] < 10
    assert d.loc[d["muni_2002"] == 507, "hogares_sin_coord"].iloc[0] == 325
    assert (d["lon"].round(6) == d["lon"]).all() and (d["dist_capital_km"].round(3) == d["dist_capital_km"]).all()
    n = pd.read_csv(nb)
    deg = pd.concat([n["muni_a"], n["muni_b"]]).value_counts()
    assert set(deg.index) == keys and deg.min() >= 3
