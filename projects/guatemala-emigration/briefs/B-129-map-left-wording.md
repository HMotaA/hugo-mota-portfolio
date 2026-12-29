# Brief B-129: the map says who the figures count (exact-code brief, edits to 4 files)

## Goal
Edit `site/src/map/steps.ts`, `site/src/map/MapLegend.tsx`, `site/src/map/MapStage.tsx`, `site/src/map/ScrollMap.tsx` exactly as below. The tests must pass:
`site/tests/map-legend.test.tsx`, `site/tests/map-stage.test.tsx`. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/map/steps.ts`
- `site/src/map/MapLegend.tsx`
- `site/src/map/MapStage.tsx`
- `site/src/map/ScrollMap.tsx`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `results/`, `site/public/`** or any other file.
  Never install anything.

## Context
The data covers households with someone who left in 2008 to 2018 and was still abroad in 2018, not everyone abroad in 
2018. This brief corrects that wording on the map: step texts, legend, the figure's label and the two tables behind 
it. The lengths matter: at 375 px a longer sentence covers the legend.

## The edits (the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/map/MapLegend.tsx b/site/src/map/MapLegend.tsx
index f3856ec..8c23677 100644
--- a/site/src/map/MapLegend.tsx
+++ b/site/src/map/MapLegend.tsx
@@ -58,7 +58,7 @@ export function MapLegend({ board, step, gap = null }: Props) {
   }
   return (
     <div className="map-legend">
-      <p className="map-legend-title">Households with someone abroad in 2018 (%), published municipalities</p>
+      <p className="map-legend-title">Households with someone who left, 2008 to 2018 (%), published municipalities</p>
       <ol className="map-legend-bands">
         {bandLabels(board.cortes).map((label, i) => (
           <li key={label}>
@@ -70,8 +70,8 @@ export function MapLegend({ board, step, gap = null }: Props) {
       <p className="map-legend-national">National: {P2.format(board.nacional.porcentaje)}%</p>
       {step >= 2 ? (
         <p className="map-legend-lines">
-          Lines: people still abroad in 2018, by year of leaving; width by count. 2018* covers part of the year. No
-          year: the year was not declared.
+          Lines: people who left in 2008 to 2018 and were still abroad, by year of leaving; width by count. 2018* covers
+          part of the year. No year: the year was not declared.
         </p>
       ) : null}
     </div>
diff --git a/site/src/map/MapStage.tsx b/site/src/map/MapStage.tsx
index e329e27..c424e34 100644
--- a/site/src/map/MapStage.tsx
+++ b/site/src/map/MapStage.tsx
@@ -32,7 +32,7 @@ export function railLabel(anio: string, last: string): string {
 
 /** The stage's accessible title for a step. */
 export function stageTitle(step: number): string {
-  const fill = "Share of households with someone abroad in 2018, by department";
+  const fill = "Share of households with someone who left in 2008 to 2018 and was still abroad, by department";
   if (step >= GAP_STEP) return "Municipalities with more or less emigration than their 2002 conditions predicted";
   return step >= 2 ? `${fill}, and emigrants by year of leaving` : fill;
 }
diff --git a/site/src/map/ScrollMap.tsx b/site/src/map/ScrollMap.tsx
index 9c663cf..65b76a2 100644
--- a/site/src/map/ScrollMap.tsx
+++ b/site/src/map/ScrollMap.tsx
@@ -24,12 +24,14 @@ function FigureTables({ board, years, gap }: { board: Board; years: Years; gap:
   return (
     <div className="map-tables">
       <table>
-        <caption>Households with someone abroad in 2018, by department (published municipalities)</caption>
+        <caption>
+          Households with someone who left in 2008 to 2018 and was still abroad, by department (published municipalities)
+        </caption>
         <thead>
           <tr>
             <th scope="col">Department</th>
             <th scope="col">Share of households (%)</th>
-            <th scope="col">Households with someone abroad</th>
+            <th scope="col">Households with someone who left</th>
           </tr>
         </thead>
         <tbody>
@@ -43,7 +45,10 @@ function FigureTables({ board, years, gap }: { board: Board; years: Years; gap:
         </tbody>
       </table>
       <table>
-        <caption>People still abroad in 2018, by year of leaving (all departments)</caption>
+        <caption>
+          People who left in 2008 to 2018 and were still abroad, by year of leaving (all departments), then those whose
+          year was not declared
+        </caption>
         <thead>
           <tr>
             <th scope="col">Year of leaving</th>
diff --git a/site/src/map/steps.ts b/site/src/map/steps.ts
index 6617875..0e3ef25 100644
--- a/site/src/map/steps.ts
+++ b/site/src/map/steps.ts
@@ -29,22 +29,22 @@ export function mapSteps(board: Board, years: Years, gap: Gap | null = null): Ma
   const late = dec.filter(([y]) => Number(y) >= LATE_FROM).reduce((s, [, v]) => s + v, 0);
   const peak = dec.reduce((m, x) => (x[1] > m[1] ? x : m), ["", -1] as [string, number]);
   const nd = years.nacional[years.anios.indexOf("no_declarado")] ?? null;
-  const ndText = nd === null ? "" : ` ${N.format(nd)} people have no declared year.`;
+  const ndText = nd === null ? "" : ` ${N.format(nd)} more have no declared year.`;
   const steps: MapStep[] = [
     {
       n: 1,
       heading: "Where",
-      text: `${a?.nombre ?? ""} leads: ${pct(a?.porcentaje ?? 0)} of its households had someone abroad in 2018, against ${pct(board.nacional.porcentaje)} nationally. The shade is each department's share of households, from published municipalities only.`,
+      text: `${a?.nombre ?? ""} leads: ${pct(a?.porcentaje ?? 0)} of its households had someone who left in 2008 to 2018 and was still abroad in 2018, against ${pct(board.nacional.porcentaje)} nationally. The shade is each department's share of households, from published municipalities only.`,
     },
     {
       n: 2,
       heading: "When they left",
-      text: `Each line runs from a department to the year its emigrants left, weighted by people. Of the ${N.format(total)} still abroad in 2018 with a declared year, ${P1.format((100 * late) / (total || 1))}% left in ${LATE_FROM} to 2018. The census does not record where they went.`,
+      text: `Each line runs from a department to the year its emigrants left, weighted by people. Of the ${N.format(total)} who left in ${dec[0]?.[0] ?? ""} to 2018 and were still abroad, ${P1.format((100 * late) / (total || 1))}% left in ${LATE_FROM} to 2018. The census does not record where they went.`,
     },
     {
       n: 3,
       heading: "The highest shares",
-      text: `${a?.nombre ?? ""} ${pct(a?.porcentaje ?? 0)}, ${b?.nombre ?? ""} ${pct(b?.porcentaje ?? 0)} and ${c?.nombre ?? ""} ${pct(c?.porcentaje ?? 0)} of households had someone abroad in 2018.`,
+      text: `${a?.nombre ?? ""} ${pct(a?.porcentaje ?? 0)}, ${b?.nombre ?? ""} ${pct(b?.porcentaje ?? 0)} and ${c?.nombre ?? ""} ${pct(c?.porcentaje ?? 0)} of households had someone who left in 2008 to 2018 and was still abroad in 2018.`,
     },
     {
       n: 4,
```

## How to work
- Small, targeted edits with the edit tool; never rewrite a whole file. Copy the lines exactly, spaces included.
- Run commands from the current folder; don't `cd`.
- In the diff, a leading `+`, `-` or space is the diff's own mark, not part of the line.

## Rules
- Only edit `site/src/map/steps.ts`, `site/src/map/MapLegend.tsx`, `site/src/map/MapStage.tsx`, `site/src/map/ScrollMap.tsx`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/map-legend.test.tsx tests/map-stage.test.tsx`

Reference ran: `npm --prefix site run check` (206 of 206) and `npm --prefix site run e2e` (32 of 32 run, 1 skipped by design), 2026-12-24.
