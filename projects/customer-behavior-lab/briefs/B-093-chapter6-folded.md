# Brief B-093: chapter 6 tells its result first and folds the detail away (exact-code brief; M7 part A2, review findings 3 and 4)

## Goal
Chapter 6 was about 5 screens long at 1,440 px and 9 on a phone, and its type chart said "Type 2 (54)" after five
chapters of named types. This brief keeps the result on the page (the scoreboard, one line per rule, the level chart,
the type chart, the AI section's lede, value and limit, two answers, and "What it means") and folds the detail behind
"Show ..." disclosures: the full results table, the counts behind the AI section, the other four answers, and "Before
2010" with its calibration chart. The type chart names each type, from `types.json`, which the page now also loads.
The results table's last column says "Log-loss (lower is better)".

Apply exactly the diff below. The unit tests (`site/tests/`) must all pass.
**Do not edit any test.**

## Files to read (only these)
- Every path in this brief is relative to the project folder, `projects/customer-behavior-lab/`, which is your
  working directory. Never read or write at the repository root or anywhere outside the project folder.
- `site/src/chapters/Trust.tsx`, `site/src/chapters/TrustCharts.tsx` and `site/src/content/story.json`, only to apply
  the edits. **Do not open any other file.** Don't `cd`.
- Do not read `docs/`, `briefs/`, `reports/`, `site/tests/` or `site/e2e/`: everything you need is in this brief.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/chapters/Trust.tsx b/site/src/chapters/Trust.tsx
index f4c40f1..d4158f7 100644
--- a/site/src/chapters/Trust.tsx
+++ b/site/src/chapters/Trust.tsx
@@ -3,6 +3,7 @@
 import { NextChapter } from "../app/NextChapter";
 import story from "../content/story.json";
 import { useEvidenceData } from "../data/evidenceData";
+import { useTypesData } from "../data/typesData";
 import { CalibrationChart, LevelChart, PerTypeChart, SystemKey } from "./TrustCharts";
 import {
   cellRows, combinedLine, e1Lines, pct, ruleLines, secondLookLine, systemName, SYSTEM_ORDER, WORDS, type RuleLine,
@@ -27,6 +28,21 @@ function Rules({ lines }: { lines: readonly RuleLine[] }) {
 
 const yesNo = (passes: boolean) => (passes ? "pass" : "miss");
 
+type Example = NonNullable<ReturnType<typeof useEvidenceData>["data"]>["ai_layer"]["examples"][number];
+
+/** One persona answer the algorithm got wrong or right: the algorithm's chance, what really happened, the persona's words. */
+function example(e: Example) {
+  return (
+    <li key={e.thought}>
+      <p className="meta">
+        The algorithm: {pct(e.forest_p)} chance · really: {e.cell === "likely-no" ? "said no" : "said yes"} · the
+        persona: {STOPPED[e.stopped_at]}
+      </p>
+      <blockquote>“{e.thought}”</blockquote>
+    </li>
+  );
+}
+
 /** The three locked rules at a glance, before the detail: what each rule tested, and pass or miss. */
 function Scoreboard({ lines }: { lines: readonly RuleLine[] }) {
   return (
@@ -47,6 +63,8 @@ function Scoreboard({ lines }: { lines: readonly RuleLine[] }) {
 export default function Trust() {
   const evidence = useEvidenceData();
   const doc = evidence.data;
+  const types = useTypesData();
+  const names: Record<number, string> = Object.fromEntries((types.data?.types ?? []).map((t) => [t.type_id, t.name]));
 
   return (
     <section className="ch" aria-labelledby="chapter-6">
@@ -76,6 +94,8 @@ export default function Trust() {
               <figcaption className="eyebrow">{WORDS.chart_title}</figcaption>
               <LevelChart e8={doc.e8} />
             </figure>
+            <details className="more">
+            <summary>{WORDS.results_more}</summary>
             <div className="tablewrap" role="region" aria-label="The 2010 results by system" tabIndex={0}>
               <table className="results">
                 <caption>The 2010 results, {doc.e8.n.toLocaleString("en")} customers</caption>
@@ -87,7 +107,7 @@ export default function Trust() {
                     <th scope="col">Ranking</th>
                     <th scope="col">Type order</th>
                     <th scope="col">Type error</th>
-                    <th scope="col">Log-loss</th>
+                    <th scope="col">Log-loss (lower is better)</th>
                   </tr>
                 </thead>
                 <tbody>
@@ -102,18 +122,19 @@ export default function Trust() {
                         <td data-label="Ranking">{s.auc.toFixed(3)} ({yesNo(s.auc_passes)})</td>
                         <td data-label="Type order">{s.spearman.toFixed(2)} ({yesNo(s.spearman_passes)})</td>
                         <td data-label="Type error">{(s.median_error * 100).toFixed(1)} pts ({yesNo(s.median_error_passes)})</td>
-                        <td data-label="Log-loss">{s.log_loss.toFixed(3)}</td>
+                        <td data-label="Log-loss (lower is better)">{s.log_loss.toFixed(3)}</td>
                       </tr>
                     );
                   })}
                 </tbody>
               </table>
             </div>
+            </details>
 
             <h2 className="sub">{WORDS.per_type_title}</h2>
             <p className="note">{WORDS.per_type_note}</p>
             <figure className="tfig" tabIndex={0} aria-label={WORDS.per_type_title}>
-              <PerTypeChart e8={doc.e8} />
+              <PerTypeChart e8={doc.e8} names={names} />
               <SystemKey />
             </figure>
 
@@ -124,6 +145,8 @@ export default function Trust() {
               </span>
             </h2>
             <p className="lede">{WORDS.ai_lede}</p>
+            <details className="more">
+            <summary>{WORDS.ai_more}</summary>
             <div className="tablewrap" role="region" aria-label={WORDS.ai_table_title} tabIndex={0}>
               <table className="results cells">
                 <caption>{WORDS.ai_table_title}</caption>
@@ -148,6 +171,7 @@ export default function Trust() {
               </table>
             </div>
             <p className="note">{WORDS.ai_cuts}</p>
+            </details>
             <ul className="value">
               <li>{WORDS.ai_value[0]}</li>
               <li>{secondLookLine(doc.ai_layer.cells)}</li>
@@ -157,20 +181,17 @@ export default function Trust() {
             </ul>
             <p className="honest">{WORDS.ai_limit}</p>
             <h3 className="sub3">{WORDS.ai_examples_title}</h3>
-            <ul className="examples">
-              {doc.ai_layer.examples.map((e) => (
-                <li key={e.thought}>
-                  <p className="meta">
-                    The algorithm: {pct(e.forest_p)} chance · really: {e.cell === "likely-no" ? "said no" : "said yes"} ·
-                    the persona: {STOPPED[e.stopped_at]}
-                  </p>
-                  <blockquote>“{e.thought}”</blockquote>
-                </li>
-              ))}
-            </ul>
+            <ul className="examples">{doc.ai_layer.examples.slice(0, 2).map(example)}</ul>
+            {doc.ai_layer.examples.length > 2 ? (
+              <details className="more">
+                <summary>{WORDS.more_examples.replace("{n}", String(doc.ai_layer.examples.length - 2))}</summary>
+                <ul className="examples">{doc.ai_layer.examples.slice(2).map(example)}</ul>
+              </details>
+            ) : null}
             <p className="note">{combinedLine(doc.ai_layer.combined)}</p>
 
-            <h2 className="sub">{WORDS.before_title}</h2>
+            <details className="more">
+            <summary>{WORDS.before_title}</summary>
             <p className="note">
               Held out while tuning (5 folds): ranking {doc.held_out.auc.toFixed(3)}. The test block,{" "}
               {doc.e1.n.toLocaleString("en")} customers set aside before any model was built and opened once:
@@ -182,6 +203,7 @@ export default function Trust() {
             </figure>
             <p className="note">{WORDS.simulator}</p>
             <p className="note">{WORDS.answer_key}</p>
+            </details>
 
             <h2 className="sub">What it means</h2>
             <ul className="meaning">
diff --git a/site/src/chapters/TrustCharts.tsx b/site/src/chapters/TrustCharts.tsx
index 4b23761..c282d6a 100644
--- a/site/src/chapters/TrustCharts.tsx
+++ b/site/src/chapters/TrustCharts.tsx
@@ -64,7 +64,7 @@ export function LevelChart({ e8 }: { e8: EvidenceDoc["e8"] }) {
 }
 
 /** Type by type: each scored type's real 2010 rate (its colour, a tick) against the three systems' predictions. */
-export function PerTypeChart({ e8 }: { e8: EvidenceDoc["e8"] }) {
+export function PerTypeChart({ e8, names }: { e8: EvidenceDoc["e8"]; names: Record<number, string> }) {
   const rowH = 30;
   const top = 12;
   const bottom = top + rowH * e8.types_scored.length;
@@ -76,18 +76,18 @@ export function PerTypeChart({ e8 }: { e8: EvidenceDoc["e8"] }) {
         return (
           <g key={t.type_id} className="row">
             <text className="name" x={LEFT - 12} y={y + 4} textAnchor="end">
-              Type {t.type_id} ({t.n})
+              {names[t.type_id] ?? `Type ${t.type_id}`} ({t.n})
             </text>
             <line className="real" x1={xAt(t.observed, LEFT, PLOT)} x2={xAt(t.observed, LEFT, PLOT)} y1={y - 10} y2={y + 10}
               style={{ stroke: `var(--type-${t.type_id})` }}>
-              <title>{`Type ${t.type_id}: ${pct(t.observed)} really said yes`}</title>
+              <title>{`${names[t.type_id] ?? `Type ${t.type_id}`}: ${pct(t.observed)} really said yes`}</title>
             </line>
             {SYSTEM_ORDER.map((id) => {
               const p = e8.systems.find((s) => s.id === id)?.per_type.find((x) => x.type_id === t.type_id)?.predicted;
               return p === undefined ? null : (
                 <path key={id} d={markPath(MARK[id].shape, xAt(p, LEFT, PLOT), y, 4.5)}
                   style={id === "forest" ? { fill: "none", stroke: MARK[id].color, strokeWidth: 1.5 } : { fill: MARK[id].color }}>
-                  <title>{`${systemName(id)}: ${pct(p)} predicted for type ${t.type_id}`}</title>
+                  <title>{`${systemName(id)}: ${pct(p)} predicted for ${names[t.type_id] ?? `type ${t.type_id}`}`}</title>
                 </path>
               );
             })}
diff --git a/site/src/content/story.json b/site/src/content/story.json
index 7be1bef..cbd47bc 100644
--- a/site/src/content/story.json
+++ b/site/src/content/story.json
@@ -90,6 +90,9 @@
     "ai_limit": "The personas also disagreed with the algorithm where it was right, slightly more often: they doubted 78% of its correct “likely” calls and 71% of its wrong ones. So their doubts are a reason to look closer and test, not a verdict on any one customer.",
     "ai_combined": "Before 2010 was opened, the locked rules also scored the algorithm adjusted by the personas: it predicted {predicted} against the real {observed}.",
     "before_title": "Before 2010: the same years, customers it never saw",
+    "results_more": "Show every system's numbers for each rule",
+    "ai_more": "Show the counts behind this",
+    "more_examples": "Show {n} more answers",
     "calibration_title": "Predicted against real yes-rate, by tenth of customers",
     "held_out": "Held out while tuning (5 folds)",
     "test_block": "The test block, opened once",
```

## Rules
- Only these three files; exactly the lines in the diff, with small targeted edits (never rewrite a whole file).
- Make one edit at a time (not several edits to the same file at once).
- Keep the curly quotes “ ” around the persona's words and the "·" separators exactly as they are.
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run test && npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run build`
