# Brief B-083: load the scroll map's data with its loading, empty and error states (exact-code brief, one new file)

## Goal
Create `site/src/map/useMapData.ts` with exactly the code below. The tests in `site/tests/map-data.test.tsx` must
pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/tests/map-data.test.tsx`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `site/public/`, `site/design/`** or any other file. The
  hook imports the types `Board` and `Years` from `site/src/data/types.ts`, and `MapShapes` and `parseTopology` from
  `site/src/map/geometry.ts` (both already written and tested); do not open or change them. Never install anything.

## Context
M8, the scroll map. The hook loads the topology, the board and the year rail and reports one of four states, as the
UI plan's state table needs: loading, ready, empty (a file is missing, so the page links to the data table instead of
a blank map) and error (with a Retry). The default fetch is one function for the life of the page; an inline default
would be new on every render, re-run the effect and fetch in a loop.

## The new file (copy exactly; the lines after each `+`)
```diff
diff --git a/site/src/map/useMapData.ts b/site/src/map/useMapData.ts
new file mode 100644
index 0000000..98c6561
--- /dev/null
+++ b/site/src/map/useMapData.ts
@@ -0,0 +1,59 @@
+// Loads the scroll map's three files (M8, B-083): the topology, the board and the year rail, with the UI plan's states.
+import { useCallback, useEffect, useState } from "react";
+import type { Board, Years } from "../data/types";
+import { type MapShapes, parseTopology } from "./geometry";
+
+export interface MapData {
+  shapes: MapShapes;
+  board: Board;
+  years: Years;
+}
+
+export type LoadState =
+  | { status: "loading" }
+  | { status: "ready"; data: MapData }
+  | { status: "empty" }
+  | { status: "error"; message: string };
+
+export const DATA_PATHS = { topo: "geo/muni2002.topo.json", board: "data/tablero.json", years: "data/anios.json" };
+const NOT_FOUND = 404;
+
+type Fetcher = (url: string) => Promise<Response>;
+// One function for the life of the page: a new one each render would re-run the effect and fetch again.
+const defaultFetch: Fetcher = (url) => fetch(url);
+
+/** The three files from `base`; null when any is missing (404); throws on any other failure or bad JSON. */
+export async function loadMapData(base: string, fetcher: Fetcher): Promise<MapData | null> {
+  const urls = [DATA_PATHS.topo, DATA_PATHS.board, DATA_PATHS.years].map((p) => `${base}${p}`);
+  const responses = await Promise.all(urls.map((u) => fetcher(u)));
+  if (responses.some((r) => r.status === NOT_FOUND)) return null;
+  const bad = responses.find((r) => !r.ok);
+  if (bad) throw new Error(`map data request failed with status ${bad.status}`);
+  const [topo, board, years] = (await Promise.all(responses.map((r) => r.json()))) as [unknown, Board, Years];
+  return { shapes: parseTopology(topo), board, years };
+}
+
+/** The map data's load state and a retry that loads again from the start. */
+export function useMapData(base: string, fetcher: Fetcher = defaultFetch): { state: LoadState; retry: () => void } {
+  const [state, setState] = useState<LoadState>({ status: "loading" });
+  const [attempt, setAttempt] = useState(0);
+  useEffect(() => {
+    let live = true;
+    loadMapData(base, fetcher).then(
+      (data) => {
+        if (live) setState(data ? { status: "ready", data } : { status: "empty" });
+      },
+      (e: unknown) => {
+        if (live) setState({ status: "error", message: e instanceof Error ? e.message : String(e) });
+      },
+    );
+    return () => {
+      live = false;
+    };
+  }, [base, fetcher, attempt]);
+  const retry = useCallback(() => {
+    setState({ status: "loading" });
+    setAttempt((a) => a + 1);
+  }, []);
+  return { state, retry };
+}
```

Reference ran: `npm --prefix site run check` (typecheck, lint, 67 of 67 tests, build), 2026-12-19.

## Known pitfalls
- Keep `defaultFetch` at module level, and keep the `live` flag: tests cover both.
- No `setState` call directly in the effect body: lint fails it. The loading state on retry is set in `retry`.
- The file ends with exactly one newline.

## How to work
- Create the file with the write tool. Run commands from the current folder; don't `cd`. Keep your reasoning short.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only create `site/src/map/useMapData.ts`; no other file, inside or outside the repo.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/map-data.test.tsx`
