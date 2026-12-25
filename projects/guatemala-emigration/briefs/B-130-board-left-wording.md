# Brief B-130: board, manifest and limits say who the figures count; footer credits (exact-code brief, edits to 4 files)

## Goal
Edit `site/src/board/DepartureBoard.tsx`, `site/src/manifest/ManifestTable.tsx`, `site/src/limits/Limits.tsx`, `site/src/App.tsx` exactly as below. The tests must pass:
`site/tests/board.test.tsx`, `site/tests/manifest.test.tsx`, `site/tests/manifest-table.test.tsx`, `site/tests/limits.test.tsx`, `site/tests/app.test.tsx`. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/board/DepartureBoard.tsx`
- `site/src/manifest/ManifestTable.tsx`
- `site/src/limits/Limits.tsx`
- `site/src/App.tsx`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `results/`, `site/public/`** or any other file.
  Never install anything.

## Context
The same wording correction as the last brief, on the departure board, the manifest and the limits list. The footer 
gains the data sources and the credit the boundary file's licence asks for.

## The edits (the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/App.tsx b/site/src/App.tsx
index c550593..2a3b6bb 100644
--- a/site/src/App.tsx
+++ b/site/src/App.tsx
@@ -21,6 +21,9 @@ export const STORYLINE =
   "Emigration leaves Guatemala from a few places, and nothing in the 2002 census predicted where people left in " +
   "2008 to 2018 detectably better than where they had already been leaving.";
 
+// The boundary file's licence asks for this credit (data/geo/LICENSES.md).
+export const BOUNDARY_LICENCE = "https://creativecommons.org/licenses/by/3.0/igo/";
+
 export function App() {
   return (
     <>
@@ -50,6 +53,11 @@ export function App() {
       </main>
       <footer>
         <p>By Hugo Mota, Senior Product Manager.</p>
+        <p>
+          Sources: INE Guatemala, 2002 and 2018 censuses. Municipal boundaries: geoBoundaries (Runfola et al. 2020),
+          from CONRED and OCHA, <a href={BOUNDARY_LICENCE}>CC BY 3.0 IGO</a>; dissolved to 2002 municipalities and to
+          departments by this study.
+        </p>
         <nav aria-label="Breadcrumb">
           <ol>
             <li>
diff --git a/site/src/board/DepartureBoard.tsx b/site/src/board/DepartureBoard.tsx
index c5c6100..b6c021c 100644
--- a/site/src/board/DepartureBoard.tsx
+++ b/site/src/board/DepartureBoard.tsx
@@ -29,17 +29,17 @@ export function nationalLine(board: Board): string {
   );
 }
 
-/** The board as a table: department, share, households with someone abroad and status, one row per department. */
+/** The board as a table: department, share, households with someone who left and status, one row per department. */
 export function DepartureBoard({ board }: { board: Board }) {
   return (
     <table className="board">
-      <caption>Departures: households with someone abroad in 2018, by department</caption>
+      <caption>Departures: households with someone who left in 2008 to 2018 and was still abroad, by department</caption>
       <thead>
         <tr>
           <th scope="col">Department</th>
           <th scope="col">Households (%)</th>
           <th scope="col" className="board-count">
-            With someone abroad in 2018
+            With someone who left
           </th>
           <th scope="col">Status</th>
         </tr>
diff --git a/site/src/limits/Limits.tsx b/site/src/limits/Limits.tsx
index 8981b11..ea5866b 100644
--- a/site/src/limits/Limits.tsx
+++ b/site/src/limits/Limits.tsx
@@ -7,8 +7,8 @@ export const PROJECT = DOCS.slice(0, -"/docs".length);
 export const LIMITS: readonly string[] = [
   "It describes municipal patterns, not facts about any person or household.",
   "It shows associations, not causes: no design here isolates what made people leave.",
-  "It counts households that still had someone at home in 2018. Households that left whole are not counted, so every share of households with someone abroad is a lower bound.",
-  "Small places are hidden: a municipal figure needs at least 1,000 households and 10 with someone abroad.",
+  "It counts households that still had someone at home in 2018. Households that left whole are not counted, so every share of households with someone who left is a lower bound.",
+  "Small places are hidden: a municipal figure needs at least 1,000 households and 10 with someone who left.",
   "The models were fitted on 18 development departments; 4 test departments were kept apart, but they were opened before this work, so they are not a clean holdout for anything shown here.",
   "Reading errors in the scanned 2002 report were simulated 200 times and none changed a model input; the simulation does not cover the department totals, the earlier-emigration table or readings not on record.",
 ];
@@ -16,8 +16,8 @@ export const LIMITS: readonly string[] = [
 export const METHOD: readonly { path: string; text: string }[] = [
   { path: "docs/data-decisions.md", text: "Every data decision, with the number behind it" },
   { path: "docs/results-part2.md", text: "What holds: the 2002 conditions and their checks" },
-  { path: "docs/results-part3-municipios.md", text: "The two kinds of municipality" },
-  { path: "docs/results-part3-households.md", text: "Household types and the share with someone abroad" },
+  { path: "docs/results-part3-municipios.md", text: "Why the municipalities fall into no stable types" },
+  { path: "docs/results-part3-households.md", text: "Household types and the share with someone who left" },
   { path: "docs/results-prediction.md", text: "Predicting where people left, against the baseline" },
   { path: "docs/results-part4.md", text: "Who left, year by year" },
   { path: "docs/results-extraction.md", text: "Rebuilding the 2002 census from its scans" },
diff --git a/site/src/manifest/ManifestTable.tsx b/site/src/manifest/ManifestTable.tsx
index dc08ab4..d970a00 100644
--- a/site/src/manifest/ManifestTable.tsx
+++ b/site/src/manifest/ManifestTable.tsx
@@ -31,7 +31,7 @@ export function largestGroupLine(m: Manifest): string {
   const total = m.grupos.reduce((s, g) => s + declared(g), 0);
   return (
     `${groupLabel(top)} are the largest group: ${N.format(declared(top))} of the ${N.format(total)} people ` +
-    `still abroad in 2018 with a declared year of leaving, in the ${m.departamentos} departments shown.`
+    `who left in 2008 to 2018 and were still abroad in 2018, in the ${m.departamentos} departments shown.`
   );
 }
 
@@ -50,8 +50,8 @@ export function ManifestTable({ manifest }: { manifest: Manifest }) {
   return (
     <table className="manifest">
       <caption>
-        Who left: people still abroad in 2018, by sex and age at leaving ({manifest.departamentos} development
-        departments; the 4 test departments are left out)
+        Who left in 2008 to 2018 and was still abroad in 2018, or gave no year, by sex and age at leaving (
+        {manifest.departamentos} development departments; the 4 test departments are left out)
       </caption>
       <thead>
         <tr>
```

## How to work
- Small, targeted edits with the edit tool; never rewrite a whole file. Copy the lines exactly, spaces included.
- Run commands from the current folder; don't `cd`.
- In the diff, a leading `+`, `-` or space is the diff's own mark, not part of the line.

## Rules
- Only edit `site/src/board/DepartureBoard.tsx`, `site/src/manifest/ManifestTable.tsx`, `site/src/limits/Limits.tsx`, `site/src/App.tsx`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/board.test.tsx tests/manifest.test.tsx tests/manifest-table.test.tsx tests/limits.test.tsx tests/app.test.tsx`

Reference ran: `npm --prefix site run check` (206 of 206) and `npm --prefix site run e2e` (32 of 32 run, 1 skipped by design), 2026-12-24.
