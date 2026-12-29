"""Match geoBoundaries municipal polygons to the 331 municipalities on 2002 boundaries (T-802); no geometry library."""

import json
import sys
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

EARTH_KM = 6371.0088
N_ARGS = 6
FAR_KM = 5.0
COLUMNS = ["shape_id", "shape_name", "tipo", "muni_2002", "departamento", "dist_km"]


def norm_name(name: str) -> str:
    """Return name in lower case, without accents, with runs of whitespace as single spaces."""
    text = unicodedata.normalize("NFKD", name.lower())
    return " ".join("".join(ch for ch in text if not unicodedata.combining(ch)).split())


def load_polygons(path: Path) -> pd.DataFrame:
    """Return shape_id, shape_name, lon, lat per feature; lon and lat are the mean of every outer-ring vertex."""
    features = json.loads(path.read_text(encoding="utf-8"))["features"]
    rows = []
    for feature in features:
        geom = feature["geometry"]
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        pts = [pt for poly in polys for pt in poly[0]]
        rows.append(
            {
                "shape_id": feature["properties"]["shapeID"],
                "shape_name": feature["properties"]["shapeName"],
                "lon": sum(pt[0] for pt in pts) / len(pts),
                "lat": sum(pt[1] for pt in pts) / len(pts),
            }
        )
    return pd.DataFrame(rows, columns=["shape_id", "shape_name", "lon", "lat"])


def build_targets(growth: pd.DataFrame, geo: pd.DataFrame, crosswalk: pd.DataFrame) -> pd.DataFrame:
    """Return key, tipo, muni_2002, departamento, lon, lat: one row per 2002 municipality, then one per new one."""
    base = growth[["code", "dep", "name"]].merge(
        geo[["muni_2002", "departamento", "lon_lugares", "lat_lugares"]],
        left_on="code",
        right_on="muni_2002",
        how="inner",
        validate="one_to_one",
    )
    if len(base) != len(growth):
        raise ValueError(f"{len(growth) - len(base)} municipalities have no centre in geo_2002")
    old = pd.DataFrame(
        {
            "key": base["name"].map(norm_name),
            "tipo": "2002",
            "muni_2002": base["code"].astype("int64"),
            "departamento": base["departamento"].astype("int64"),
            "lon": base["lon_lugares"],
            "lat": base["lat_lugares"],
            "dep_key": base["dep"].map(norm_name),
        }
    )
    lookup = {(d, k): i for i, (d, k) in enumerate(zip(old["dep_key"], old["key"], strict=True))}
    new_rows = []
    for row in crosswalk.itertuples(index=False):
        pos = lookup.get((norm_name(row.departamento), norm_name(row.padre_2002)))
        if pos is None:
            raise ValueError(f"parent {row.padre_2002!r} of {row.municipio_2018!r} not found")
        parent = old.iloc[pos]
        new_rows.append(
            {
                "key": norm_name(row.municipio_2018),
                "tipo": "nuevo_2018",
                "muni_2002": int(parent["muni_2002"]),
                "departamento": int(parent["departamento"]),
                "lon": parent["lon"],
                "lat": parent["lat"],
            }
        )
    new = pd.DataFrame(new_rows, columns=["key", "tipo", "muni_2002", "departamento", "lon", "lat"])
    return pd.concat([old.drop(columns="dep_key"), new], ignore_index=True)


def match(polys: pd.DataFrame, targets: pd.DataFrame, alias: dict[str, str], lakes: list[str]) -> pd.DataFrame:
    """Return COLUMNS, one row per polygon in polys' order; each target is used exactly once, lakes by none."""
    rows = []
    used: set[int] = set()
    for poly in polys.itertuples(index=False):
        key = norm_name(poly.shape_name)
        if key in lakes:
            rows.append([poly.shape_id, poly.shape_name, "lago", pd.NA, pd.NA, np.nan])
            continue
        cand = targets[targets["key"] == alias.get(key, key)]
        if cand.empty:
            raise ValueError(f"no municipality for polygon {poly.shape_name!r}")
        lat1, lon1 = np.radians(poly.lat), np.radians(poly.lon)
        lat2, lon2 = np.radians(cand["lat"].to_numpy()), np.radians(cand["lon"].to_numpy())
        h = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
        km = 2 * EARTH_KM * np.arcsin(np.sqrt(h))
        best = int(np.argmin(km))
        idx = int(cand.index[best])
        if idx in used:
            raise ValueError(f"municipality {cand.loc[idx, 'key']!r} matched twice")
        used.add(idx)
        t = cand.loc[idx]
        rows.append([poly.shape_id, poly.shape_name, t["tipo"], t["muni_2002"], t["departamento"], float(km[best])])
    missing = sorted(set(targets.index) - used)
    if missing:
        raise ValueError(f"municipalities with no polygon: {targets.loc[missing, 'key'].tolist()}")
    out = pd.DataFrame(rows, columns=COLUMNS)
    out["muni_2002"] = out["muni_2002"].astype("Int64")
    out["departamento"] = out["departamento"].astype("Int64")
    return out


def main(argv: list[str]) -> int:
    """CLI: geojson growth_check geo_2002 crosswalk aliases_json out_csv; write the match table, print a summary."""
    if len(argv) != N_ARGS:
        raise ValueError("expected 6 arguments")
    geojson, growth_csv, geo_csv, crosswalk_csv, aliases_json, out_csv = argv
    aliases = json.loads(Path(aliases_json).read_text(encoding="utf-8"))
    targets = build_targets(pd.read_csv(growth_csv), pd.read_csv(geo_csv), pd.read_csv(crosswalk_csv))
    table = match(load_polygons(Path(geojson)), targets, aliases["alias"], aliases["lagos"])
    Path(out_csv).parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out_csv, index=False, float_format="%.3f")
    old = table[table["tipo"] == "2002"]
    summary = {
        "poligonos": len(table),
        "por_tipo": {k: int(v) for k, v in table["tipo"].value_counts().sort_index().items()},
        "municipios_2002": int(table["muni_2002"].nunique()),
        "dist_km_max_2002": round(float(old["dist_km"].max()), 3),
        "lejos_2002": int((old["dist_km"] > FAR_KM).sum()),
    }
    sys.stdout.write(json.dumps(summary, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
