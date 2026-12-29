# Geography source: the Guatemala–Mexico border

`frontera_mexico_ne10m.csv`: the vertices of the Guatemala–Mexico land border, one row per vertex
(`parte`, `orden`, `lon`, `lat`, degrees WGS84). 259 vertices in 36 connected parts, from the mouth of the Suchiate
river (14.546°N, 92.246°W) to the Belize tripoint (17.814°N, 89.160°W). Used only for the border distance
(`src/geo2018.py`).

- **Source:** Natural Earth, 1:10m Cultural Vectors, *Admin 0 – Boundary Lines (land)* (master branch; the release
  files on naciscdn.org are dated 2022-05-13), from `github.com/nvkelso/natural-earth-vector`, file `geojson/ne_10m_admin_0_boundary_lines_land.geojson`,
  downloaded 2026-12-08 (SHA-256 of the downloaded file:
  `74d9c16229c095fde65943a9919e337682f044bcebccb120764f38edf3b70f4a`). The one feature whose two sides are MEX and
  GTM (`ne_id` 1746707717) was kept, its coordinates copied as written.
- **License:** public domain. Citation: "Made with Natural Earth. Free vector and raster map data @
  naturalearthdata.com."
- **Precision:** a 1:10m line; small border bends are simplified, an error of the order of 1 km, small against
  municipal distances of 3 to 240 km.

# Geography source: municipal boundaries (T-801)

`geoBoundaries-GTM-ADM2.geojson`: 342 municipal polygons of Guatemala (341 Polygon, 1 MultiPolygon; 111,574
vertices; longitude −92.240 to −88.221, latitude 13.739 to 17.819). Properties: `shapeName`, `shapeID`,
`shapeGroup`, `shapeISO`, `shapeType`; **no INE municipality code and no department**, so matching to the 331
municipalities on 2002 boundaries is T-802's job (names checked against centroids in `data/derived/geo_2002.csv`).

- **Source:** geoBoundaries gbOpen API, `https://www.geoboundaries.org/api/current/gbOpen/GTM/ADM2/`, downloaded
  2026-12-19 with Hugo's yes (stop S5b answer), 5,048,077 bytes, SHA-256
  `8350055c1f78aad5371e67335bcf896af0bec78d70bfcd45520467e19222c224`.
- **License:** CC BY 3.0 IGO; attribution and citation in `LICENSES.md`.
- **Not committed:** `.gitignore` leaves it out; `scripts/fetch_geo.sh` fetches the same snapshot and fails on any
  hash difference.

## Site geometry (T-802b)

`site/public/geo/muni2002.topo.json` is built from the boundary file and `poligonos_a_muni2002.csv` by
`npm --prefix site run geo` (`site/geo/build-geo.ts`): rings rewound for d3, simplified (`KEEP_QUANTILE` 0.15),
merged to 331 municipalities and 22 departments, lakes kept apart, quantized to 1e5. A gate rebuilds it and compares
it byte for byte.

