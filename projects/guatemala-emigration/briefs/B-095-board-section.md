# Brief B-095: the departures board on the page, with its states (exact-code brief, two new files, two edits)

## Goal
Create `site/src/board/Departures.tsx` and `site/src/board/board.css`, and edit `site/src/App.tsx` and
`site/src/styles.css`, exactly as below. The tests in `site/tests/departures.test.tsx`, `site/tests/app.test.tsx` and
`site/tests/board-css.test.ts` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/App.tsx` and `site/src/styles.css`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`** or any other file. `DepartureBoard` and `nationalLine` (in `site/src/board/DepartureBoard.tsx`),
  `useJsonFile` (in `site/src/data/useJsonFile.ts`), and `ECOLOGICAL` and `REPO` (exported by
  `site/src/map/ScrollMap.tsx`) are written and tested: do not open or change them. Never install anything.

## Context
M8, the first screen. The board section loads `data/tablero.json` and shows the board, or a blank board while it
loads, a message with a link when the file is missing, and one sentence with a Retry button when it fails. The page
puts the board before the scroll map and states the storyline under the title.

## The edits (new files: every line after `+`; edits: the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/App.tsx b/site/src/App.tsx
index 81e670d..30a9b13 100644
--- a/site/src/App.tsx
+++ b/site/src/App.tsx
@@ -1,14 +1,24 @@
+import { Departures } from "./board/Departures";
 import { ScrollMap } from "./map/ScrollMap";
 
 // The page shell. Sections (board, scroll map, manifest, information desk, findings, limits and method) are added one
-// brief at a time, in the order of docs/ui-plan.md; the board will come before the map.
-export const SECTIONS: readonly { id: string; title: string }[] = [{ id: "map", title: "Where and when" }];
+// brief at a time, in the order of docs/ui-plan.md.
+export const SECTIONS: readonly { id: string; title: string }[] = [
+  { id: "board", title: "Departures" },
+  { id: "map", title: "Where and when" },
+];
+
+// The one sentence every section serves (docs/ui-plan.md, approved by Hugo on 2026-12-19).
+export const STORYLINE =
+  "Emigration leaves Guatemala from a few places, and nothing in the 2002 census predicted where people left in " +
+  "2008 to 2018 detectably better than where they had already been leaving.";
 
 export function App() {
   return (
     <>
       <header>
         <h1>Guatemala emigration, 2008 to 2018</h1>
+        <p className="lede">{STORYLINE}</p>
       </header>
       <main>
         <nav aria-label="Sections">
@@ -20,6 +30,7 @@ export function App() {
             ))}
           </ol>
         </nav>
+        <Departures base={import.meta.env.BASE_URL} />
         <ScrollMap base={import.meta.env.BASE_URL} />
       </main>
       <footer>
diff --git a/site/src/board/Departures.tsx b/site/src/board/Departures.tsx
new file mode 100644
index 0000000..efb15c9
--- /dev/null
+++ b/site/src/board/Departures.tsx
@@ -0,0 +1,53 @@
+// The departures board section (M8, B-095): the first screen, with the UI plan's loading, empty and error states.
+import type { Board } from "../data/types";
+import { useJsonFile } from "../data/useJsonFile";
+import { ECOLOGICAL, REPO } from "../map/ScrollMap";
+import "./board.css";
+import { DepartureBoard, nationalLine } from "./DepartureBoard";
+
+export const BOARD_PATH = "data/tablero.json";
+// The loading board keeps the final size: one blank row per department.
+export const BLANK_ROWS = 22;
+
+/** The board section: the table once `data/tablero.json` loads, a blank board while it loads, a message otherwise. */
+export function Departures({ base }: { base: string }) {
+  const { state, retry } = useJsonFile<Board>(base, BOARD_PATH);
+  return (
+    <section id="board" className="departures" aria-labelledby="board-heading">
+      <h2 id="board-heading">Departures</h2>
+      {state.status === "loading" ? (
+        <>
+          <div className="board-blank" aria-hidden="true">
+            {Array.from({ length: BLANK_ROWS }, (_, i) => (
+              <div key={i} className="board-blank-row" />
+            ))}
+          </div>
+          <p role="status">Loading departures</p>
+        </>
+      ) : null}
+      {state.status === "empty" ? (
+        <div className="board-blank board-empty">
+          <p>No departures loaded.</p>
+          <p>
+            The tables behind the board are in the <a href={REPO}>project repository</a>.
+          </p>
+        </div>
+      ) : null}
+      {state.status === "error" ? (
+        <div className="board-message" role="alert">
+          <p>The board data did not load.</p>
+          <button type="button" onClick={retry}>
+            Retry
+          </button>
+        </div>
+      ) : null}
+      {state.status === "ready" ? (
+        <>
+          <DepartureBoard board={state.data} />
+          <p className="board-national">{nationalLine(state.data)}</p>
+        </>
+      ) : null}
+      <p className="ecological">{ECOLOGICAL}</p>
+    </section>
+  );
+}
diff --git a/site/src/board/board.css b/site/src/board/board.css
new file mode 100644
index 0000000..964a2bc
--- /dev/null
+++ b/site/src/board/board.css
@@ -0,0 +1,107 @@
+/* The departures board (M8, B-095): off-white letters on near-black, like a flap board, from the tokens only. */
+.board,
+.board-blank {
+  width: 100%;
+  background: var(--ink);
+  color: var(--surface);
+  border-radius: var(--radius-card);
+  font-family: var(--font-data-family);
+  font-size: var(--font-lede-size);
+}
+
+.board {
+  border-collapse: collapse;
+}
+
+/* The caption sits outside the dark panel, on the page. */
+.board caption {
+  color: var(--ink);
+  font-family: var(--font-heading-family);
+  text-align: left;
+  padding-block-end: var(--space-sm);
+}
+
+.board th,
+.board td {
+  padding: var(--space-xs) var(--space-sm);
+  text-align: left;
+  font-weight: var(--font-data-weight);
+}
+
+.board td {
+  font-variant-numeric: tabular-nums;
+}
+
+/* The share and the count line up on their last digit. */
+.board td:nth-child(2),
+.board td:nth-child(3),
+.board thead th:nth-child(2),
+.board thead th:nth-child(3) {
+  text-align: right;
+}
+
+.board thead th {
+  font-family: var(--font-label-family);
+  font-size: var(--font-label-size);
+  letter-spacing: var(--font-label-letter-spacing);
+  border-bottom: 1px solid var(--ink-muted);
+}
+
+.board tbody tr + tr > * {
+  border-top: 1px solid var(--ink-muted);
+}
+
+/* Each row flips down once into place, the row above first (the delay is set per row). */
+.board-row {
+  animation: board-flip var(--motion-enter-duration) var(--motion-enter-easing) both;
+}
+
+@keyframes board-flip {
+  from {
+    transform: rotateX(90deg);
+    opacity: 0;
+  }
+
+  to {
+    transform: none;
+    opacity: 1;
+  }
+}
+
+.board-blank {
+  display: grid;
+  gap: var(--space-xs);
+  padding: var(--space-sm);
+  box-sizing: border-box;
+}
+
+.board-blank-row {
+  min-height: var(--space-lg);
+  border-bottom: 1px solid var(--ink-muted);
+}
+
+.board-empty a {
+  color: var(--surface);
+}
+
+.board-national {
+  max-width: var(--space-measure);
+}
+
+@media (prefers-reduced-motion: reduce) {
+  .board-row {
+    animation: none;
+  }
+}
+
+/* On phones the board keeps department, share and status; the counts stay in the map's figures table. */
+@media (max-width: 600px) {
+  .board-count {
+    display: none;
+  }
+
+  .board,
+  .board-blank {
+    font-size: var(--font-body-size);
+  }
+}
diff --git a/site/src/styles.css b/site/src/styles.css
index e40c6bc..5da4338 100644
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -37,3 +37,11 @@ a {
   outline: var(--space-focus-ring-width) solid var(--focus);
   outline-offset: var(--space-focus-ring-offset);
 }
+
+.lede {
+  font-family: var(--font-lede-family);
+  font-size: var(--font-lede-size);
+  line-height: var(--font-lede-line-height);
+  font-weight: var(--font-lede-weight);
+  max-width: var(--space-measure);
+}
```

Reference ran: `npm --prefix site run check` (120 of 120 tests, build) and `npm --prefix site run e2e` (18 of 18),
2026-12-20.

## Known pitfalls
- `board.css` is imported by `Departures.tsx`, not by `App.tsx`.
- The `.lede` rule goes at the end of `styles.css`, after a blank line.
- Copy every line exactly, comments included; keep each file's final newline.

## How to work
- Create the two new files with the file-writing tool; make the edits to `App.tsx` and `styles.css` with small
  targeted edits, never rewriting those files. Run commands from the current folder; don't `cd`.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only create `site/src/board/Departures.tsx` and `site/src/board/board.css`; only edit `site/src/App.tsx` and
  `site/src/styles.css`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/departures.test.tsx tests/app.test.tsx tests/board-css.test.ts`
