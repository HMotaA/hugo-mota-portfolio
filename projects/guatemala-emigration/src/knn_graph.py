"""The k = 5 nearest-neighbour graph of the centres (prereg-part2 §5 sensitivity to the Delaunay graph)."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.cli import arguments
from src.geo2018 import haversine_km

K = 5
FAR_KM = 100


def knn_edges(geo: pd.DataFrame, ids: list[int], k: int) -> pd.DataFrame:
    """Union of each municipality's k nearest among ids (great-circle km); one sorted row per edge, km to 3 decimals."""
    codes = np.array(sorted(int(i) for i in ids), dtype="int64")
    s = geo.set_index("muni_2002").loc[codes]
    lon = s["lon"].to_numpy(dtype="float64")
    lat = s["lat"].to_numpy(dtype="float64")
    dist = haversine_km(lon[:, None], lat[:, None], lon[None, :], lat[None, :])
    np.fill_diagonal(dist, np.inf)
    edges: set[tuple[int, int]] = set()
    for i in range(len(codes)):
        for j in np.argsort(dist[i], kind="stable")[:k]:
            a, b = int(codes[i]), int(codes[j])
            edges.add((min(a, b), max(a, b)))
    rows = sorted(edges)
    pos = {int(c): n for n, c in enumerate(codes)}
    km = [round(float(dist[pos[a], pos[b]]), 3) for a, b in rows]
    return pd.DataFrame({"muni_a": [r[0] for r in rows], "muni_b": [r[1] for r in rows], "km": km})


def main(argv: list[str]) -> int:
    """CLI: geo_csv dataset_csv out_csv; writes the k = 5 edges of the dataset's municipalities."""
    given = arguments(argv, "geo_csv data_csv out_csv")
    geo_csv, data_csv, out_csv = (Path(a) for a in given)
    ids = pd.read_csv(data_csv)["muni_2002"].tolist()
    e = knn_edges(pd.read_csv(geo_csv), ids, K)
    e.to_csv(out_csv, index=False, lineterminator="\n")
    far = int((e["km"] > FAR_KM).sum())
    print(json.dumps({"k": K, "municipios": len(ids), "aristas": len(e), "sobre_100_km": far}))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
