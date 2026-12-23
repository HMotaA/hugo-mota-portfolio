# Derived data: 2018 emigration target

`target_2018_dev.csv`: one row per municipality on 2002 boundaries, **development departments only** (266 of 331;
the 9 municipalities created after 2002 are folded into their parent). Built by `src/target2018.py` from the 2018
census household and emigrant files (INE, public microdata); only these municipal aggregates are kept here.

**Not masked:** these files are the study's input, so they hold the counts of 15 municipalities that the published
reports hide for being under the suppression limits (D-35, D-40).

| Column | Meaning |
|---|---|
| `muni_2002` | the 2002 municipality, by its parent's 2018 code |
| `departamento` | department code (1–22) |
| `hogares` | households counted in 2018 |
| `hogares_pei1` | households that answered someone left to live abroad since 2002 |
| `hogares_emig_2008_2018` | **primary target:** households with at least one listed emigrant who left in 2008–2018 |
| `hogares_emig_2009_2018` | the same for 2009–2018 (window sensitivity, plan amendment 1) |
| `hogares_emig_cota_sup` | upper bound: also households that answered yes and have an emigrant with year 9999 or without details |
| `emigrantes_2008_2018` | listed emigrants who left in 2008–2018 |
| `emigrantes_9999` | listed emigrants with year not declared |
| `emigrantes_sin_detalle` | emigrants the household reported but did not list (no year, sex or age) |

**Sealed:** the 65 municipalities of the 4 test departments (`config/test_departments.json`) are written only to
the ignored `sealed/target_2018_test.csv`, opened once at step 9 of the plan. Its SHA-256 at the time of the lock:
`e0ca362b939ff3c9ac300672188cc7d0baf3661e288a34ea338e4750ff97405f`.

Independent check: the development totals (2,835,795 households; 108,601 with an emigrant in 2008–2018) were
recomputed with SQL straight from the raw files.

## Geography inputs (all 331 municipalities)

Built by `src/geo2018.py` from the 2018 household file's coordinates (one point per populated place; only
`MUNICIPIO`, `Long`, `Lat` are read) and the Natural Earth border line in `data/geo/`. Inputs only: no outcome.

`geo_2002.csv`, one row per 2002 municipality:

| Column | Meaning |
|---|---|
| `hogares_con_coord`, `hogares_sin_coord` | 2018 households with and without coordinates |
| `lon`, `lat` | household-weighted centre (degrees WGS84; 6 decimals) |
| `lon_lugares`, `lat_lugares` | mean of the distinct populated-place points, each counted once |
| `desplazamiento_km` | distance between the two centres |
| `dist_capital_km` | great-circle distance to the household-weighted centre of 101 (Guatemala City) |
| `dist_frontera_mx_km` | shortest distance to the Guatemala–Mexico border line |

`vecinos_2002.csv`: one row per neighbour pair (`muni_a` < `muni_b`, `km` between centres), from a Delaunay
triangulation of the centres (decision D-20 in `docs/data-decisions.md`).

## k = 5 nearest-neighbour graph (development municipalities)

`vecinos_knn5_dev.csv`: the sensitivity graph of `docs/prereg-part2.md` §5. For each of the 266 development
municipalities, its 5 nearest centres (great-circle km from `geo_2002.csv`) among the development municipalities,
joined as a union. Same columns as `vecinos_2002.csv`; 833 edges, one over 100 km (103.9 km). Built by
`src/knn_graph.py` (B-016): `python -m src.knn_graph data/derived/geo_2002.csv data/derived/dataset_dev.csv
data/derived/vecinos_knn5_dev.csv`.
