# Brief B-105: the six findings and the What holds table (exact-code brief, one new file)

## Goal
Create `site/src/findings/FindingsList.tsx` exactly as below. The tests in `site/tests/findings-list.test.tsx` must
pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`** or any other file. The words it imports from `site/src/findings/words.ts` and the `Findings` type in
  `site/src/data/types.ts` are written and tested: do not open or change them. Never install anything.

## Context
M8, the short findings after the desk, part 3 of 3. Six findings in story order, each an article with a title, its
sentences and a link to its results document; "What holds" adds a table with a verdict per later check, row headers
for the conditions, and the line naming what holds under every check. The next brief puts it on the page.

## The edits (new files: every line after `+`; edits: the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/findings/FindingsList.tsx b/site/src/findings/FindingsList.tsx
new file mode 100644
index 0000000..284fe7b
--- /dev/null
+++ b/site/src/findings/FindingsList.tsx
@@ -0,0 +1,85 @@
+// The short findings after the desk (M8, B-105): six findings in story order, each with its source document.
+import type { Findings } from "../data/types";
+import {
+  DOCS,
+  everyCheckLine,
+  HOLDS_WORDS,
+  HOLM_LEVEL,
+  oddsWords,
+  part4Line,
+  predictionLines,
+  readerLines,
+  remittanceLine,
+  typesLines,
+  Z_95,
+} from "./words";
+
+/** One finding: its title, its lines, and the results document it comes from. */
+function Finding({ title, lines, doc, children }: { title: string; lines: string[]; doc: string; children?: React.ReactNode }) {
+  return (
+    <article className="finding">
+      <h3>{title}</h3>
+      {lines.map((l) => (
+        <p key={l}>{l}</p>
+      ))}
+      {children}
+      <p className="finding-source">
+        <a href={`${DOCS}/${doc}`}>Source: {doc}</a>
+      </p>
+    </article>
+  );
+}
+
+/** The six short findings, in story order. */
+export function FindingsList({ data }: { data: Findings }) {
+  return (
+    <div className="findings-list">
+      <Finding title="Two kinds of municipality" lines={typesLines(data.tipos)} doc="results-part3-municipios.md" />
+      <Finding
+        title="What holds"
+        lines={[
+          "Four 2002 conditions met the pre-registered rule: an interval that excludes zero, and the same sign in at least 80% of 200 refits that each leave out 3 departments. Two later checks narrow them.",
+        ]}
+        doc="results-part2.md"
+      >
+        <table className="findings-table">
+          <caption>The four associations, per standard deviation of each condition</caption>
+          <thead>
+            <tr>
+              <th scope="col">Condition</th>
+              <th scope="col">Odds ratio (95% interval)</th>
+              <th scope="col">Holm, 12 coefficients</th>
+              <th scope="col">With a spatial term</th>
+              <th scope="col">Reading error</th>
+            </tr>
+          </thead>
+          <tbody>
+            {data.se_sostiene.map((r) => (
+              <tr key={r.termino}>
+                <th scope="row">{HOLDS_WORDS[r.termino] ?? r.termino}</th>
+                <td>{oddsWords(r)}</td>
+                <td>{r.holm < HOLM_LEVEL ? "holds" : "does not hold"}</td>
+                <td>{Math.abs(r.z_espacial) >= Z_95 ? "holds" : "loses its signal"}</td>
+                <td>
+                  held in {r.lecturas[0]} of {r.lecturas[1]} readings
+                </td>
+              </tr>
+            ))}
+          </tbody>
+        </table>
+        <p className="findings-verdict">{everyCheckLine(data.se_sostiene)}</p>
+      </Finding>
+      <Finding
+        title="Earlier emigration predicts as well as any model"
+        lines={[
+          ...predictionLines(data.prediccion),
+          "The 4 test departments, opened once afterwards and not a clean holdout, question this finding.",
+        ]}
+        doc="results-prediction.md"
+      />
+      <Finding title="Who left, year by year" lines={[part4Line(data.parte4)]} doc="results-part4.md" />
+      <Finding title="The money home" lines={[remittanceLine(data.remesas)]} doc="data-decisions.md" />
+      <Finding title="Rebuilding the 2002 census" lines={readerLines(data.lectores)} doc="results-extraction.md" />
+    </div>
+  );
+}
```

Reference ran: `npm --prefix site run check` (171 of 171 tests, build) and `npm --prefix site run e2e` (23 of 23, 1 skipped by
design: the phone-only test at 1440 px), 2026-12-20.

## Known pitfalls
- `Finding` is not exported; its `children` prop is optional and typed `React.ReactNode`.
- The test-departments sentence is the third line of the prediction finding, after the two lines from `predictionLines`.
- Copy every line exactly, comments included; keep the final newline.

## How to work
- Create the file with the file-writing tool. Run commands from the current folder; don't `cd`.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only create `site/src/findings/FindingsList.tsx`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/findings-list.test.tsx`
