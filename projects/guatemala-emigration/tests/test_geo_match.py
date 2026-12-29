"""Tests for src/geo_match.py (T-802): polygons matched to the municipalities on 2002 boundaries; synthetic data."""

import json
import math

import pandas as pd
import pytest

from src import geo_match as gm

KM_PER_DEG = gm.EARTH_KM * math.pi / 180


def square(lon: float, lat: float, side: float = 0.2) -> list[list[float]]:
    """Return a closed square ring with its lower-left corner at lon, lat."""
    return [[lon, lat], [lon + side, lat], [lon + side, lat + side], [lon, lat + side], [lon, lat]]


def feature(shape_id: str, name: str, geometry: dict) -> dict:
    """Return a GeoJSON feature with geoBoundaries' property names."""
    props = {"shapeID": shape_id, "shapeName": name, "shapeGroup": "GTM", "shapeISO": "", "shapeType": "ADM2"}
    return {"type": "Feature", "properties": props, "geometry": geometry}


def star(lon: float, lat: float) -> dict:
    """Return a Polygon whose six ring vertices (closing one included) average exactly to lon, lat."""
    ring = [[lon, lat], [lon + 0.1, lat], [lon, lat + 0.1], [lon - 0.1, lat], [lon, lat - 0.1], [lon, lat]]
    return {"type": "Polygon", "coordinates": [ring]}


@pytest.fixture
def tables() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Three 2002 municipalities (two named San Lorenzo) and one 2018 municipality split from Ocós."""
    growth = pd.DataFrame(
        {
            "code": [1101, 1219, 1218],
            "dep": ["Retalhuleu", "San Marcos", "San Marcos"],
            "name": ["San Lorenzo", "San Lorenzo", "Ocós"],
        }
    )
    geo = pd.DataFrame(
        {
            "muni_2002": [1218, 1101, 1219],
            "departamento": [12, 11, 12],
            "lon_lugares": [-92.0, -91.0, -91.5],
            "lat_lugares": [14.5, 14.0, 15.0],
        }
    )
    crosswalk = pd.DataFrame(
        {
            "cod_2018": [1230],
            "municipio_2018": ["La Blanca"],
            "departamento": ["San Marcos"],
            "cod_padre_2018": [1218],
            "padre_2002": ["Ocós"],
            "decreto": ["Decreto 1-2014"],
            "fuente_tipo": ["prensa"],
        }
    )
    return growth, geo, crosswalk


def test_norm_name_strips_accents_case_and_spaces() -> None:
    assert gm.norm_name("  San  José\tEl Rodeo ") == "san jose el rodeo"
    assert gm.norm_name("Sololá") == "solola"
    assert gm.norm_name("Peñón") == "penon"
    assert gm.norm_name("ÜNICO") == "unico"


def test_load_polygons_means_outer_vertices_only(tmp_path) -> None:
    hole = [[0.05, 0.05], [0.1, 0.05], [0.1, 0.1], [0.05, 0.05]]
    multi = {"type": "MultiPolygon", "coordinates": [[square(0, 0, 1)], [square(10, 10, 1)]]}
    gj = {
        "type": "FeatureCollection",
        "features": [
            feature("A", "Con Hueco", {"type": "Polygon", "coordinates": [square(0, 0, 1), hole]}),
            feature("B", "Dos Partes", multi),
        ],
    }
    path = tmp_path / "x.geojson"
    path.write_text(json.dumps(gj), encoding="utf-8")
    out = gm.load_polygons(path)
    assert list(out.columns) == ["shape_id", "shape_name", "lon", "lat"]
    assert out["shape_id"].tolist() == ["A", "B"]
    # five vertices including the closing one: lon 0,1,1,0,0 -> 0.4; lat 0,0,1,1,0 -> 0.4; the hole is ignored
    assert out.loc[0, "lon"] == pytest.approx(0.4)
    assert out.loc[0, "lat"] == pytest.approx(0.4)
    # ten vertices: the two outer rings together
    assert out.loc[1, "lon"] == pytest.approx(5.4)
    assert out.loc[1, "lat"] == pytest.approx(5.4)


def test_build_targets_rows_and_new_municipality(tables) -> None:
    growth, geo, crosswalk = tables
    t = gm.build_targets(growth, geo, crosswalk)
    assert list(t.columns) == ["key", "tipo", "muni_2002", "departamento", "lon", "lat"]
    assert t["key"].tolist() == ["san lorenzo", "san lorenzo", "ocos", "la blanca"]
    assert t["tipo"].tolist() == ["2002", "2002", "2002", "nuevo_2018"]
    assert t["muni_2002"].tolist() == [1101, 1219, 1218, 1218]
    assert t["departamento"].tolist() == [11, 12, 12, 12]
    new = t.iloc[3]
    assert (new["lon"], new["lat"]) == (-92.0, 14.5)


def test_build_targets_parent_matched_within_its_department(tables) -> None:
    growth, geo, crosswalk = tables
    cw = crosswalk.assign(padre_2002="San Lorenzo")
    t = gm.build_targets(growth, geo, cw)
    assert int(t.iloc[3]["muni_2002"]) == 1219
    cw_wrong = crosswalk.assign(departamento="Retalhuleu")
    with pytest.raises(ValueError, match="not found"):
        gm.build_targets(growth, geo, cw_wrong)


def test_build_targets_missing_centre_raises(tables) -> None:
    growth, geo, crosswalk = tables
    with pytest.raises(ValueError, match="no centre"):
        gm.build_targets(growth, geo[geo["muni_2002"] != 1101], crosswalk)


def polygons() -> pd.DataFrame:
    """Five polygons: an alias, two San Lorenzo, a new municipality and a lake, out of order."""
    return pd.DataFrame(
        {
            "shape_id": ["p1", "p2", "p3", "p4", "p5"],
            "shape_name": ["San Lorenzo", "Lago De Atitlán", "OCÓS viejo", "La Blanca", "San  Lorenzo"],
            "lon": [-91.5, -91.2, -92.0, -92.3, -91.0],
            "lat": [15.0, 14.7, 14.6, 14.5, 14.1],
        }
    )


def test_match_assigns_every_polygon(tables) -> None:
    growth, geo, crosswalk = tables
    t = gm.build_targets(growth, geo, crosswalk)
    out = gm.match(polygons(), t, {"ocos viejo": "ocos"}, ["lago de atitlan"])
    assert list(out.columns) == gm.COLUMNS
    assert out["shape_id"].tolist() == ["p1", "p2", "p3", "p4", "p5"]
    assert out["tipo"].tolist() == ["2002", "lago", "2002", "nuevo_2018", "2002"]
    assert out["muni_2002"].tolist()[0] == 1219
    assert pd.isna(out.loc[1, "muni_2002"])
    assert out["muni_2002"].tolist()[2:] == [1218, 1218, 1101]
    assert out["departamento"].tolist()[2:] == [12, 12, 11]
    assert str(out["muni_2002"].dtype) == "Int64"
    assert str(out["departamento"].dtype) == "Int64"
    assert out.loc[0, "dist_km"] == pytest.approx(0.0)
    assert math.isnan(out.loc[1, "dist_km"])
    assert out.loc[2, "dist_km"] == pytest.approx(0.1 * KM_PER_DEG, rel=1e-6)
    assert out.loc[4, "dist_km"] == pytest.approx(0.1 * KM_PER_DEG, rel=1e-6)
    half = math.cos(math.radians(14.5)) * math.sin(math.radians(0.15))
    expected_p4 = 2 * gm.EARTH_KM * math.asin(half)
    assert out.loc[3, "dist_km"] == pytest.approx(expected_p4, rel=1e-9)


def test_match_unknown_name_raises(tables) -> None:
    growth, geo, crosswalk = tables
    t = gm.build_targets(growth, geo, crosswalk)
    p = polygons()
    p.loc[2, "shape_name"] = "Ocós viejo"
    with pytest.raises(ValueError, match="no municipality"):
        gm.match(p, t, {}, ["lago de atitlan"])


def test_match_twice_raises(tables) -> None:
    growth, geo, crosswalk = tables
    t = gm.build_targets(growth, geo, crosswalk)
    p = polygons()
    p.loc[4, ["lon", "lat"]] = [-91.5, 15.0]
    with pytest.raises(ValueError, match="matched twice"):
        gm.match(p, t, {"ocos viejo": "ocos"}, ["lago de atitlan"])


def test_match_missing_target_raises(tables) -> None:
    growth, geo, crosswalk = tables
    t = gm.build_targets(growth, geo, crosswalk)
    p = polygons().drop(index=3).reset_index(drop=True)
    with pytest.raises(ValueError, match="no polygon"):
        gm.match(p, t, {"ocos viejo": "ocos"}, ["lago de atitlan"])


def test_main_writes_table_and_summary(tmp_path, tables, capsys) -> None:
    growth, geo, crosswalk = tables
    p = polygons()
    gj = {
        "type": "FeatureCollection",
        "features": [feature(r.shape_id, r.shape_name, star(r.lon, r.lat)) for r in p.itertuples(index=False)],
    }
    files = {
        "g": tmp_path / "g.geojson",
        "growth": tmp_path / "growth.csv",
        "geo": tmp_path / "geo.csv",
        "cw": tmp_path / "cw.csv",
        "al": tmp_path / "al.json",
    }
    files["g"].write_text(json.dumps(gj), encoding="utf-8")
    growth.to_csv(files["growth"], index=False)
    geo.to_csv(files["geo"], index=False)
    crosswalk.to_csv(files["cw"], index=False)
    files["al"].write_text(
        json.dumps({"alias": {"ocos viejo": "ocos"}, "lagos": ["lago de atitlan"]}), encoding="utf-8"
    )
    out = tmp_path / "sub" / "match.csv"
    args = [str(files[k]) for k in ["g", "growth", "geo", "cw", "al"]] + [str(out)]
    assert gm.main(args) == 0
    table = pd.read_csv(out)
    assert list(table.columns) == gm.COLUMNS
    assert len(table) == 5
    summary = json.loads(capsys.readouterr().out)
    assert summary == {
        "dist_km_max_2002": round(0.1 * KM_PER_DEG, 3),
        "lejos_2002": 2,
        "municipios_2002": 3,
        "poligonos": 5,
        "por_tipo": {"2002": 3, "lago": 1, "nuevo_2018": 1},
    }


def test_main_wrong_argument_count() -> None:
    with pytest.raises(ValueError, match="expected 6 arguments"):
        gm.main(["a"])
