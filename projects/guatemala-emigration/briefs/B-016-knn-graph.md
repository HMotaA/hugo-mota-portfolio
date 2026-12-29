# Brief B-016: the k = 5 nearest-neighbour graph (exact-code brief: the graph is pre-registered)

## Goal
Create `src/knn_graph.py` exactly as written below. The tests in `tests/test_knn_graph.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_knn_graph.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/` or any file in `src/`.**

## Context
The pre-registration names a k = 5 nearest-neighbour graph as the sensitivity check for the spatial graph (the
primary graph is a Delaunay triangulation). This file builds it: each municipality's 5 nearest by great-circle
distance, joined as a union, one sorted row per edge, in the same format as the existing neighbour file. It uses
`haversine_km` from `src/geo2018.py` (already written; imported below; do not change it).

## File: `src/knn_graph.py` (copy exactly; end the file with a newline)
```python
"""The k = 5 nearest-neighbour graph of the centres (prereg-part2 §5 sensitivity to the Delaunay graph)."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.geo2018 import haversine_km

K = 5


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
    geo_csv, data_csv, out_csv = (Path(a) for a in argv)
    ids = pd.read_csv(data_csv)["muni_2002"].tolist()
    e = knn_edges(pd.read_csv(geo_csv), ids, K)
    e.to_csv(out_csv, index=False, lineterminator="\n")
    print(json.dumps({"k": K, "municipios": len(ids), "aristas": len(e), "sobre_100_km": int((e["km"] > 100).sum())}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.
- Do not run `python -m` on any module in `src/`; the judge runs the full data.

## Rules
- Only create `src/knn_graph.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_knn_graph.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
