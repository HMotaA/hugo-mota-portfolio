# Brief B-080: map geometry for the scroll map (exact-code brief, one new file)

## Goal
Create `site/src/map/geometry.ts` with exactly the code below. The tests in `site/tests/map-geometry.test.ts` must
pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/tests/map-geometry.test.ts`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `site/public/`, `site/design/`** or any other file. The
  packages it imports (`d3-geo`, `topojson-client`, and the types `geojson` and `topojson-specification`) are already
  installed; never install anything.

## Context
M8, the scroll map. These pure functions turn the committed map topology into shapes, fit a Mercator projection to
the map area left of a year rail, find each department's centre, draw a sideways curve from a centre to a rail slot
(it leaves east, never north, so it cannot read as a destination), size lines by emigrants, and name the sequential
colour token for a band. A later brief draws the component.

## The new file `site/src/map/geometry.ts` (copy exactly; the lines after each `+`)
```diff
diff --git a/site/src/map/geometry.ts b/site/src/map/geometry.ts
new file mode 100644
index 0000000..178cdd8
--- /dev/null
+++ b/site/src/map/geometry.ts
@@ -0,0 +1,84 @@
+// Map geometry for the scroll map (M8, B-080): shapes from the committed topology, a projection fitted to the map
+// area, department centres, sideways flight paths to the year rail, line widths and band fills. Pure functions only.
+import { geoMercator, geoPath, type GeoProjection } from "d3-geo";
+import type { Feature, FeatureCollection, Geometry } from "geojson";
+import { feature } from "topojson-client";
+import type { GeometryCollection, Objects, Topology } from "topojson-specification";
+
+export const VIEW_WIDTH = 1000;
+export const VIEW_HEIGHT = 640;
+export const MAP_WIDTH = 620;
+export const RAIL_X = 880;
+export const PAD = 16;
+export const MIN_LINE = 0.5;
+export const MAX_LINE = 14;
+
+export interface MapShapes {
+  departamentos: FeatureCollection<Geometry, { id: number }>;
+  municipios: FeatureCollection<Geometry, { id: number; dept: number }>;
+  lagos: FeatureCollection<Geometry, Record<string, never>>;
+}
+
+function collection(topo: Topology<Objects>, name: string): GeometryCollection {
+  const o = topo.objects[name];
+  if (o?.type !== "GeometryCollection") throw new Error(`map data has no ${name} collection`);
+  return o;
+}
+
+/** Departments, municipalities and lakes from the committed topology; throws on a missing collection. */
+export function parseTopology(json: unknown): MapShapes {
+  const topo = json as Topology<Objects>;
+  if (topo === null || typeof topo !== "object" || topo.type !== "Topology") throw new Error("map data is not a topology");
+  return {
+    departamentos: feature(topo, collection(topo, "departamentos")) as MapShapes["departamentos"],
+    municipios: feature(topo, collection(topo, "municipios")) as MapShapes["municipios"],
+    lagos: feature(topo, collection(topo, "lagos")) as MapShapes["lagos"],
+  };
+}
+
+/** A Mercator projection that fits the departments inside the map area, left of the rail, with PAD on each side. */
+export function projectionFor(shapes: MapShapes): GeoProjection {
+  return geoMercator().fitExtent(
+    [
+      [PAD, PAD],
+      [MAP_WIDTH - PAD, VIEW_HEIGHT - PAD],
+    ],
+    shapes.departamentos,
+  );
+}
+
+/** The SVG path of one shape under the projection; empty string when it has no area. */
+export function pathOf(f: Feature, projection: GeoProjection): string {
+  return geoPath(projection)(f) ?? "";
+}
+
+/** Department id to its projected centroid [x, y]. */
+export function centres(shapes: MapShapes, projection: GeoProjection): Map<number, [number, number]> {
+  const path = geoPath(projection);
+  return new Map(shapes.departamentos.features.map((f) => [f.properties.id, path.centroid(f)]));
+}
+
+/** The y of slot i of n on the rail, evenly spaced between PAD and VIEW_HEIGHT - PAD, top to bottom. */
+export function railY(i: number, n: number): number {
+  if (n < 2) return VIEW_HEIGHT / 2;
+  return PAD + ((VIEW_HEIGHT - 2 * PAD) * i) / (n - 1);
+}
+
+/** A sideways cubic from a centre to the rail: both control points share the midpoint x, so the line leaves east. */
+export function flightPath(from: [number, number], toY: number): string {
+  const [x0, y0] = from;
+  const xm = (x0 + RAIL_X) / 2;
+  return `M${x0.toFixed(1)},${y0.toFixed(1)}C${xm.toFixed(1)},${y0.toFixed(1)} ${xm.toFixed(1)},${toY.toFixed(1)} ${RAIL_X},${toY.toFixed(1)}`;
+}
+
+/** Stroke width for a count: 0 when hidden, else MIN_LINE plus a share of MAX_LINE - MIN_LINE linear in count / max. */
+export function lineWidth(count: number | null, max: number): number {
+  if (count === null || max <= 0) return 0;
+  return MIN_LINE + ((MAX_LINE - MIN_LINE) * count) / max;
+}
+
+/** The CSS fill for a band 1 to 5: the matching sequential data token. */
+export function bandFill(banda: number): string {
+  if (!Number.isInteger(banda) || banda < 1 || banda > 5) throw new Error(`band ${banda} is not 1 to 5`);
+  return `var(--data-seq-${banda})`;
+}
```

Reference ran: `npm --prefix site run check` (typecheck, lint, 35 of 35 tests, build), 2026-12-19.

## Known pitfalls
- No colour literal: `bandFill` returns a CSS variable name, as written.
- Keep `?? ""` in `pathOf`; never a non-null assertion.

## How to work
- Create the new file with the write tool. Run commands from the current folder; don't `cd`. Keep your reasoning
  short.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only create `site/src/map/geometry.ts`; no other file, inside or outside the repo.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/map-geometry.test.ts`
