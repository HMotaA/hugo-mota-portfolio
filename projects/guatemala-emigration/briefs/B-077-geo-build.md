# Brief B-077: build the site's map geometry (exact-code brief, one new file)

## Goal
Create `site/geo/build-geo.ts` with exactly the code below. The tests in `site/tests/geo-build.test.ts` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/tests/geo-build.test.ts`
- `site/geo/topojson-modules.d.ts` (types for two packages; read it, never edit it)
- **Do not read `docs/`, `data/`, `briefs/`, `sealed/`, `reports/`, `results/`, `extraction/`, `contracts/`,
  `config/`, `src/`** or any other file in `site/`.
- **Never run `npm --prefix site run geo` or `node site/geo/build-geo.ts`** on any file; the judge runs it on the
  real boundaries.

## Context
M8 T-802b. The site draws Guatemala's departments and municipalities. A boundary file has 342 municipal polygons and
a committed table matches each to a municipality on 2002 boundaries (or marks it a lake). This build script turns
them into one TopoJSON file with three objects: `municipios` (merged to 2002 boundaries), `departamentos` and
`lagos`. It rewinds every ring first (the file winds them the opposite way to d3), simplifies, then quantizes.
It runs in Node, which strips the TypeScript types itself; the site's tests import its functions.

## The new file `site/geo/build-geo.ts` (copy exactly; the lines after each `+`)
```diff
diff --git a/site/geo/build-geo.ts b/site/geo/build-geo.ts
new file mode 100644
index 0000000..761245d
--- /dev/null
+++ b/site/geo/build-geo.ts
@@ -0,0 +1,122 @@
+/// <reference types="node" />
+// Build the site's map geometry (T-802b): geoBoundaries' 342 municipal polygons, matched to 2002 municipalities in
+// data/geo/poligonos_a_muni2002.csv, become one TopoJSON with municipios (331, 2002 boundaries), departamentos (22)
+// and lagos (2). Run: node geo/build-geo.ts <boundaries.geojson> <matches.csv> <out.topo.json>
+import { readFileSync, writeFileSync } from "node:fs";
+import { mergeArcs, quantize } from "topojson-client";
+import { topology } from "topojson-server";
+import { presimplify, quantile, simplify } from "topojson-simplify";
+import type { GeometryObject, MultiPolygon, Objects, Polygon, Topology } from "topojson-specification";
+
+export const QUANTIZATION = 1e5;
+export const KEEP_QUANTILE = 0.15;
+export const N_ARGS = 3;
+
+export interface Match {
+  muni: number | null;
+  dept: number | null;
+  tipo: string;
+}
+
+type Ring = GeoJSON.Position[];
+type Area = GeoJSON.Polygon | GeoJSON.MultiPolygon;
+type Shape = Polygon<Match> | MultiPolygon<Match>;
+const NO_MATCH: Match = { muni: null, dept: null, tipo: "" };
+
+/** Return a shape's match properties (the empty match when it carries none). */
+function propsOf(g: Shape): Match {
+  return g.properties ?? NO_MATCH;
+}
+
+/** Return shape_id -> match from the match table; a blank code is null; a missing column or a repeated id throws. */
+export function readMatches(csv: string): Map<string, Match> {
+  const lines = csv.trim().split("\n");
+  const head = (lines[0] ?? "").split(",");
+  const col = (name: string): number => {
+    const i = head.indexOf(name);
+    if (i < 0) throw new Error(`missing column ${name}`);
+    return i;
+  };
+  const [cId, cTipo, cMuni, cDept] = [col("shape_id"), col("tipo"), col("muni_2002"), col("departamento")];
+  const num = (s: string | undefined): number | null => (s === undefined || s === "" ? null : Number(s));
+  const out = new Map<string, Match>();
+  for (const line of lines.slice(1)) {
+    const f = line.split(",");
+    const id = f[cId] ?? "";
+    if (out.has(id)) throw new Error(`shape_id ${id} twice`);
+    out.set(id, { muni: num(f[cMuni]), dept: num(f[cDept]), tipo: f[cTipo] ?? "" });
+  }
+  return out;
+}
+
+/** Reverse every ring: RFC 7946 winds exteriors anticlockwise, d3-geo draws them clockwise. */
+export function rewind(geometry: GeoJSON.Geometry): Area {
+  const flip = (r: Ring): Ring => [...r].reverse();
+  if (geometry.type === "Polygon") return { type: "Polygon", coordinates: geometry.coordinates.map(flip) };
+  if (geometry.type === "MultiPolygon") {
+    return { type: "MultiPolygon", coordinates: geometry.coordinates.map((p) => p.map(flip)) };
+  }
+  throw new Error(`unexpected geometry type ${geometry.type}`);
+}
+
+/** Merge the shapes that share `key` into one MultiPolygon each, in ascending key order. */
+export function mergeBy(topo: Topology<Objects>, shapes: Shape[], key: "muni" | "dept"): GeometryObject[] {
+  const groups = new Map<number, Shape[]>();
+  for (const g of shapes) {
+    const k = propsOf(g)[key];
+    if (typeof k !== "number") continue;
+    groups.set(k, [...(groups.get(k) ?? []), g]);
+  }
+  return [...groups.keys()]
+    .sort((a, b) => a - b)
+    .map((k) => {
+      const members = groups.get(k) ?? [];
+      const merged = mergeArcs(topo, members);
+      const props = key === "muni" ? { id: k, dept: members[0] ? propsOf(members[0]).dept : null } : { id: k };
+      return { ...merged, properties: props };
+    });
+}
+
+/** Return the site topology: municipios, departamentos and lagos, simplified and quantized. */
+export function buildTopology(fc: GeoJSON.FeatureCollection, matches: Map<string, Match>): Topology<Objects> {
+  const seen = new Set<string>();
+  const features: GeoJSON.Feature[] = fc.features.map((f) => {
+    const id = String(f.properties?.["shapeID"]);
+    const m = matches.get(id);
+    if (!m || f.geometry === null) throw new Error(`shape ${id} has no match`);
+    seen.add(id);
+    return { type: "Feature", geometry: rewind(f.geometry), properties: { ...m } };
+  });
+  for (const id of matches.keys()) if (!seen.has(id)) throw new Error(`match ${id} has no shape`);
+  const raw = presimplify(topology({ shapes: { type: "FeatureCollection", features } }, QUANTIZATION));
+  const topo = simplify(raw, quantile(raw, KEEP_QUANTILE));
+  const shapesObj = topo.objects["shapes"];
+  const shapes = (shapesObj?.type === "GeometryCollection" ? shapesObj.geometries : []) as Shape[];
+  const land = shapes.filter((g) => propsOf(g).tipo !== "lago");
+  const lakes = shapes.filter((g) => propsOf(g).tipo === "lago").map((g) => ({ ...g, properties: {} }));
+  topo.objects = {
+    municipios: { type: "GeometryCollection", geometries: mergeBy(topo, land, "muni") },
+    departamentos: { type: "GeometryCollection", geometries: mergeBy(topo, land, "dept") },
+    lagos: { type: "GeometryCollection", geometries: lakes },
+  };
+  return quantize(topo, QUANTIZATION);
+}
+
+/** Read the two inputs, write the topology and print one summary line; return the exit code. */
+export function main(argv: string[]): number {
+  if (argv.length !== N_ARGS) throw new Error("usage: build-geo.ts <boundaries.geojson> <matches.csv> <out.topo.json>");
+  const [geoPath, csvPath, outPath] = argv as [string, string, string];
+  const fc = JSON.parse(readFileSync(geoPath, "utf8")) as GeoJSON.FeatureCollection;
+  const topo = buildTopology(fc, readMatches(readFileSync(csvPath, "utf8")));
+  const text = JSON.stringify(topo);
+  writeFileSync(outPath, text);
+  const count = (k: string): number => {
+    const o = topo.objects[k];
+    return o?.type === "GeometryCollection" ? o.geometries.length : 0;
+  };
+  const summary = { municipios: count("municipios"), departamentos: count("departamentos"), lagos: count("lagos") };
+  console.log(JSON.stringify({ ...summary, bytes: text.length }));
+  return 0;
+}
+
+if (import.meta.main) process.exit(main(process.argv.slice(2)));
```

Reference ran: `npm --prefix site run test` 16 of 16 (with the reference in `site/geo/`, 2026-12-19).

## Known pitfalls
- Keep `[...r].reverse()`: `r.reverse()` would change the caller's coordinates in place, and a test checks that.
- Keep the numeric sort `(a, b) => a - b`: municipal codes run from 101 to 2217, and a plain `.sort()` puts 1001
  before 101.
- `quantize` must be the last step: `simplify` returns plain coordinates.

## How to work
- Create the new file with the write tool. Run commands from the current folder; don't `cd`. Keep your reasoning
  short.
- Never create a test or probe file anywhere, in the repo, in `/tmp` or elsewhere.

## Rules
- Only create `site/geo/build-geo.ts`; no other file, inside or outside the repo.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/geo-build.test.ts`
