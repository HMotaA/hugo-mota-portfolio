# Brief B-091: load the gap map and show it in the scroll map (exact-code brief, edits to two files)

## Goal
Apply exactly the edits below to `site/src/map/useMapData.ts` and `site/src/map/ScrollMap.tsx`. The tests in
`site/tests/map-data.test.tsx` and `site/tests/scroll-map.test.tsx` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/map/useMapData.ts` and `site/src/map/ScrollMap.tsx`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`** or any other file. `MapStage` takes `gap`, `MapLegend` takes `gap` and exports `gapItems`, `mapSteps`
  takes `gap` as its third argument, and the `Gap` type is in `site/src/data/types.ts`: all written and tested; do
  not open or change them. Never install anything.

## Context
M8, the gap map. The section loads `data/brecha.json` as a fourth file, passes it to the stage, the legend and the
steps, and the figures table gets a third table with the gap counts.

## The edits (the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/map/ScrollMap.tsx b/site/src/map/ScrollMap.tsx
index 9431b4d..9c663cf 100644
--- a/site/src/map/ScrollMap.tsx
+++ b/site/src/map/ScrollMap.tsx
@@ -1,8 +1,9 @@
-// The scroll map section (M8, B-084): a pinned stage whose step follows the paragraph in view, with every state.
+// The scroll map section (M8, B-084; gap map B-091): a pinned stage whose step follows the paragraph in view, with
+// every state.
 import { useEffect, useRef, useState } from "react";
-import type { Board, Years } from "../data/types";
+import type { Board, Gap, Years } from "../data/types";
 import "./map.css";
-import { MapLegend } from "./MapLegend";
+import { gapItems, MapLegend } from "./MapLegend";
 import { MapStage } from "./MapStage";
 import { mapSteps } from "./steps";
 import { useMapData } from "./useMapData";
@@ -19,7 +20,7 @@ export function pickStep(entries: { isIntersecting: boolean; intersectionRatio:
   return seen.reduce((a, b) => (b.intersectionRatio > a.intersectionRatio ? b : a)).step;
 }
 
-function FigureTables({ board, years }: { board: Board; years: Years }) {
+function FigureTables({ board, years, gap }: { board: Board; years: Years; gap: Gap }) {
   return (
     <div className="map-tables">
       <table>
@@ -58,6 +59,23 @@ function FigureTables({ board, years }: { board: Board; years: Years }) {
           ))}
         </tbody>
       </table>
+      <table>
+        <caption>Municipalities by emigration in 2018 against the 2002 prediction ({gap.nivel}% level)</caption>
+        <thead>
+          <tr>
+            <th scope="col">Gap</th>
+            <th scope="col">Municipalities</th>
+          </tr>
+        </thead>
+        <tbody>
+          {gapItems(gap).map((it) => (
+            <tr key={it.label}>
+              <th scope="row">{it.label}</th>
+              <td>{N.format(it.count)}</td>
+            </tr>
+          ))}
+        </tbody>
+      </table>
     </div>
   );
 }
@@ -113,11 +131,17 @@ export function ScrollMap({ base }: { base: string }) {
         <>
           <div className="map-body">
             <div className="map-pin">
-              <MapStage shapes={state.data.shapes} board={state.data.board} years={state.data.years} step={step} />
-              <MapLegend board={state.data.board} step={step} />
+              <MapStage
+                shapes={state.data.shapes}
+                board={state.data.board}
+                years={state.data.years}
+                gap={state.data.gap}
+                step={step}
+              />
+              <MapLegend board={state.data.board} step={step} gap={state.data.gap} />
             </div>
             <ol className="map-steps" ref={steps}>
-              {mapSteps(state.data.board, state.data.years).map((s) => (
+              {mapSteps(state.data.board, state.data.years, state.data.gap).map((s) => (
                 <li key={s.n} data-step={s.n} aria-current={s.n === step ? "step" : undefined}>
                   <h3>{s.heading}</h3>
                   <p>{s.text}</p>
@@ -129,7 +153,7 @@ export function ScrollMap({ base }: { base: string }) {
             {table ? "Hide the figures" : "Show the figures as a table"}
           </button>
           <div id="map-table" hidden={!table}>
-            {table ? <FigureTables board={state.data.board} years={state.data.years} /> : null}
+            {table ? <FigureTables board={state.data.board} years={state.data.years} gap={state.data.gap} /> : null}
           </div>
         </>
       ) : null}
diff --git a/site/src/map/useMapData.ts b/site/src/map/useMapData.ts
index 98c6561..6e8b17c 100644
--- a/site/src/map/useMapData.ts
+++ b/site/src/map/useMapData.ts
@@ -1,12 +1,14 @@
-// Loads the scroll map's three files (M8, B-083): the topology, the board and the year rail, with the UI plan's states.
+// Loads the scroll map's four files (M8, B-083; gap map B-091): the topology, the board, the year rail and the gap
+// map, with the UI plan's states.
 import { useCallback, useEffect, useState } from "react";
-import type { Board, Years } from "../data/types";
+import type { Board, Gap, Years } from "../data/types";
 import { type MapShapes, parseTopology } from "./geometry";
 
 export interface MapData {
   shapes: MapShapes;
   board: Board;
   years: Years;
+  gap: Gap;
 }
 
 export type LoadState =
@@ -15,22 +17,27 @@ export type LoadState =
   | { status: "empty" }
   | { status: "error"; message: string };
 
-export const DATA_PATHS = { topo: "geo/muni2002.topo.json", board: "data/tablero.json", years: "data/anios.json" };
+export const DATA_PATHS = {
+  topo: "geo/muni2002.topo.json",
+  board: "data/tablero.json",
+  years: "data/anios.json",
+  gap: "data/brecha.json",
+};
 const NOT_FOUND = 404;
 
 type Fetcher = (url: string) => Promise<Response>;
 // One function for the life of the page: a new one each render would re-run the effect and fetch again.
 const defaultFetch: Fetcher = (url) => fetch(url);
 
-/** The three files from `base`; null when any is missing (404); throws on any other failure or bad JSON. */
+/** The four files from `base`; null when any is missing (404); throws on any other failure or bad JSON. */
 export async function loadMapData(base: string, fetcher: Fetcher): Promise<MapData | null> {
-  const urls = [DATA_PATHS.topo, DATA_PATHS.board, DATA_PATHS.years].map((p) => `${base}${p}`);
+  const urls = [DATA_PATHS.topo, DATA_PATHS.board, DATA_PATHS.years, DATA_PATHS.gap].map((p) => `${base}${p}`);
   const responses = await Promise.all(urls.map((u) => fetcher(u)));
   if (responses.some((r) => r.status === NOT_FOUND)) return null;
   const bad = responses.find((r) => !r.ok);
   if (bad) throw new Error(`map data request failed with status ${bad.status}`);
-  const [topo, board, years] = (await Promise.all(responses.map((r) => r.json()))) as [unknown, Board, Years];
-  return { shapes: parseTopology(topo), board, years };
+  const [topo, board, years, gap] = (await Promise.all(responses.map((r) => r.json()))) as [unknown, Board, Years, Gap];
+  return { shapes: parseTopology(topo), board, years, gap };
 }
 
 /** The map data's load state and a retry that loads again from the start. */
```

Reference ran: `npm --prefix site run check` (typecheck, lint, 87 of 87 tests, build), 2026-12-19.

## Known pitfalls
- The third table goes after the second `</table>` and before the closing `</div>` of `map-tables`.
- The `MapStage` call is split over several lines exactly as shown.
- Keep each file's final newline.

## How to work
- Small, targeted edits with the edit tool, one per hunk; never rewrite a whole file. Run commands from the current
  folder; don't `cd`. Keep your reasoning short.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only edit `site/src/map/useMapData.ts` and `site/src/map/ScrollMap.tsx`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/map-data.test.tsx tests/scroll-map.test.tsx`
