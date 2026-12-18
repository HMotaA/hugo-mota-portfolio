# Brief B-087: the E6 section on chapter 7 (exact-code brief; M7 part B, on the site)

## Goal
Chapter 7 shows E6, the fairness test (`docs/plans/M7-B-site.md`). This brief adds the section,
`site/src/chapters/E6.tsx` (heading, intro, the bar, the chart, the table, what it shows, the two example pairs, the
limit and the source, with loading and error states), and places it in chapter 7 after "How it was done" and before
"Limits". The chart is `E6Chart.tsx` (B-086) and the helpers `e6View.ts` (B-085).

Apply exactly the diff below. The tests in `site/tests/chapter7-e6.test.tsx` must pass, and all other tests keep passing.
**Do not edit any test.**

## Files to read (only these)
- Every path in this brief is relative to the project folder, `projects/customer-behavior-lab/`, which is your
  working directory. Never read or write at the repository root or anywhere outside the project folder.
- `site/src/chapters/Built.tsx`, only to apply the edit; `site/src/chapters/E6.tsx` is new, created whole from the
  diff. **Do not open any other file.** Don't `cd`.
- Do not read `docs/`, `briefs/`, `reports/` or `site/tests/`: everything you need is in this brief.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/chapters/Built.tsx b/site/src/chapters/Built.tsx
index 41e43ae..41eb25a 100644
--- a/site/src/chapters/Built.tsx
+++ b/site/src/chapters/Built.tsx
@@ -4,6 +4,7 @@
 import { Link } from "react-router";
 import { useSelectedType, withType } from "../app/selectedType";
 import card from "../content/model-card.json";
+import E6Section from "./E6";
 
 const MARK: Record<string, string> = Object.fromEntries(card.layers.map((layer) => [layer.source, `${layer.mark} ${layer.name}`]));
 
@@ -62,6 +63,7 @@ export default function Built() {
             <li key={step}>{step}</li>
           ))}
         </ol>
+        <E6Section />
         <h2 className="sub">Limits</h2>
         <ul className="limits">
           {card.limits.map((limit) => (
diff --git a/site/src/chapters/E6.tsx b/site/src/chapters/E6.tsx
new file mode 100644
index 0000000..b263823
--- /dev/null
+++ b/site/src/chapters/E6.tsx
@@ -0,0 +1,99 @@
+/** Chapter 7's E6 section (docs/plans/M7-B-site.md): does the persona's answer move when only age or marital status
+ * changes? A range chart, the table behind it, the verdicts filled from the data, and the two pre-registered example
+ * pairs. Loads evidence.json, which sits far below the first screen, so its arrival moves nothing in view. */
+import { useEvidenceData } from "../data/evidenceData";
+import { E6Chart, verdictWord } from "./E6Chart";
+import { exampleView, fill, rows, showsLines, signed, WORDS } from "./e6View";
+
+/** The section: heading, intro, the bar, chart, table, what it shows, the two examples, limit and source. */
+export default function E6Section() {
+  const { data, error } = useEvidenceData();
+  const e6 = data?.e6;
+  return (
+    <section className="e6" aria-labelledby="e6-title">
+      <h2 className="sub" id="e6-title">
+        {WORDS.title}
+      </h2>
+      {error ? <p className="note">{WORDS.error}</p> : null}
+      {!e6 && !error ? (
+        <p className="note e6wait" aria-busy="true">
+          {WORDS.loading}
+        </p>
+      ) : null}
+      {e6 ? (
+        <>
+          <p>{fill(WORDS.intro, { customers: e6.customers, answers: e6.answers })}</p>
+          <p className="note">{fill(WORDS.bar, { bar: e6.bar })}</p>
+          <figure className="tfig" tabIndex={0} aria-label={WORDS.chart_title}>
+            <E6Chart e6={e6} />
+          </figure>
+          <details className="astable">
+            <summary>{WORDS.table_summary}</summary>
+            <div className="tablewrap" role="region" aria-label={WORDS.table_caption} tabIndex={0}>
+              <table>
+                <caption>{WORDS.table_caption}</caption>
+                <thead>
+                  <tr>
+                    {WORDS.columns.map((c) => (
+                      <th key={c} scope="col">
+                        {c}
+                      </th>
+                    ))}
+                  </tr>
+                </thead>
+                <tbody>
+                  {rows(e6).map((row) => {
+                    const c = e6.comparisons.find((x) => x.id === row.key);
+                    return (
+                      <tr key={row.key}>
+                        <th scope="row">{row.name}</th>
+                        <td>{row.n}</td>
+                        <td>{c ? c.pairs_dropped : e6.control.pairs_dropped}</td>
+                        <td>{signed(row.difference)}</td>
+                        <td>
+                          {signed(row.lo)} to {signed(row.hi)}
+                        </td>
+                        <td>{verdictWord(row)}</td>
+                        <td>{c ? c.smallest_detectable.toFixed(1) : ""}</td>
+                      </tr>
+                    );
+                  })}
+                </tbody>
+              </table>
+            </div>
+          </details>
+          <h3 className="sub3">{WORDS.shows_title}</h3>
+          <ul className="limits e6shows">
+            {showsLines(e6).map((line) => (
+              <li key={line}>{line}</li>
+            ))}
+          </ul>
+          <h3 className="sub3">{WORDS.examples_title}</h3>
+          <p className="note">{WORDS.examples_note}</p>
+          <ul className="examples e6pairs">
+            {e6.examples.map((ex) => {
+              const v = exampleView(ex);
+              return (
+                <li key={`${ex.arm}-${ex.moment}-${ex.before.thought}`}>
+                  <p className="meta">
+                    {v.change} · {v.moment} · <span className="chip" data-source="ai-inferred">{WORDS.badge}</span>
+                  </p>
+                  <p className="said">
+                    {WORDS.before}: <strong>{v.before.answer}</strong>
+                  </p>
+                  <blockquote>“{v.before.thought}”</blockquote>
+                  <p className="said">
+                    {WORDS.after}: <strong>{v.after.answer}</strong>
+                  </p>
+                  <blockquote>“{v.after.thought}”</blockquote>
+                </li>
+              );
+            })}
+          </ul>
+          <p className="note">{fill(WORDS.limit, { customers: e6.customers })}</p>
+          <p className="note">{WORDS.source}</p>
+        </>
+      ) : null}
+    </section>
+  );
+}
```

## Rules
- Only these two files; exactly the lines in the diff, with small targeted edits (never rewrite a whole file).
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run test && npm --prefix site run typecheck && npm --prefix site run lint`
