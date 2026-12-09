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
