# Brief B-085: a readable year rail (exact-code brief, small edits to two files)

## Goal
Apply exactly the edits below to `site/src/map/geometry.ts` and `site/src/map/MapStage.tsx`. The tests in
`site/tests/map-geometry.test.ts` and `site/tests/map-stage.test.tsx` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/map/geometry.ts` and `site/src/map/MapStage.tsx` (only the lines the diff names)
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `site/public/`, `site/design/`, `site/tests/`** or any
  other file. Never install anything.

## Context
M8, the scroll map. At the stage's real size the rail labels were about 7 px tall. The rail moves left (880 to 820)
so larger labels (20 units) fit, and the two long labels become "2018*" and "No year"; a later brief makes the
legend explain both.

## The edits (the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/projects/guatemala-emigration/site/src/map/MapStage.tsx b/projects/guatemala-emigration/site/src/map/MapStage.tsx
index e687d95..5cecfcb 100644
--- a/projects/guatemala-emigration/site/src/map/MapStage.tsx
+++ b/projects/guatemala-emigration/site/src/map/MapStage.tsx
@@ -17,10 +17,10 @@ import {
 
 const PERCENT = new Intl.NumberFormat("en", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
 
-/** The rail label for a year key: the last year is partial, and the undeclared bin has its own words. */
+/** The rail label for a year key: the partial last year gets a star, the undeclared bin "No year" (legend explains). */
 export function railLabel(anio: string, last: string): string {
-  if (anio === "no_declarado") return "Not declared";
-  return anio === last ? `${anio} (part)` : anio;
+  if (anio === "no_declarado") return "No year";
+  return anio === last ? `${anio}*` : anio;
 }
 
 /** The stage's accessible title for a step. */
@@ -91,7 +91,7 @@ export function MapStage({ shapes, board, years, step }: Props) {
         </g>
       ) : null}
       {step >= 2 ? (
-        <g className="map-rail" fill="var(--ink)" fontSize={12} fontFamily="var(--font-data-family)">
+        <g className="map-rail" fill="var(--ink)" fontSize={20} fontFamily="var(--font-data-family)">
           {years.anios.map((a, i) => (
             <text key={a} className="map-rail-label" x={RAIL_X + 8} y={railY(i, n)} dominantBaseline="middle">
               {railLabel(a, last)}
diff --git a/projects/guatemala-emigration/site/src/map/geometry.ts b/projects/guatemala-emigration/site/src/map/geometry.ts
index 178cdd8..cf5fcd8 100644
--- a/projects/guatemala-emigration/site/src/map/geometry.ts
+++ b/projects/guatemala-emigration/site/src/map/geometry.ts
@@ -8,7 +8,7 @@ import type { GeometryCollection, Objects, Topology } from "topojson-specificati
 export const VIEW_WIDTH = 1000;
 export const VIEW_HEIGHT = 640;
 export const MAP_WIDTH = 620;
-export const RAIL_X = 880;
+export const RAIL_X = 820;
 export const PAD = 16;
 export const MIN_LINE = 0.5;
 export const MAX_LINE = 14;
```

Reference ran: `npm --prefix site run check` (typecheck, lint, 77 of 77 tests, build), 2026-12-19.

## Known pitfalls
- Five lines change in total; change nothing else. Keep each file's final newline.

## How to work
- Small, targeted edits with the edit tool, one per changed line; never rewrite a whole file. Run commands from the
  current folder; don't `cd`. Keep your reasoning short.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only edit `site/src/map/geometry.ts` and `site/src/map/MapStage.tsx`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/map-geometry.test.ts tests/map-stage.test.tsx`
