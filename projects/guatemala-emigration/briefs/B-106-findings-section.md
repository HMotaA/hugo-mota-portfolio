# Brief B-106: the short findings on the page, with their states (exact-code brief, two new files, one edit)

## Goal
Create `site/src/findings/Findings.tsx` and `site/src/findings/findings.css`, and edit `site/src/App.tsx`, exactly
as below. The tests in `site/tests/findings.test.tsx`, `site/tests/app.test.tsx` and `site/tests/findings-css.test.ts`
must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/App.tsx`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`** or any other file. `FindingsList` (in `site/src/findings/FindingsList.tsx`), `DOCS` (in
  `site/src/findings/words.ts`), `useJsonFile` (in `site/src/data/useJsonFile.ts`) and `ECOLOGICAL` (exported by
  `site/src/map/ScrollMap.tsx`) are written and tested: do not open or change them. Never install anything.

## Context
M8, the short findings on the page, after the desk. The section loads `data/hallazgos.json` and shows a lead and the
six findings, or six outlines while it loads, a message linking the study's documents when the file is missing, and
one sentence with a Retry button when it fails; the ecological sentence closes every state. CSS: ruled findings at
reading width, the table finding wider, the odds ratio on one line on wide screens, and on phones a smaller table that
wraps to the screen instead of scrolling sideways.

## The edits (new files: every line after `+`; edits: the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/App.tsx b/site/src/App.tsx
index 2c94966..ab763a3 100644
--- a/site/src/App.tsx
+++ b/site/src/App.tsx
@@ -1,5 +1,6 @@
 import { Departures } from "./board/Departures";
 import { Desk } from "./desk/Desk";
+import { Findings } from "./findings/Findings";
 import { Manifest } from "./manifest/Manifest";
 import { ScrollMap } from "./map/ScrollMap";
 
@@ -10,6 +11,7 @@ export const SECTIONS: readonly { id: string; title: string }[] = [
   { id: "map", title: "Where and when" },
   { id: "manifest", title: "Who left" },
   { id: "desk", title: "Ask the study" },
+  { id: "findings", title: "What else" },
 ];
 
 // The one sentence every section serves (docs/ui-plan.md, approved by Hugo on 2026-12-19).
@@ -38,6 +40,7 @@ export function App() {
         <ScrollMap base={import.meta.env.BASE_URL} />
         <Manifest base={import.meta.env.BASE_URL} />
         <Desk base={import.meta.env.BASE_URL} />
+        <Findings base={import.meta.env.BASE_URL} />
       </main>
       <footer>
         <p>
diff --git a/site/src/findings/Findings.tsx b/site/src/findings/Findings.tsx
new file mode 100644
index 0000000..cdeb1de
--- /dev/null
+++ b/site/src/findings/Findings.tsx
@@ -0,0 +1,54 @@
+// The short findings section (M8, B-106): six findings after the desk, with the UI plan's loading, empty and error states.
+import type { Findings as FindingsData } from "../data/types";
+import { useJsonFile } from "../data/useJsonFile";
+import { ECOLOGICAL } from "../map/ScrollMap";
+import "./findings.css";
+import { FindingsList } from "./FindingsList";
+import { DOCS } from "./words";
+
+export const FINDINGS_PATH = "data/hallazgos.json";
+// The loading section keeps the final size: one outline per finding.
+export const BLANK_FINDINGS = 6;
+export const LEAD =
+  "Six more findings, each with its number, its interval where it has one, and how firm it is by the rules written " +
+  "before the results. Each links to the document it comes from.";
+
+/** The findings section: the six findings once loaded, outlines while loading, a message otherwise. */
+export function Findings({ base }: { base: string }) {
+  const { state, retry } = useJsonFile<FindingsData>(base, FINDINGS_PATH);
+  return (
+    <section id="findings" className="findings" aria-labelledby="findings-heading">
+      <h2 id="findings-heading">What else the study found</h2>
+      {state.status === "loading" ? (
+        <>
+          <div className="findings-blank" aria-hidden="true">
+            {Array.from({ length: BLANK_FINDINGS }, (_, i) => (
+              <div key={i} className="findings-blank-item" />
+            ))}
+          </div>
+          <p role="status">Loading the findings</p>
+        </>
+      ) : null}
+      {state.status === "empty" ? (
+        <p className="findings-message">
+          No finding is published in this build. The results are in <a href={DOCS}>the study's documents</a>.
+        </p>
+      ) : null}
+      {state.status === "error" ? (
+        <div className="findings-message" role="alert">
+          <p>The findings did not load.</p>
+          <button type="button" onClick={retry}>
+            Retry
+          </button>
+        </div>
+      ) : null}
+      {state.status === "ready" ? (
+        <>
+          <p className="findings-lead">{LEAD}</p>
+          <FindingsList data={state.data} />
+        </>
+      ) : null}
+      <p className="ecological">{ECOLOGICAL}</p>
+    </section>
+  );
+}
diff --git a/site/src/findings/findings.css b/site/src/findings/findings.css
new file mode 100644
index 0000000..b6fde32
--- /dev/null
+++ b/site/src/findings/findings.css
@@ -0,0 +1,88 @@
+/* The short findings (M8, B-106): ruled articles at reading width; the table reads like the manifest. */
+.findings-lead {
+  max-width: var(--space-measure);
+}
+
+.findings-list {
+  display: grid;
+  gap: var(--space-lg);
+}
+
+.finding {
+  max-width: var(--space-measure);
+  padding-top: var(--space-sm);
+  border-top: 1px solid var(--rule);
+}
+
+/* The finding with the table takes more width; its sentences stay at reading width. */
+.finding:has(.findings-table) {
+  max-width: 60rem;
+}
+
+.finding > p {
+  max-width: var(--space-measure);
+}
+
+.finding h3 {
+  margin-block: 0 var(--space-xs);
+}
+
+.finding-source {
+  font-size: var(--font-small-size);
+  color: var(--ink-muted);
+}
+
+.findings-table {
+  width: 100%;
+  border-collapse: collapse;
+  font-size: var(--font-small-size);
+}
+
+.findings-table caption {
+  text-align: left;
+  color: var(--ink-muted);
+  padding-bottom: var(--space-xs);
+}
+
+.findings-table th,
+.findings-table td {
+  text-align: left;
+  vertical-align: top;
+  padding: var(--space-xs) var(--space-sm) var(--space-xs) 0;
+  border-bottom: 1px solid var(--rule);
+}
+
+.findings-table td:nth-child(2) {
+  white-space: nowrap;
+}
+
+.findings-verdict {
+  font-weight: 600;
+}
+
+.findings-blank {
+  display: grid;
+  gap: var(--space-lg);
+}
+
+.findings-blank-item {
+  max-width: var(--space-measure);
+  min-height: calc(3 * var(--space-target-min));
+  border-top: 1px solid var(--rule);
+}
+
+/* On phones the table wraps to the screen: smaller type, the odds ratio may break, nothing scrolls sideways. */
+@media (max-width: 600px) {
+  .findings-table {
+    font-size: var(--font-label-size);
+  }
+
+  .findings-table td:nth-child(2) {
+    white-space: normal;
+  }
+
+  .findings-table th,
+  .findings-table td {
+    padding-right: var(--space-xs);
+  }
+}
```

Reference ran: `npm --prefix site run check` (180 of 180 tests, build) and `npm --prefix site run e2e` (25 of 25, 1 skipped by
design: the phone-only desk test at 1440 px), 2026-12-20.

## Known pitfalls
- `findings.css` is imported by `Findings.tsx`, not by `App.tsx`.
- The component imports the data type as `Findings as FindingsData`, because the component itself is named `Findings`.
- The phone block is the last rule in `findings.css`.
- Copy every line exactly, comments included; keep each file's final newline.

## How to work
- Create the two new files with the file-writing tool; edit `App.tsx` with small targeted edits, never rewriting it.
  Run commands from the current folder; don't `cd`.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only create `site/src/findings/Findings.tsx` and `site/src/findings/findings.css`; only edit `site/src/App.tsx`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/findings.test.tsx tests/app.test.tsx tests/findings-css.test.ts`
