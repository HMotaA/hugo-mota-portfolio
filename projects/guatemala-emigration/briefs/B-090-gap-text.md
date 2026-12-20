# Brief B-090: the gap map's step text and legend (exact-code brief, edits to two files)

## Goal
Apply exactly the edits below to `site/src/map/steps.ts` and `site/src/map/MapLegend.tsx`. The tests in
`site/tests/map-legend.test.tsx` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/map/steps.ts` and `site/src/map/MapLegend.tsx`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`** or any other file. `GAP_FILL`, `GAP_STEP` and `HATCH` are exported from `site/src/map/MapStage.tsx`
  (written and tested); the `Gap` type is in `site/src/data/types.ts`; do not open or change them. Never install
  anything.

## Context
M8, the gap map. With gap data, the scroll map gets a fifth step whose paragraph is built from the counts, and from
step 5 the legend shows the four gap classes with their counts instead of the department bands.

## The edits (the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/map/MapLegend.tsx b/site/src/map/MapLegend.tsx
index b8f5a9f..f3856ec 100644
--- a/site/src/map/MapLegend.tsx
+++ b/site/src/map/MapLegend.tsx
@@ -1,6 +1,8 @@
-// The scroll map's legend (M8, B-082): the five fill bands with their unit and base, and the lines from step 2.
-import type { Board } from "../data/types";
+// The scroll map's legend (M8, B-082; gap map B-090): the fill bands with their unit and base, the lines from step 2,
+// and from step 5 the gap classes with their counts.
+import type { Board, Gap } from "../data/types";
 import { bandFill } from "./geometry";
+import { GAP_FILL, GAP_STEP, HATCH } from "./MapStage";
 
 const P2 = new Intl.NumberFormat("en", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
 const P0 = new Intl.NumberFormat("en", { maximumFractionDigits: 1 });
@@ -21,9 +23,39 @@ export function bandLabels(cortes: number[]): string[] {
 interface Props {
   board: Board;
   step: number;
+  gap?: Gap | null;
 }
 
-export function MapLegend({ board, step }: Props) {
+/** The gap legend's four items: label, fill and count, in reading order. */
+export function gapItems(gap: Gap): { label: string; fill: string; count: number }[] {
+  return [
+    { label: "More than predicted", fill: GAP_FILL.more, count: gap.conteos.more },
+    { label: "Less than predicted", fill: GAP_FILL.less, count: gap.conteos.less },
+    { label: "No clear gap", fill: GAP_FILL.none, count: gap.conteos.none },
+    { label: "Too few households to publish", fill: HATCH, count: gap.conteos.hidden },
+  ];
+}
+
+export function MapLegend({ board, step, gap = null }: Props) {
+  if (step >= GAP_STEP && gap !== null) {
+    return (
+      <div className="map-legend">
+        <p className="map-legend-title">
+          Municipalities, emigration in 2018 against the 2002 prediction ({gap.nivel}% level)
+        </p>
+        <ul className="map-legend-gap">
+          {gapItems(gap).map((it) => (
+            <li key={it.label}>
+              <svg className="map-legend-swatch" viewBox="0 0 12 12" aria-hidden="true">
+                <rect width={12} height={12} fill={it.fill} stroke="var(--ink-muted)" strokeWidth={0.5} />
+              </svg>
+              {it.label}: {it.count}
+            </li>
+          ))}
+        </ul>
+      </div>
+    );
+  }
   return (
     <div className="map-legend">
       <p className="map-legend-title">Households with someone abroad in 2018 (%), published municipalities</p>
diff --git a/site/src/map/steps.ts b/site/src/map/steps.ts
index 11f7b67..6617875 100644
--- a/site/src/map/steps.ts
+++ b/site/src/map/steps.ts
@@ -1,5 +1,5 @@
-// The scroll map's step text (M8, B-082), built from the site data so no number is typed.
-import type { Board, Years } from "../data/types";
+// The scroll map's step text (M8, B-082; step 5 B-090), built from the site data so no number is typed.
+import type { Board, Gap, Years } from "../data/types";
 
 export interface MapStep {
   n: number;
@@ -20,8 +20,8 @@ function declared(years: Years): [string, number][] {
   });
 }
 
-/** The four steps of the scroll map, each a heading and one paragraph from the data. */
-export function mapSteps(board: Board, years: Years): MapStep[] {
+/** The scroll map's steps, each a heading and one paragraph from the data; the fifth only with gap data. */
+export function mapSteps(board: Board, years: Years, gap: Gap | null = null): MapStep[] {
   const [a, b, c] = board.departamentos;
   const pct = (p: number) => `${P2.format(p)}%`;
   const dec = declared(years);
@@ -30,7 +30,7 @@ export function mapSteps(board: Board, years: Years): MapStep[] {
   const peak = dec.reduce((m, x) => (x[1] > m[1] ? x : m), ["", -1] as [string, number]);
   const nd = years.nacional[years.anios.indexOf("no_declarado")] ?? null;
   const ndText = nd === null ? "" : ` ${N.format(nd)} people have no declared year.`;
-  return [
+  const steps: MapStep[] = [
     {
       n: 1,
       heading: "Where",
@@ -52,4 +52,15 @@ export function mapSteps(board: Board, years: Years): MapStep[] {
       text: `The largest year is ${peak[0]}, with ${N.format(peak[1])} people still abroad in 2018. Earlier years count only those who had not returned by 2018, so they are undercounted by design, and 2018 covers part of the year.${ndText}`,
     },
   ];
+  if (gap === null) return steps;
+  const k = gap.conteos;
+  const test = gap.municipios.filter((m) => m.prueba).length;
+  return [
+    ...steps,
+    {
+      n: 5,
+      heading: "More or less than predicted",
+      text: `Against what each municipality's 2002 conditions predicted, ${N.format(k.more)} had more emigration in 2018 and ${N.format(k.less)} had less, at the ${gap.nivel}% level; ${N.format(k.none)} show no clear gap. ${N.format(k.hidden)} are hatched: too few households to publish. The ${N.format(test)} municipalities of the four test departments were opened earlier in the study, so they are not a fresh test.`,
+    },
+  ];
 }
```

Reference ran: `npm --prefix site run check` (typecheck, lint, 86 of 86 tests, build), 2026-12-19.

## Known pitfalls
- In `steps.ts` the existing `return [` becomes `const steps: MapStep[] = [`; the four existing steps do not change.
- In `MapLegend.tsx` the early return for the gap legend goes before the existing `return (`, which stays as it is.
- Keep each file's final newline.

## How to work
- Small, targeted edits with the edit tool, one per hunk; never rewrite a whole file. Run commands from the current
  folder; don't `cd`. Keep your reasoning short.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only edit `site/src/map/steps.ts` and `site/src/map/MapLegend.tsx`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/map-legend.test.tsx`
