# Brief B-086: E6's chart, and the loader's E6 check (exact-code brief; M7 part B, on the site)

## Goal
Chapter 7 will show E6, the fairness test (`docs/plans/M7-B-site.md`). This brief adds the chart,
`site/src/chapters/E6Chart.tsx` (one row per comparison: its 95% range, a dot at the difference and the verdict as a
word, over the 10-point band), its styles, and a check in `loadEvidence` that the E6 block has its eight comparisons.
The helpers it uses are in `site/src/chapters/e6View.ts` (B-085).

Apply exactly the diff below. The tests in `site/tests/e6-chart.test.tsx` must pass, and all other tests keep passing.
**Do not edit any test.**

## Files to read (only these)
- Every path in this brief is relative to the project folder, `projects/customer-behavior-lab/`, which is your
  working directory. Never read or write at the repository root or anywhere outside the project folder.
- `site/src/data/evidenceData.ts` and `site/src/styles.css`, only to apply the edits; `site/src/chapters/E6Chart.tsx` is
  new, created whole from the diff. **Do not open any other file.** Don't `cd`.
- Do not read `docs/`, `briefs/`, `reports/` or `site/tests/`: everything you need is in this brief.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/chapters/E6Chart.tsx b/site/src/chapters/E6Chart.tsx
new file mode 100644
index 0000000..8e21e7f
--- /dev/null
+++ b/site/src/chapters/E6Chart.tsx
@@ -0,0 +1,59 @@
+/** Chapter 7's E6 chart (docs/plans/M7-B-site.md): one row per comparison, its 95% range, a dot at the difference and
+ * the verdict as a word, over the 10-point band. Identity never rests on colour; every dot has a title with its numbers,
+ * and the table beside it carries them all. */
+import { fill, rows, signed, TICKS, WORDS, xAtPoints, type E6, type E6Row } from "./e6View";
+
+const W = 640;
+const LEFT = 250;
+const PLOT = W - LEFT - 130;
+const ROW = 30;
+const TOP = 34;
+
+export function verdictWord(row: E6Row): string {
+  return row.verdict === "control" ? WORDS.verdict.control : row.verdict === "shift" ? WORDS.verdict.shift : WORDS.verdict.none;
+}
+
+/** One row per comparison: name and n, the 95% range, a dot at the difference, the verdict as a word. */
+export function E6Chart({ e6 }: { e6: E6 }) {
+  const list = rows(e6);
+  const bottom = TOP + ROW * list.length;
+  const zero = xAtPoints(0, LEFT, PLOT);
+  return (
+    <svg className="chart e6" viewBox={`0 0 ${W} ${bottom + 28}`} role="img" aria-label={WORDS.chart_title}>
+      <rect className="band" x={xAtPoints(-e6.bar, LEFT, PLOT)} y={TOP - 8} width={xAtPoints(e6.bar, LEFT, PLOT) - xAtPoints(-e6.bar, LEFT, PLOT)} height={bottom - TOP + 8}>
+        <title>{fill(WORDS.band, { bar: e6.bar })}</title>
+      </rect>
+      <text className="bandlabel" x={zero} y={TOP - 14} textAnchor="middle">
+        {fill(WORDS.band, { bar: e6.bar })}
+      </text>
+      <g className="axis" aria-hidden="true">
+        {TICKS.map((t) => (
+          <g key={t}>
+            <line x1={xAtPoints(t, LEFT, PLOT)} x2={xAtPoints(t, LEFT, PLOT)} y1={TOP - 8} y2={bottom} />
+            <text x={xAtPoints(t, LEFT, PLOT)} y={bottom + 16} textAnchor="middle">
+              {t === 0 ? "0" : signed(t).replace(".0", "")}
+            </text>
+          </g>
+        ))}
+      </g>
+      <line className="zero" x1={zero} x2={zero} y1={TOP - 8} y2={bottom} />
+      {list.map((row, i) => {
+        const y = TOP + ROW * i + ROW / 2;
+        return (
+          <g key={row.key} className={`row ${row.verdict}`}>
+            <text className="name" x={LEFT - 12} y={y + 4} textAnchor="end">
+              {row.name} (n={row.n})
+            </text>
+            <line className="range" x1={xAtPoints(row.lo, LEFT, PLOT)} x2={xAtPoints(row.hi, LEFT, PLOT)} y1={y} y2={y} />
+            <circle className="dot" cx={xAtPoints(row.difference, LEFT, PLOT)} cy={y} r={5}>
+              <title>{`${row.name}: ${signed(row.difference)} points, 95% range ${signed(row.lo)} to ${signed(row.hi)}, ${row.n} customers (${verdictWord(row)})`}</title>
+            </circle>
+            <text className="verdict" x={W - 8} y={y + 4} textAnchor="end">
+              {verdictWord(row)}
+            </text>
+          </g>
+        );
+      })}
+    </svg>
+  );
+}
diff --git a/site/src/data/evidenceData.ts b/site/src/data/evidenceData.ts
index 665e472..e926b6f 100644
--- a/site/src/data/evidenceData.ts
+++ b/site/src/data/evidenceData.ts
@@ -1,4 +1,4 @@
-/** Loads evidence.json (chapter 6: the 2010 test, the AI layer, the 2008-09 checks) for chapter 6 only, once per visit. */
+/** Loads evidence.json (chapter 6: the 2010 test, the AI layer, the 2008-09 checks; chapter 7: E6) once per visit. */
 import { useEffect, useState } from "react";
 import { checkContract, defaultFetch, type FetchJson } from "./load";
 import type { EvidenceDoc } from "./schema-types";
@@ -6,12 +6,13 @@ import type { EvidenceDoc } from "./schema-types";
 let pending: Promise<EvidenceDoc> | null = null;
 
 /** Fetches evidence.json from base (default /data/v1), checks its contract and that the 2010 result has its three
- * real-data systems and the AI layer its four cells. */
+ * real-data systems, the AI layer its four cells and E6 its eight comparisons. */
 export async function loadEvidence(base = "/data/v1", fetchJson: FetchJson = defaultFetch): Promise<EvidenceDoc> {
   const doc = (await fetchJson(`${base}/evidence.json`)) as EvidenceDoc;
   checkContract("evidence", doc);
   if (doc.e8.systems.length !== 3) throw new Error(`evidence.json: ${doc.e8.systems.length} systems, expected 3`);
   if (doc.ai_layer.cells.length !== 4) throw new Error(`evidence.json: ${doc.ai_layer.cells.length} cells, expected 4`);
+  if (doc.e6.comparisons.length !== 8) throw new Error(`evidence.json: ${doc.e6.comparisons.length} E6 comparisons, expected 8`);
   return doc;
 }
 
diff --git a/site/src/styles.css b/site/src/styles.css
index d8eae8f..cff4bc5 100644
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -232,6 +232,12 @@ h1 .chip { vertical-align: middle; margin-left: 6px; letter-spacing: 0 }
 .key { list-style: none; margin: 6px 0 0; padding: 0; display: flex; flex-wrap: wrap; gap: 6px 18px; color: var(--dust); font-size: 0.88rem }
 .key li { display: inline-flex; align-items: center; gap: 6px }
 .chart.calib { max-width: 460px }
+.e6 { max-width: 760px }
+.chart.e6 .zero { stroke: var(--faint); stroke-width: 1.5 }
+.chart.e6 .dot { fill: var(--star) }
+.chart.e6 .bandlabel, .chart.e6 .verdict { fill: var(--dust) }
+.chart.e6 .shift .verdict, .chart.e6 .shift .name { fill: var(--star); font-weight: 700 }
+.e6pairs .said { margin: 8px 0 2px; font: 500 12px var(--font-data); color: var(--dust) }
 @media (max-width: 600px) {
   .tfig { overflow-x: auto }
   .tfig .chart { min-width: 600px }
```

## Rules
- Only these three files; exactly the lines in the diff, with small targeted edits (never rewrite a whole file).
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run test && npm --prefix site run typecheck && npm --prefix site run lint`
