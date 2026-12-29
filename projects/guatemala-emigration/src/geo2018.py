"""2018 centres, distances and neighbours on 2002 municipalities (brief B-003)."""

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import Delaunay

from src.cli import arguments, need

EARTH_RADIUS_KM = 6371.0088
KM_PER_DEGREE = EARTH_RADIUS_KM * np.pi / 180.0
CAPITAL_MUNI = 101
GEO_COLUMNS = [
    "muni_2002", "departamento", "hogares_con_coord", "hogares_sin_coord", "lon", "lat", "lon_lugares",
    "lat_lugares", "desplazamiento_km", "dist_capital_km", "dist_frontera_mx_km",
]


def load_points(path: Path) -> pd.DataFrame:
    """Read only MUNICIPIO, Long and Lat from the household file; blanks become NaN."""
    h = pd.read_csv(path, usecols=["MUNICIPIO", "Long", "Lat"], dtype=str, encoding="utf-8-sig")
    muni = pd.to_numeric(h["MUNICIPIO"].str.strip(), errors="raise").astype("int64")
    lon = pd.to_numeric(h["Long"].fillna("").str.strip().replace("", np.nan), errors="raise").astype("float64")
    lat = pd.to_numeric(h["Lat"].fillna("").str.strip().replace("", np.nan), errors="raise").astype("float64")
    return pd.DataFrame({"muni": muni, "lon": lon, "lat": lat})


def load_border(path: Path) -> np.ndarray:
    """Read the border file into (n, 4) segments; consecutive vertices inside one part only."""
    v = pd.read_csv(path).sort_values(["parte", "orden"], kind="stable")
    parts: list[np.ndarray] = []
    for _, grp in v.groupby("parte", sort=True):
        lo = grp["lon"].to_numpy(dtype="float64")
        la = grp["lat"].to_numpy(dtype="float64")
        parts.append(np.column_stack([lo[:-1], la[:-1], lo[1:], la[1:]]))
    return np.vstack(parts)


def haversine_km(
    lon1: np.ndarray, lat1: np.ndarray, lon2: np.ndarray | float, lat2: np.ndarray | float
) -> np.ndarray:
    """Great-circle distance in km between coordinate pairs; broadcasts scalars and arrays."""
    p1 = np.radians(lat1)
    p2 = np.radians(lat2)
    dp = p2 - p1
    dl = np.radians(np.asarray(lon2) - np.asarray(lon1))
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    km: np.ndarray = 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a))
    return km


def border_km(lon: np.ndarray, lat: np.ndarray, segments: np.ndarray) -> np.ndarray:
    """Distance in km from each point to the nearest border segment (t clipped to the segment)."""
    out = np.empty(len(lon), dtype="float64")
    for i, (x0, y0) in enumerate(zip(lon, lat, strict=True)):
        kx = KM_PER_DEGREE * np.cos(np.radians(y0))
        ax = (segments[:, 0] - x0) * kx
        ay = (segments[:, 1] - y0) * KM_PER_DEGREE
        bx = (segments[:, 2] - x0) * kx
        by = (segments[:, 3] - y0) * KM_PER_DEGREE
        dx, dy = bx - ax, by - ay
        len2 = dx * dx + dy * dy
        t = np.where(len2 > 0, -(ax * dx + ay * dy) / np.where(len2 > 0, len2, 1.0), 0.0)
        t = np.clip(t, 0.0, 1.0)
        out[i] = np.min(np.sqrt((ax + t * dx) ** 2 + (ay + t * dy) ** 2))
    return out


def centroids(points: pd.DataFrame, parents: dict[int, int]) -> pd.DataFrame:
    """Household-weighted centre per 2002 municipality, with new municipalities folded into parents."""
    p = points.copy()
    p["muni_2002"] = p["muni"].map(lambda m: parents.get(m, m)).astype("int64")
    has = p["lon"].notna() & p["lat"].notna()
    counts = p.groupby("muni_2002").agg(total=("muni", "size"))
    counts["hogares_con_coord"] = has.groupby(p["muni_2002"]).sum().astype("int64")
    counts["hogares_sin_coord"] = (counts["total"] - counts["hogares_con_coord"]).astype("int64")
    c = p[has]
    weighted = c.groupby("muni_2002")[["lon", "lat"]].mean()
    places = (
        c.drop_duplicates(["muni_2002", "lon", "lat"])
        .groupby("muni_2002")[["lon", "lat"]]
        .mean()
        .rename(columns={"lon": "lon_lugares", "lat": "lat_lugares"})
    )
    out = counts[["hogares_con_coord", "hogares_sin_coord"]].join(weighted).join(places).reset_index()
    out.insert(1, "departamento", (out["muni_2002"] // 100).astype("int64"))
    return out.sort_values("muni_2002").reset_index(drop=True)


def neighbours(cent: pd.DataFrame) -> pd.DataFrame:
    """Delaunay triangulation of the centres: one sorted, unique edge per row."""
    lon = cent["lon"].to_numpy(dtype="float64")
    lat = cent["lat"].to_numpy(dtype="float64")
    codes = cent["muni_2002"].to_numpy(dtype="int64")
    kx = KM_PER_DEGREE * np.cos(np.radians(lat.mean()))
    tri = Delaunay(np.column_stack([lon * kx, lat * KM_PER_DEGREE]))
    edges: set[tuple[int, int]] = set()
    for simplex in tri.simplices:
        for i, j in ((0, 1), (0, 2), (1, 2)):
            a, b = int(codes[simplex[i]]), int(codes[simplex[j]])
            edges.add((min(a, b), max(a, b)))
    rows = sorted(edges)
    pos = {int(c): k for k, c in enumerate(codes)}
    ia = np.fromiter((pos[r[0]] for r in rows), dtype="int64", count=len(rows))
    ib = np.fromiter((pos[r[1]] for r in rows), dtype="int64", count=len(rows))
    km = [round(float(v), 3) for v in haversine_km(lon[ia], lat[ia], lon[ib], lat[ib])]
    return pd.DataFrame({"muni_a": [r[0] for r in rows], "muni_b": [r[1] for r in rows], "km": km})


def main(argv: list[str]) -> int:
    """Run the full pipeline and write the geo and neighbour files."""
    given = arguments(argv, "hogar_csv crosswalk_csv border_csv geo_out neighbours_out")
    hogar_csv, crosswalk_csv, border_csv, geo_out, neighbours_out = (Path(a) for a in given)
    need(hogar_csv)
    parents: dict[int, int] = {}
    with open(crosswalk_csv, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            parents[int(row["cod_2018"])] = int(row["cod_padre_2018"])
    cent = centroids(load_points(hogar_csv), parents)
    cap_row = cent.loc[cent["muni_2002"] == CAPITAL_MUNI].iloc[0]
    cap_lon = float(cap_row["lon"])
    cap_lat = float(cap_row["lat"])
    lon = cent["lon"].to_numpy(dtype="float64")
    lat = cent["lat"].to_numpy(dtype="float64")
    cent["desplazamiento_km"] = haversine_km(
        lon, lat, cent["lon_lugares"].to_numpy(dtype="float64"), cent["lat_lugares"].to_numpy(dtype="float64")
    )
    cent["dist_capital_km"] = haversine_km(lon, lat, cap_lon, cap_lat)
    cent["dist_frontera_mx_km"] = border_km(lon, lat, load_border(border_csv))
    for col in ("lon", "lat", "lon_lugares", "lat_lugares"):
        cent[col] = cent[col].round(6)
    for col in ("desplazamiento_km", "dist_capital_km", "dist_frontera_mx_km"):
        cent[col] = cent[col].round(3)
    nb = neighbours(cent)
    Path(geo_out).parent.mkdir(parents=True, exist_ok=True)
    Path(neighbours_out).parent.mkdir(parents=True, exist_ok=True)
    cent[GEO_COLUMNS].to_csv(geo_out, index=False)
    nb.to_csv(neighbours_out, index=False)
    summary = {"municipios": len(cent), "aristas": len(nb), "hogares_sin_coord": int(cent["hogares_sin_coord"].sum())}
    print(json.dumps(summary))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
