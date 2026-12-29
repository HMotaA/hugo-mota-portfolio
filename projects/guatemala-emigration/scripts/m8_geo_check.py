"""T-802 judge check: each 2002 municipal centre lies inside its matched polygon or near its edge (no geometry lib).

Usage: python scripts/m8_geo_check.py <geojson> <match_csv> <geo_2002_csv> [max_km]
Prints one summary line; exits 1 if a municipality's centre is more than max_km (default 5) from its polygon.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

KM_LAT = 110.57
KM_LON_EQ = 111.32
DEFAULT_MAX_KM = 5.0
MIN_ARGS = 3


def _rings(geom: dict) -> list[list[np.ndarray]]:
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    return [[np.asarray(ring, dtype=float) for ring in poly] for poly in polys]


def _in_ring(x: float, y: float, ring: np.ndarray) -> bool:
    xi, yi = ring[:, 0], ring[:, 1]
    xj, yj = np.roll(xi, 1), np.roll(yi, 1)
    with np.errstate(divide="ignore", invalid="ignore"):
        cross = ((yi > y) != (yj > y)) & (x < (xj - xi) * (y - yi) / (yj - yi) + xi)
    return bool(cross.sum() % 2)


def _edge_km(x: float, y: float, ring: np.ndarray) -> float:
    kx = KM_LON_EQ * np.cos(np.radians(y))
    a, b = ring[:-1], ring[1:]
    px, py = (x - a[:, 0]) * kx, (y - a[:, 1]) * KM_LAT
    dx, dy = (b[:, 0] - a[:, 0]) * kx, (b[:, 1] - a[:, 1]) * KM_LAT
    t = np.clip((px * dx + py * dy) / np.maximum(dx * dx + dy * dy, 1e-12), 0, 1)
    return float(np.min(np.hypot(px - t * dx, py - t * dy)))


def distance_km(x: float, y: float, geom: dict) -> float:
    """Return 0 when (x, y) is inside the geometry (holes excluded), else the distance in km to its nearest edge."""
    polys = _rings(geom)
    for poly in polys:
        if _in_ring(x, y, poly[0]) and not any(_in_ring(x, y, hole) for hole in poly[1:]):
            return 0.0
    return min(_edge_km(x, y, ring) for poly in polys for ring in poly)


def main(argv: list[str]) -> int:
    """Check every 2002 municipality of the match table against its polygon; print a summary line."""
    if len(argv) < MIN_ARGS:
        sys.stderr.write(__doc__ or "")
        return 2
    max_km = float(argv[3]) if len(argv) > MIN_ARGS else DEFAULT_MAX_KM
    shapes = {
        f["properties"]["shapeID"]: f["geometry"]
        for f in json.loads(Path(argv[0]).read_text(encoding="utf-8"))["features"]
    }
    match = pd.read_csv(argv[1])
    geo = pd.read_csv(argv[2]).set_index("muni_2002")
    old = match[match["tipo"] == "2002"]
    km = [
        distance_km(geo.loc[m, "lon_lugares"], geo.loc[m, "lat_lugares"], shapes[s])
        for m, s in zip(old["muni_2002"].astype(int), old["shape_id"], strict=True)
    ]
    km_arr = np.asarray(km)
    far = old.loc[~(km_arr <= max_km), "shape_name"].tolist()  # a missing distance is a miss, not a pass
    print(
        json.dumps(
            {
                "municipios": len(old),
                "dentro": int((km_arr == 0).sum()),
                "km_max_al_borde": round(float(km_arr.max()), 2),
                "mas_de_max_km": far,
            },
            ensure_ascii=False,
        )
    )
    return 1 if far else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
