# Brief B-098: the manifest on the page, with its states (exact-code brief, two new files, one edit)

## Goal
Create `site/src/manifest/Manifest.tsx` and `site/src/manifest/manifest.css`, and edit `site/src/App.tsx`, exactly
as below. The tests in `site/tests/manifest.test.tsx`, `site/tests/app.test.tsx` and `site/tests/manifest-css.test.ts`
must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/App.tsx`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`** or any other file. `ManifestTable`, `SizeWarning` and `largestGroupLine` (in
  `site/src/manifest/ManifestTable.tsx`), `useJsonFile` (in `site/src/data/useJsonFile.ts`), and `ECOLOGICAL` and
  `REPO` (exported by `site/src/map/ScrollMap.tsx`) are written and tested: do not open or change them. Never install
  anything.

## Context
M8, the manifest. The section loads `data/manifiesto.json` and shows the largest-group sentence, the manifest and
the household-size warning, or ten blank rows while it loads, a message with a link to the suppression code when the
file is missing, and one sentence with a Retry button when it fails. The page puts it after the scroll map.

## The edits (new files: every line after `+`; edits: the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/App.tsx b/site/src/App.tsx
index 30a9b13..0cdfd34 100644
--- a/site/src/App.tsx
+++ b/site/src/App.tsx
@@ -1,4 +1,5 @@
 import { Departures } from "./board/Departures";
+import { Manifest } from "./manifest/Manifest";
 import { ScrollMap } from "./map/ScrollMap";
 
 // The page shell. Sections (board, scroll map, manifest, information desk, findings, limits and method) are added one
@@ -6,6 +7,7 @@ import { ScrollMap } from "./map/ScrollMap";
 export const SECTIONS: readonly { id: string; title: string }[] = [
   { id: "board", title: "Departures" },
   { id: "map", title: "Where and when" },
+  { id: "manifest", title: "Who left" },
 ];
 
 // The one sentence every section serves (docs/ui-plan.md, approved by Hugo on 2026-12-19).
@@ -32,6 +34,7 @@ export function App() {
         </nav>
         <Departures base={import.meta.env.BASE_URL} />
         <ScrollMap base={import.meta.env.BASE_URL} />
+        <Manifest base={import.meta.env.BASE_URL} />
       </main>
       <footer>
         <p>
diff --git a/site/src/manifest/Manifest.tsx b/site/src/manifest/Manifest.tsx
new file mode 100644
index 0000000..1ee94c5
--- /dev/null
+++ b/site/src/manifest/Manifest.tsx
@@ -0,0 +1,53 @@
+// The manifest section (M8, B-098): who left, by group, with the UI plan's loading, empty and error states.
+import type { Manifest as ManifestData } from "../data/types";
+import { useJsonFile } from "../data/useJsonFile";
+import { ECOLOGICAL, REPO } from "../map/ScrollMap";
+import "./manifest.css";
+import { largestGroupLine, ManifestTable, SizeWarning } from "./ManifestTable";
+
+export const MANIFEST_PATH = "data/manifiesto.json";
+// The loading manifest keeps the final height: one blank row per group.
+export const BLANK_ROWS = 10;
+export const SUPPRESSION_RULE = `${REPO}/blob/feat/guatemala-emigration/projects/guatemala-emigration/src/suppress.py`;
+
+/** The manifest section: the groups and the size warning once loaded, blank rows while loading, a message otherwise. */
+export function Manifest({ base }: { base: string }) {
+  const { state, retry } = useJsonFile<ManifestData>(base, MANIFEST_PATH);
+  return (
+    <section id="manifest" className="manifest-section" aria-labelledby="manifest-heading">
+      <h2 id="manifest-heading">Who left</h2>
+      {state.status === "loading" ? (
+        <>
+          <div className="manifest-blank" aria-hidden="true">
+            {Array.from({ length: BLANK_ROWS }, (_, i) => (
+              <div key={i} className="manifest-blank-row" />
+            ))}
+          </div>
+          <p role="status">Loading the manifest</p>
+        </>
+      ) : null}
+      {state.status === "empty" ? (
+        <p className="manifest-message">
+          No group meets the publication rule, so the manifest is empty. The rule is in{" "}
+          <a href={SUPPRESSION_RULE}>the suppression code</a>.
+        </p>
+      ) : null}
+      {state.status === "error" ? (
+        <div className="manifest-message" role="alert">
+          <p>The manifest did not load.</p>
+          <button type="button" onClick={retry}>
+            Retry
+          </button>
+        </div>
+      ) : null}
+      {state.status === "ready" ? (
+        <>
+          <p className="manifest-lead">{largestGroupLine(state.data)}</p>
+          <ManifestTable manifest={state.data} />
+          <SizeWarning rows={state.data.tamano} />
+        </>
+      ) : null}
+      <p className="ecological">{ECOLOGICAL}</p>
+    </section>
+  );
+}
diff --git a/site/src/manifest/manifest.css b/site/src/manifest/manifest.css
new file mode 100644
index 0000000..3cb825f
--- /dev/null
+++ b/site/src/manifest/manifest.css
@@ -0,0 +1,119 @@
+/* The manifest (M8, B-098): a ruled list of groups; the row the reader is on is lit with the accent rule. */
+.manifest,
+.size-warning table {
+  width: 100%;
+  border-collapse: collapse;
+  font-variant-numeric: tabular-nums;
+}
+
+.manifest caption,
+.size-warning caption {
+  text-align: left;
+  padding-block-end: var(--space-sm);
+}
+
+.manifest th,
+.manifest td,
+.size-warning th,
+.size-warning td {
+  padding: var(--space-xs) var(--space-sm);
+  text-align: left;
+  border-bottom: 1px solid var(--rule);
+}
+
+.manifest td {
+  text-align: right;
+  font-family: var(--font-data-family);
+}
+
+.manifest thead th:not(:first-child) {
+  text-align: right;
+}
+
+/* The lit row: a 2 px accent rule on its left edge, never an accent fill or accent text. */
+.manifest-row > th {
+  border-left: 2px solid transparent;
+}
+
+.manifest-row:hover > th,
+.manifest-row:focus-within > th {
+  border-left-color: var(--accent);
+}
+
+/* On load the rows light one after another, once. */
+.manifest-row > th {
+  animation: manifest-board var(--motion-enter-duration) var(--motion-enter-easing) both;
+}
+
+.manifest-row:nth-child(2) > th {
+  animation-delay: 80ms;
+}
+
+.manifest-row:nth-child(3) > th {
+  animation-delay: 160ms;
+}
+
+.manifest-row:nth-child(4) > th {
+  animation-delay: 240ms;
+}
+
+.manifest-row:nth-child(n + 5) > th {
+  animation-delay: 320ms;
+}
+
+@keyframes manifest-board {
+  from {
+    border-left-color: var(--accent);
+  }
+
+  to {
+    border-left-color: transparent;
+  }
+}
+
+.manifest-lead,
+.size-warning p {
+  max-width: var(--space-measure);
+}
+
+.size-warning {
+  margin-block-start: var(--space-xl);
+  padding-inline-start: var(--space-md);
+  border-left: 2px solid var(--warning);
+}
+
+.manifest-blank {
+  display: grid;
+  gap: var(--space-xs);
+}
+
+.manifest-blank-row {
+  min-height: var(--space-lg);
+  border-bottom: 1px solid var(--rule);
+}
+
+@media (prefers-reduced-motion: reduce) {
+  .manifest-row > th {
+    animation: none;
+  }
+}
+
+/* On phones the label wraps and the cells tighten, so four columns fit in 375 px. */
+@media (max-width: 600px) {
+  .manifest th,
+  .manifest td,
+  .size-warning th,
+  .size-warning td {
+    padding: var(--space-xs);
+  }
+
+  .manifest,
+  .size-warning table {
+    font-size: var(--font-small-size);
+  }
+
+  /* The label column takes half the width, so the longest label wraps to two lines, not three. */
+  .manifest tbody th {
+    width: 50%;
+  }
+}
```

Reference ran: `npm --prefix site run check` (139 of 139 tests, build) and `npm --prefix site run e2e` (20 of 20),
2026-12-20.

## Known pitfalls
- `manifest.css` is imported by `Manifest.tsx`, not by `App.tsx`.
- The component imports the data type as `Manifest as ManifestData`, because the component itself is named `Manifest`.
- The phone block is the last rule in `manifest.css`.
- Copy every line exactly, comments included; keep each file's final newline.

## How to work
- Create the two new files with the file-writing tool; edit `App.tsx` with small targeted edits, never rewriting it.
  Run commands from the current folder; don't `cd`.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only create `site/src/manifest/Manifest.tsx` and `site/src/manifest/manifest.css`; only edit `site/src/App.tsx`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/manifest.test.tsx tests/app.test.tsx tests/manifest-css.test.ts`
