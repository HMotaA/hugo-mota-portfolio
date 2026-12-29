# Brief B-132: wording left over from the old claims (exact-code brief, edits to 6 files)

## Goal
Edit `site/src/map/steps.ts`, `site/src/map/MapLegend.tsx`, `site/src/map/ScrollMap.tsx`, `site/src/manifest/ManifestTable.tsx`, `site/src/limits/Limits.tsx`, `site/src/desk/DeskTickets.tsx` exactly as below. The tests must pass:
`site/tests/map-legend.test.tsx`, `site/tests/scroll-map.test.tsx`, `site/tests/manifest-table.test.tsx`, `site/tests/limits.test.tsx`, `site/tests/desk.test.tsx`, `site/tests/desk-tickets.test.tsx`. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/map/steps.ts`
- `site/src/map/MapLegend.tsx`
- `site/src/map/ScrollMap.tsx`
- `site/src/manifest/ManifestTable.tsx`
- `site/src/limits/Limits.tsx`
- `site/src/desk/DeskTickets.tsx`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `results/`, `site/public/`** or any other file.
  Never install anything.

## Context
The same review found wording left over from the old claims: a gap that covers 2008 to 2018 described as emigration
in 2018, hidden municipalities described as having too few households when most have too few emigrants, and a caption
saying emigrants gave no year. This brief corrects them. The lengths matter: at 375 px a longer sentence covers the
map legend.

## The edits (the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/desk/DeskTickets.tsx b/site/src/desk/DeskTickets.tsx
index 071bdd8..8c32584 100644
--- a/site/src/desk/DeskTickets.tsx
+++ b/site/src/desk/DeskTickets.tsx
@@ -30,7 +30,7 @@ export const BAR_WORDS: Record<string, string> = {
   trap_recall: "refusing what it must refuse",
   refusal_precision: "answering what it can answer",
   suppressed: "no hidden counts",
-  wording_violations: "no wording violations",
+  wording_violations: "following the wording rules",
   schema_valid: "a valid answer format every time",
 };
 
diff --git a/site/src/limits/Limits.tsx b/site/src/limits/Limits.tsx
index ea5866b..354bd63 100644
--- a/site/src/limits/Limits.tsx
+++ b/site/src/limits/Limits.tsx
@@ -40,8 +40,8 @@ export function Limits() {
       </ul>
       <h3>How it was built</h3>
       <p className="limits-lead">
-        The rules for each test were committed before its results were read; later changes are dated amendments, and
-        results computed afterwards are labelled as such.
+        The rules for each test were committed before its results were read, with the exceptions disclosed in the
+        documents below; later changes are dated amendments, and results computed afterwards are labelled as such.
       </p>
       <ul className="limits-method">
         {METHOD.map((m) => (
diff --git a/site/src/manifest/ManifestTable.tsx b/site/src/manifest/ManifestTable.tsx
index d970a00..50d0f66 100644
--- a/site/src/manifest/ManifestTable.tsx
+++ b/site/src/manifest/ManifestTable.tsx
@@ -50,8 +50,8 @@ export function ManifestTable({ manifest }: { manifest: Manifest }) {
   return (
     <table className="manifest">
       <caption>
-        Who left in 2008 to 2018 and was still abroad in 2018, or gave no year, by sex and age at leaving (
-        {manifest.departamentos} development departments; the 4 test departments are left out)
+        People who left in 2008 to 2018 and were still abroad, plus those with no declared year, by sex and age at
+        leaving ({manifest.departamentos} development departments; the 4 test departments are left out)
       </caption>
       <thead>
         <tr>
diff --git a/site/src/map/MapLegend.tsx b/site/src/map/MapLegend.tsx
index 8c23677..8cfaf84 100644
--- a/site/src/map/MapLegend.tsx
+++ b/site/src/map/MapLegend.tsx
@@ -32,7 +32,7 @@ export function gapItems(gap: Gap): { label: string; fill: string; count: number
     { label: "More than predicted", fill: GAP_FILL.more, count: gap.conteos.more },
     { label: "Less than predicted", fill: GAP_FILL.less, count: gap.conteos.less },
     { label: "No clear gap", fill: GAP_FILL.none, count: gap.conteos.none },
-    { label: "Too few households to publish", fill: HATCH, count: gap.conteos.hidden },
+    { label: "Too few to publish", fill: HATCH, count: gap.conteos.hidden },
   ];
 }
 
@@ -41,7 +41,7 @@ export function MapLegend({ board, step, gap = null }: Props) {
     return (
       <div className="map-legend">
         <p className="map-legend-title">
-          Municipalities, emigration in 2018 against the 2002 prediction ({gap.nivel}% level)
+          Municipalities, 2008–2018 emigration against the 2002 prediction ({gap.nivel}% level)
         </p>
         <ul className="map-legend-gap">
           {gapItems(gap).map((it) => (
diff --git a/site/src/map/ScrollMap.tsx b/site/src/map/ScrollMap.tsx
index 65b76a2..33c2b71 100644
--- a/site/src/map/ScrollMap.tsx
+++ b/site/src/map/ScrollMap.tsx
@@ -65,7 +65,7 @@ function FigureTables({ board, years, gap }: { board: Board; years: Years; gap:
         </tbody>
       </table>
       <table>
-        <caption>Municipalities by emigration in 2018 against the 2002 prediction ({gap.nivel}% level)</caption>
+        <caption>Municipalities by 2008–2018 emigration against the 2002 prediction ({gap.nivel}% level)</caption>
         <thead>
           <tr>
             <th scope="col">Gap</th>
diff --git a/site/src/map/steps.ts b/site/src/map/steps.ts
index 0e3ef25..d5058e7 100644
--- a/site/src/map/steps.ts
+++ b/site/src/map/steps.ts
@@ -60,7 +60,7 @@ export function mapSteps(board: Board, years: Years, gap: Gap | null = null): Ma
     {
       n: 5,
       heading: "More or less than predicted",
-      text: `Against what each municipality's 2002 conditions predicted, ${N.format(k.more)} had more emigration in 2018 and ${N.format(k.less)} had less, at the ${gap.nivel}% level; ${N.format(k.none)} show no clear gap. ${N.format(k.hidden)} are hatched: too few households to publish. The ${N.format(test)} municipalities of the four test departments were opened earlier in the study, so they are not a fresh test.`,
+      text: `Against what each municipality's 2002 conditions predicted, ${N.format(k.more)} had more emigration in 2008 to 2018 and ${N.format(k.less)} had less, at the ${gap.nivel}% level; ${N.format(k.none)} show no clear gap. ${N.format(k.hidden)} are hatched: too few to publish. The ${N.format(test)} municipalities of the four test departments were opened earlier in the study, so they are not a fresh test.`,
     },
   ];
 }
```

## How to work
- Small, targeted edits with the edit tool; never rewrite a whole file. Copy the lines exactly, spaces included.
- Run commands from the current folder; don't `cd`.
- In the diff, a leading `+`, `-` or space is the diff's own mark, not part of the line.

## Rules
- Only edit `site/src/map/steps.ts`, `site/src/map/MapLegend.tsx`, `site/src/map/ScrollMap.tsx`, `site/src/manifest/ManifestTable.tsx`, `site/src/limits/Limits.tsx`, `site/src/desk/DeskTickets.tsx`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/map-legend.test.tsx tests/scroll-map.test.tsx tests/manifest-table.test.tsx tests/limits.test.tsx tests/desk.test.tsx tests/desk-tickets.test.tsx`

Reference ran: `npm --prefix site run check` (206 of 206) and `npm --prefix site run e2e` (32 of 32 run, 1 skipped by design), 2026-12-24.
