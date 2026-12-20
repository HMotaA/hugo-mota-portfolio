# Brief B-081: the scroll map's SVG stage (exact-code brief, two new files)

## Goal
Create `site/src/data/types.ts` and `site/src/map/MapStage.tsx` with exactly the code below. The tests in
`site/tests/map-stage.test.tsx` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/tests/map-stage.test.tsx`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `site/public/`, `site/design/`** or any other file. The
  stage imports from `site/src/map/geometry.ts` (already written and tested): `bandFill`, `centres`, `flightPath`,
  `lineWidth`, `MapShapes`, `pathOf`, `projectionFor`, `RAIL_X`, `railY`, `VIEW_HEIGHT`, `VIEW_WIDTH`; do not open
  or change that file. Never install anything.

## Context
M8, the scroll map. `types.ts` holds the shapes of the two site data files. `MapStage` draws one SVG: the 22
departments (outlines before step 1, filled with their band's colour token from step 1, each with a tooltip title),
the lakes, and from step 2 one line per shown year cell from each department's centre to a rail of years, thin lines
first so thick ones sit on top, plus the rail labels. Later briefs add the legend, callouts and scrolling.

## The new files (copy exactly; the lines after each `+`)
```diff
diff --git a/site/src/data/types.ts b/site/src/data/types.ts
new file mode 100644
index 0000000..49f0f3d
--- /dev/null
+++ b/site/src/data/types.ts
@@ -0,0 +1,25 @@
+// Shapes of the site data written by `make site-data` (site/schemas/tablero.schema.json, anios.schema.json).
+export type Estado = "above" | "near" | "below";
+
+export interface BoardRow {
+  id: number;
+  nombre: string;
+  hogares: number;
+  hogares_emigrante: number;
+  porcentaje: number;
+  estado: Estado;
+  banda: number;
+}
+
+export interface Board {
+  nacional: { hogares: number; hogares_emigrante: number; porcentaje: number };
+  cortes: number[];
+  cerca_puntos: number;
+  departamentos: BoardRow[];
+}
+
+export interface Years {
+  anios: string[];
+  departamentos: { id: number; conteos: (number | null)[] }[];
+  nacional: (number | null)[];
+}
diff --git a/site/src/map/MapStage.tsx b/site/src/map/MapStage.tsx
new file mode 100644
index 0000000..e687d95
--- /dev/null
+++ b/site/src/map/MapStage.tsx
@@ -0,0 +1,104 @@
+// The scroll map's SVG stage (M8, B-081): departments filled by band from step 1, lines to the year rail from step 2.
+import { useMemo } from "react";
+import type { Board, Years } from "../data/types";
+import {
+  bandFill,
+  centres,
+  flightPath,
+  lineWidth,
+  type MapShapes,
+  pathOf,
+  projectionFor,
+  RAIL_X,
+  railY,
+  VIEW_HEIGHT,
+  VIEW_WIDTH,
+} from "./geometry";
+
+const PERCENT = new Intl.NumberFormat("en", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
+
+/** The rail label for a year key: the last year is partial, and the undeclared bin has its own words. */
+export function railLabel(anio: string, last: string): string {
+  if (anio === "no_declarado") return "Not declared";
+  return anio === last ? `${anio} (part)` : anio;
+}
+
+/** The stage's accessible title for a step. */
+export function stageTitle(step: number): string {
+  const fill = "Share of households with someone abroad in 2018, by department";
+  return step >= 2 ? `${fill}, and emigrants by year of leaving` : fill;
+}
+
+interface Props {
+  shapes: MapShapes;
+  board: Board;
+  years: Years;
+  step: number;
+}
+
+export function MapStage({ shapes, board, years, step }: Props) {
+  const projection = useMemo(() => projectionFor(shapes), [shapes]);
+  const centre = useMemo(() => centres(shapes, projection), [shapes, projection]);
+  const rows = new Map(board.departamentos.map((d) => [d.id, d]));
+  const max = Math.max(0, ...years.departamentos.flatMap((d) => d.conteos.map((c) => c ?? 0)));
+  const n = years.anios.length;
+  const last = years.anios.filter((a) => a !== "no_declarado").at(-1) ?? "";
+  // One line per shown, non-zero cell, thin first so the thick lines draw on top.
+  const flights = years.departamentos
+    .flatMap((d) => {
+      const from = centre.get(d.id);
+      return from ? d.conteos.flatMap((c, i) => (c ? [{ dept: d.id, i, count: c, from }] : [])) : [];
+    })
+    .sort((a, b) => a.count - b.count);
+  return (
+    <svg className="map-stage" viewBox={`0 0 ${VIEW_WIDTH} ${VIEW_HEIGHT}`} role="img" aria-labelledby="map-title">
+      <title id="map-title">{stageTitle(step)}</title>
+      <g className="map-departments">
+        {shapes.departamentos.features.map((f) => {
+          const row = rows.get(f.properties.id);
+          return (
+            <path
+              key={f.properties.id}
+              className="map-department"
+              data-dept={f.properties.id}
+              d={pathOf(f, projection)}
+              fill={step >= 1 && row ? bandFill(row.banda) : "var(--surface-3)"}
+              stroke="var(--surface)"
+              strokeWidth={1}
+            >
+              {row ? <title>{`${row.nombre}, ${PERCENT.format(row.porcentaje)}% of households`}</title> : null}
+            </path>
+          );
+        })}
+      </g>
+      <g className="map-lakes">
+        {shapes.lagos.features.map((f, i) => (
+          <path key={i} d={pathOf(f, projection)} fill="var(--surface)" />
+        ))}
+      </g>
+      {step >= 2 ? (
+        <g className="map-flights" aria-hidden="true" fill="none" stroke="var(--ink)" strokeOpacity={0.15} strokeLinecap="round">
+          {flights.map((f) => (
+            <path
+              key={`${f.dept}-${f.i}`}
+              className="map-flight"
+              data-dept={f.dept}
+              data-anio={years.anios[f.i]}
+              d={flightPath(f.from, railY(f.i, n))}
+              strokeWidth={lineWidth(f.count, max)}
+            />
+          ))}
+        </g>
+      ) : null}
+      {step >= 2 ? (
+        <g className="map-rail" fill="var(--ink)" fontSize={12} fontFamily="var(--font-data-family)">
+          {years.anios.map((a, i) => (
+            <text key={a} className="map-rail-label" x={RAIL_X + 8} y={railY(i, n)} dominantBaseline="middle">
+              {railLabel(a, last)}
+            </text>
+          ))}
+        </g>
+      ) : null}
+    </svg>
+  );
+}
```

Reference ran: `npm --prefix site run check` (typecheck, lint, 48 of 48 tests, build), 2026-12-19.

## Known pitfalls
- No colour literal anywhere: colours are CSS variables, as written.
- No non-null assertion and no `as` cast in `MapStage.tsx`; keep `?? ""` and the `if from` checks as written.
- Both files end with exactly one newline (lint fails otherwise).

## How to work
- Create both files with the write tool. Run commands from the current folder; don't `cd`. Keep your reasoning
  short.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only create `site/src/data/types.ts` and `site/src/map/MapStage.tsx`; no other file, inside or outside the repo.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/map-stage.test.tsx`
