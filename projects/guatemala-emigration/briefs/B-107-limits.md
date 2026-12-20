# Brief B-107: Limits and method, closing the page (exact-code brief, two new files, one edit)

## Goal
Create `site/src/limits/Limits.tsx` and `site/src/limits/limits.css`, and edit `site/src/App.tsx`, exactly as
below. The tests in `site/tests/limits.test.tsx`, `site/tests/app.test.tsx` and `site/tests/limits-css.test.ts` must
pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/App.tsx`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`** or any other file. `DOCS` (in `site/src/findings/words.ts`) is written and tested: do not open or
  change it. Never install anything.

## Context
M8, the last section of the page: what the study cannot say, as six plain sentences, then one link per method
document on the base branch. It loads no data, so it has no loading or error state.

## The edits (new files: every line after `+`; edits: the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/App.tsx b/site/src/App.tsx
index ab763a3..056068d 100644
--- a/site/src/App.tsx
+++ b/site/src/App.tsx
@@ -1,6 +1,7 @@
 import { Departures } from "./board/Departures";
 import { Desk } from "./desk/Desk";
 import { Findings } from "./findings/Findings";
+import { Limits } from "./limits/Limits";
 import { Manifest } from "./manifest/Manifest";
 import { ScrollMap } from "./map/ScrollMap";
 
@@ -12,6 +13,7 @@ export const SECTIONS: readonly { id: string; title: string }[] = [
   { id: "manifest", title: "Who left" },
   { id: "desk", title: "Ask the study" },
   { id: "findings", title: "What else" },
+  { id: "limits", title: "Limits and method" },
 ];
 
 // The one sentence every section serves (docs/ui-plan.md, approved by Hugo on 2026-12-19).
@@ -41,6 +43,7 @@ export function App() {
         <Manifest base={import.meta.env.BASE_URL} />
         <Desk base={import.meta.env.BASE_URL} />
         <Findings base={import.meta.env.BASE_URL} />
+        <Limits />
       </main>
       <footer>
         <p>
diff --git a/site/src/limits/Limits.tsx b/site/src/limits/Limits.tsx
new file mode 100644
index 0000000..4a1ea19
--- /dev/null
+++ b/site/src/limits/Limits.tsx
@@ -0,0 +1,55 @@
+// Limits and method (M8, B-107): what the study cannot say, and where each part of the method is written down.
+import { DOCS } from "../findings/words";
+import "./limits.css";
+
+export const PROJECT = DOCS.slice(0, -"/docs".length);
+
+export const LIMITS: readonly string[] = [
+  "It describes municipal patterns, not facts about any person or household.",
+  "It shows associations, not causes: no design here isolates what made people leave.",
+  "It counts households that still had someone at home in 2018. Households that left whole are not counted, so every share is a lower bound.",
+  "Small places are hidden: a municipal figure needs at least 1,000 households and 10 with someone abroad.",
+  "The 4 test departments were opened before this work and are not a clean holdout for anything shown here.",
+  "Reading errors in the scanned 2002 report were simulated 200 times and none changed a model input; the simulation does not cover the department totals, the earlier-emigration table or readings not on record.",
+];
+
+export const METHOD: readonly { path: string; text: string }[] = [
+  { path: "docs/data-decisions.md", text: "Every data decision, with the number behind it" },
+  { path: "docs/results-part2.md", text: "What holds: the 2002 conditions and their checks" },
+  { path: "docs/results-part3-municipios.md", text: "The two kinds of municipality" },
+  { path: "docs/results-part3-households.md", text: "Household types and the share with someone abroad" },
+  { path: "docs/results-prediction.md", text: "Predicting where people left, against the baseline" },
+  { path: "docs/results-part4.md", text: "Who left, year by year" },
+  { path: "docs/results-extraction.md", text: "Rebuilding the 2002 census from its scans" },
+  { path: "docs/results-error-budget.md", text: "How much reading errors could move the results" },
+  { path: "docs/results-agent.md", text: "The assistant's sealed run and its scores" },
+  { path: "docs/how-the-coder-was-judged.md", text: "How the code written by a local model was judged" },
+  { path: "src/suppress.py", text: "The publication rule, as code" },
+];
+
+/** The closing section: the study's limits as a list, then one link per method document. */
+export function Limits() {
+  return (
+    <section id="limits" className="limits" aria-labelledby="limits-heading">
+      <h2 id="limits-heading">Limits and method</h2>
+      <h3>What the study cannot say</h3>
+      <ul className="limits-list">
+        {LIMITS.map((l) => (
+          <li key={l}>{l}</li>
+        ))}
+      </ul>
+      <h3>How it was built</h3>
+      <p className="limits-lead">
+        The rules for each test were committed before its results were read; later changes are dated amendments, and
+        results computed afterwards are labelled as such.
+      </p>
+      <ul className="limits-method">
+        {METHOD.map((m) => (
+          <li key={m.path}>
+            <a href={`${PROJECT}/${m.path}`}>{m.text}</a>
+          </li>
+        ))}
+      </ul>
+    </section>
+  );
+}
diff --git a/site/src/limits/limits.css b/site/src/limits/limits.css
new file mode 100644
index 0000000..1d910b5
--- /dev/null
+++ b/site/src/limits/limits.css
@@ -0,0 +1,16 @@
+/* Limits and method (M8, B-107): two plain lists at reading width, closing the page. */
+.limits {
+  max-width: var(--space-measure);
+  padding-top: var(--space-sm);
+  border-top: 2px solid var(--ink);
+}
+
+.limits-list li {
+  margin-bottom: var(--space-xs);
+}
+
+/* Each link is at least 28 px tall (20 px of text and 8 px of padding), past the 24 px WCAG 2.2 target. */
+.limits-method a {
+  display: inline-block;
+  padding-block: var(--space-xs);
+}
```

Reference ran: `npm --prefix site run check` (186 of 186 tests, build) and `npm --prefix site run e2e` (27 of 27, 1 skipped by
design: the phone-only desk test at 1440 px), 2026-12-20.

## Known pitfalls
- Create the folder `site/src/limits/` for the two new files.
- `limits.css` is imported by `Limits.tsx`, not by `App.tsx`.
- `PROJECT` drops the trailing "/docs" from `DOCS` with `slice`.
- Copy every line exactly, comments included; keep each file's final newline.

## How to work
- Create the two new files with the file-writing tool; edit `App.tsx` with small targeted edits, never rewriting it.
  Run commands from the current folder; don't `cd`.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only create `site/src/limits/Limits.tsx` and `site/src/limits/limits.css`; only edit `site/src/App.tsx`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/limits.test.tsx tests/app.test.tsx tests/limits-css.test.ts`
