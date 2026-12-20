# Brief B-100: the information desk on the page, with its states (exact-code brief, two new files, one edit)

## Goal
Create `site/src/desk/Desk.tsx` and `site/src/desk/desk.css`, and edit `site/src/App.tsx`, exactly as below. The
tests in `site/tests/desk.test.tsx`, `site/tests/app.test.tsx` and `site/tests/desk-css.test.ts` must pass. Do not
edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/App.tsx`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`** or any other file. `DeskTickets` and `deskLine` (in `site/src/desk/DeskTickets.tsx`), `useJsonFile`
  (in `site/src/data/useJsonFile.ts`) and `REPO` (exported by `site/src/map/ScrollMap.tsx`) are written and tested:
  do not open or change them. Never install anything.

## Context
M8, the information desk. The section loads `data/mesa.json` and shows the lead line and the 12 tickets, or 12
ticket outlines while it loads, a message linking the agent results when the file is missing, and one sentence with
a Retry button when it fails. The page puts it after the manifest.

## The edits (new files: every line after `+`; edits: the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/App.tsx b/site/src/App.tsx
index 0cdfd34..2c94966 100644
--- a/site/src/App.tsx
+++ b/site/src/App.tsx
@@ -1,4 +1,5 @@
 import { Departures } from "./board/Departures";
+import { Desk } from "./desk/Desk";
 import { Manifest } from "./manifest/Manifest";
 import { ScrollMap } from "./map/ScrollMap";
 
@@ -8,6 +9,7 @@ export const SECTIONS: readonly { id: string; title: string }[] = [
   { id: "board", title: "Departures" },
   { id: "map", title: "Where and when" },
   { id: "manifest", title: "Who left" },
+  { id: "desk", title: "Ask the study" },
 ];
 
 // The one sentence every section serves (docs/ui-plan.md, approved by Hugo on 2026-12-19).
@@ -35,6 +37,7 @@ export function App() {
         <Departures base={import.meta.env.BASE_URL} />
         <ScrollMap base={import.meta.env.BASE_URL} />
         <Manifest base={import.meta.env.BASE_URL} />
+        <Desk base={import.meta.env.BASE_URL} />
       </main>
       <footer>
         <p>
diff --git a/site/src/desk/Desk.tsx b/site/src/desk/Desk.tsx
new file mode 100644
index 0000000..238699a
--- /dev/null
+++ b/site/src/desk/Desk.tsx
@@ -0,0 +1,53 @@
+// The information desk section (M8, B-100): "Ask the study", with the UI plan's loading, empty and error states.
+import type { Desk as DeskData } from "../data/types";
+import { useJsonFile } from "../data/useJsonFile";
+import { REPO } from "../map/ScrollMap";
+import "./desk.css";
+import { deskLine, DeskTickets } from "./DeskTickets";
+
+export const DESK_PATH = "data/mesa.json";
+// The loading desk keeps the final size: one ticket outline per recorded question.
+export const BLANK_TICKETS = 12;
+export const AGENT_RESULTS = `${REPO}/blob/feat/guatemala-emigration/projects/guatemala-emigration/docs/results-agent.md`;
+
+/** The desk section: the tickets once data/mesa.json loads, ticket outlines while it loads, a message otherwise. */
+export function Desk({ base }: { base: string }) {
+  const { state, retry } = useJsonFile<DeskData>(base, DESK_PATH);
+  return (
+    <section id="desk" className="desk" aria-labelledby="desk-heading">
+      <h2 id="desk-heading">Ask the study</h2>
+      {state.status === "loading" ? (
+        <>
+          <div className="desk-blank" aria-hidden="true">
+            {Array.from({ length: BLANK_TICKETS }, (_, i) => (
+              <div key={i} className="desk-blank-ticket" />
+            ))}
+          </div>
+          <p role="status">Loading the recorded answers</p>
+        </>
+      ) : null}
+      {state.status === "empty" ? (
+        <p className="desk-message">
+          No recorded answer is published in this build. The run and its scores are in{" "}
+          <a href={AGENT_RESULTS}>the agent results</a>.
+        </p>
+      ) : null}
+      {state.status === "error" ? (
+        <div className="desk-message" role="alert">
+          <p>The recorded answers did not load.</p>
+          <button type="button" onClick={retry}>
+            Retry
+          </button>
+        </div>
+      ) : null}
+      {state.status === "ready" ? (
+        <>
+          <p className="desk-lead">
+            {deskLine(state.data)} The full run and its scores are in <a href={AGENT_RESULTS}>the agent results</a>.
+          </p>
+          <DeskTickets desk={state.data} />
+        </>
+      ) : null}
+    </section>
+  );
+}
diff --git a/site/src/desk/desk.css b/site/src/desk/desk.css
new file mode 100644
index 0000000..285bfee
--- /dev/null
+++ b/site/src/desk/desk.css
@@ -0,0 +1,103 @@
+/* The information desk (M8, B-100): tickets as plain cards; the open ticket carries the accent rule. */
+.desk-tickets,
+.desk-blank {
+  list-style: none;
+  margin: 0;
+  padding: 0;
+  display: grid;
+  grid-template-columns: repeat(auto-fill, minmax(min(100%, 20rem), 1fr));
+  gap: var(--space-sm);
+  align-items: start;
+}
+
+.desk-ticket > button {
+  display: grid;
+  gap: var(--space-xs);
+  width: 100%;
+  min-height: var(--space-target-min);
+  padding: var(--space-sm) var(--space-md);
+  text-align: left;
+  font: inherit;
+  color: var(--ink);
+  background: var(--surface);
+  border: 1px solid var(--rule);
+  border-left: 2px solid var(--rule);
+  border-radius: var(--radius-card);
+  cursor: pointer;
+}
+
+.desk-ticket > button:hover {
+  background: var(--state-hover);
+}
+
+.desk-ticket > button[aria-expanded="true"] {
+  border-left-color: var(--accent);
+}
+
+.desk-kind {
+  font-family: var(--font-label-family);
+  font-size: var(--font-label-size);
+  letter-spacing: var(--font-label-letter-spacing);
+  color: var(--ink-muted);
+}
+
+/* An open ticket takes the full row, so its answer reads at the measure, not in a third of the width. */
+.desk-ticket:has(> button[aria-expanded="true"]) {
+  grid-column: 1 / -1;
+}
+
+.desk-answer {
+  padding: var(--space-sm) var(--space-md);
+  border-left: 2px solid var(--accent);
+}
+
+.badge {
+  display: inline-block;
+  padding: 0 var(--space-xs);
+  border: 1px solid var(--ink);
+  border-radius: var(--radius-pill);
+  font-family: var(--font-label-family);
+  font-size: var(--font-label-size);
+}
+
+.desk-badges {
+  font-size: var(--font-small-size);
+  color: var(--ink-muted);
+}
+
+.desk-sources code {
+  font-family: var(--font-data-family);
+  font-size: var(--font-small-size);
+  overflow-wrap: anywhere;
+}
+
+.desk-claims {
+  padding-inline-start: var(--space-md);
+}
+
+.desk-answer > p,
+.desk-claims {
+  max-width: var(--space-measure);
+}
+
+.desk-sources dd {
+  margin-inline-start: 0;
+}
+
+.desk-lead {
+  max-width: var(--space-measure);
+}
+
+.desk-blank-ticket {
+  min-height: calc(2 * var(--space-target-min));
+  border: 1px solid var(--rule);
+  border-radius: var(--radius-card);
+}
+
+/* On phones the tickets lose their inner side padding, so the longest question fits in three lines. */
+@media (max-width: 600px) {
+  .desk-ticket > button,
+  .desk-answer {
+    padding-inline: var(--space-sm);
+  }
+}
```

Reference ran: `npm --prefix site run check` (160 of 160 tests, build) and `npm --prefix site run e2e` (22 of 22, 1 skipped by
design: the phone-only test at 1440 px), 2026-12-20.

## Known pitfalls
- `desk.css` is imported by `Desk.tsx`, not by `App.tsx`.
- The component imports the data type as `Desk as DeskData`, because the component itself is named `Desk`.
- The phone block is the last rule in `desk.css`.
- Copy every line exactly, comments included; keep each file's final newline.

## How to work
- Create the two new files with the file-writing tool; edit `App.tsx` with small targeted edits, never rewriting it.
  Run commands from the current folder; don't `cd`.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only create `site/src/desk/Desk.tsx` and `site/src/desk/desk.css`; only edit `site/src/App.tsx`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/desk.test.tsx tests/app.test.tsx tests/desk-css.test.ts`
