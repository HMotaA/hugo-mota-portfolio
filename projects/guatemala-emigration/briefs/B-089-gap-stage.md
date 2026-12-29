# Brief B-089: the gap map as the scroll map's fifth step (exact-code brief, edits to two files)

## Goal
Apply exactly the edits below to `site/src/data/types.ts` and `site/src/map/MapStage.tsx`. The tests in
`site/tests/map-stage.test.tsx` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/data/types.ts` and `site/src/map/MapStage.tsx`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`** or any other file. Never install anything.

## Context
M8, the signature moment. From step 5 the stage draws the 331 municipalities by their gap class at 90% (more, less,
no clear gap), hatches the ones whose count is suppressed, keeps the departments as ink outlines on top, and drops
the lines and the year rail. Without gap data it stays on the department map.

## The edits (the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/data/types.ts b/site/src/data/types.ts
index 49f0f3d..c489df2 100644
--- a/site/src/data/types.ts
+++ b/site/src/data/types.ts
@@ -23,3 +23,11 @@ export interface Years {
   departamentos: { id: number; conteos: (number | null)[] }[];
   nacional: (number | null)[];
 }
+
+export type GapClass = "more" | "less" | "none";
+
+export interface Gap {
+  nivel: number;
+  municipios: { id: number; clase: GapClass | null; prueba: boolean }[];
+  conteos: { more: number; less: number; none: number; hidden: number };
+}
diff --git a/site/src/map/MapStage.tsx b/site/src/map/MapStage.tsx
index 5cecfcb..e329e27 100644
--- a/site/src/map/MapStage.tsx
+++ b/site/src/map/MapStage.tsx
@@ -1,6 +1,6 @@
 // The scroll map's SVG stage (M8, B-081): departments filled by band from step 1, lines to the year rail from step 2.
 import { useMemo } from "react";
-import type { Board, Years } from "../data/types";
+import type { Board, Gap, GapClass, Years } from "../data/types";
 import {
   bandFill,
   centres,
@@ -16,6 +16,13 @@ import {
 } from "./geometry";
 
 const PERCENT = new Intl.NumberFormat("en", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
+export const GAP_STEP = 5;
+export const GAP_FILL: Record<GapClass, string> = {
+  more: "var(--data-div-3)",
+  less: "var(--data-div-1)",
+  none: "var(--surface-3)",
+};
+export const HATCH = "url(#map-hatch)";
 
 /** The rail label for a year key: the partial last year gets a star, the undeclared bin "No year" (legend explains). */
 export function railLabel(anio: string, last: string): string {
@@ -26,6 +33,7 @@ export function railLabel(anio: string, last: string): string {
 /** The stage's accessible title for a step. */
 export function stageTitle(step: number): string {
   const fill = "Share of households with someone abroad in 2018, by department";
+  if (step >= GAP_STEP) return "Municipalities with more or less emigration than their 2002 conditions predicted";
   return step >= 2 ? `${fill}, and emigrants by year of leaving` : fill;
 }
 
@@ -34,14 +42,17 @@ interface Props {
   board: Board;
   years: Years;
   step: number;
+  gap?: Gap | null;
 }
 
-export function MapStage({ shapes, board, years, step }: Props) {
+export function MapStage({ shapes, board, years, step, gap = null }: Props) {
   const projection = useMemo(() => projectionFor(shapes), [shapes]);
   const centre = useMemo(() => centres(shapes, projection), [shapes, projection]);
   const rows = new Map(board.departamentos.map((d) => [d.id, d]));
   const max = Math.max(0, ...years.departamentos.flatMap((d) => d.conteos.map((c) => c ?? 0)));
   const n = years.anios.length;
+  const showGap = step >= GAP_STEP && gap !== null;
+  const gapClass = new Map(gap?.municipios.map((m) => [m.id, m.clase]) ?? []);
   const last = years.anios.filter((a) => a !== "no_declarado").at(-1) ?? "";
   // One line per shown, non-zero cell, thin first so the thick lines draw on top.
   const flights = years.departamentos
@@ -53,6 +64,31 @@ export function MapStage({ shapes, board, years, step }: Props) {
   return (
     <svg className="map-stage" viewBox={`0 0 ${VIEW_WIDTH} ${VIEW_HEIGHT}`} role="img" aria-labelledby="map-title">
       <title id="map-title">{stageTitle(step)}</title>
+      <defs>
+        <pattern id="map-hatch" width={6} height={6} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
+          <rect width={6} height={6} fill="var(--surface)" />
+          <line x1={0} y1={0} x2={0} y2={6} stroke="var(--ink-muted)" strokeWidth={2} />
+        </pattern>
+      </defs>
+      {showGap ? (
+        <g className="map-municipalities">
+          {shapes.municipios.features.map((f) => {
+            const c = gapClass.get(f.properties.id);
+            return (
+              <path
+                key={f.properties.id}
+                className="map-municipality"
+                data-muni={f.properties.id}
+                data-clase={c ?? "hidden"}
+                d={pathOf(f, projection)}
+                fill={c ? GAP_FILL[c] : HATCH}
+                stroke="var(--surface)"
+                strokeWidth={0.5}
+              />
+            );
+          })}
+        </g>
+      ) : null}
       <g className="map-departments">
         {shapes.departamentos.features.map((f) => {
           const row = rows.get(f.properties.id);
@@ -62,9 +98,9 @@ export function MapStage({ shapes, board, years, step }: Props) {
               className="map-department"
               data-dept={f.properties.id}
               d={pathOf(f, projection)}
-              fill={step >= 1 && row ? bandFill(row.banda) : "var(--surface-3)"}
-              stroke="var(--surface)"
-              strokeWidth={1}
+              fill={showGap ? "none" : step >= 1 && row ? bandFill(row.banda) : "var(--surface-3)"}
+              stroke={showGap ? "var(--ink)" : "var(--surface)"}
+              strokeWidth={showGap ? 1.5 : 1}
             >
               {row ? <title>{`${row.nombre}, ${PERCENT.format(row.porcentaje)}% of households`}</title> : null}
             </path>
@@ -76,7 +112,7 @@ export function MapStage({ shapes, board, years, step }: Props) {
           <path key={i} d={pathOf(f, projection)} fill="var(--surface)" />
         ))}
       </g>
-      {step >= 2 ? (
+      {step >= 2 && !showGap ? (
         <g className="map-flights" aria-hidden="true" fill="none" stroke="var(--ink)" strokeOpacity={0.15} strokeLinecap="round">
           {flights.map((f) => (
             <path
@@ -90,7 +126,7 @@ export function MapStage({ shapes, board, years, step }: Props) {
           ))}
         </g>
       ) : null}
-      {step >= 2 ? (
+      {step >= 2 && !showGap ? (
         <g className="map-rail" fill="var(--ink)" fontSize={20} fontFamily="var(--font-data-family)">
           {years.anios.map((a, i) => (
             <text key={a} className="map-rail-label" x={RAIL_X + 8} y={railY(i, n)} dominantBaseline="middle">
```

Reference ran: `npm --prefix site run check` (typecheck, lint, 82 of 82 tests, build), 2026-12-19.

## Known pitfalls
- `gap = null` is a default in the parameter list, exactly as shown.
- The `<defs>` block and the municipalities group go between the `<title>` and the departments group, in that order.
- Keep each file's final newline.

## How to work
- Small, targeted edits with the edit tool, one per hunk; never rewrite a whole file. Run commands from the current
  folder; don't `cd`. Keep your reasoning short.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only edit `site/src/data/types.ts` and `site/src/map/MapStage.tsx`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/map-stage.test.tsx`
