# Brief B-064: chapter 6's page and charts (exact-code brief; M6 plan v3)

## Goal
The page, `site/src/chapters/Trust.tsx`: the 2010 rules (pass, miss or result first), the level chart and results table, type by type, the AI layer's own section (its table, what it adds, the limit beside it, examples, the neutral combined score), the 2008-09 checks with E1, and what it means. Its three SVG charts are in `site/src/chapters/TrustCharts.tsx`; its styles are appended to `site/src/styles.css`.

Apply exactly the diff below. The tests in `site/tests/chapter6.test.tsx` must pass. **Do not edit any test.**

## Files to read (only these)
`site/src/styles.css`, only to append; `Trust.tsx` and `TrustCharts.tsx` are new, created whole from the diff. **Do not open any other file.** Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/chapters/Trust.tsx b/site/src/chapters/Trust.tsx
new file mode 100644
index 0000000..6d92808
--- /dev/null
+++ b/site/src/chapters/Trust.tsx
@@ -0,0 +1,180 @@
+/** Chapter 6, Can we trust it?: the algorithm on 2010 by the locked rules, type by type; what the AI layer adds, as a
+ * separate layer (the owner's framing); the 2008-09 checks, with E1; what it means. Loaded lazily. */
+import { NextChapter } from "../app/NextChapter";
+import story from "../content/story.json";
+import { useEvidenceData } from "../data/evidenceData";
+import { CalibrationChart, LevelChart, PerTypeChart, SystemKey } from "./TrustCharts";
+import {
+  cellRows, combinedLine, e1Lines, pct, ruleLines, secondLookLine, systemName, SYSTEM_ORDER, WORDS, type RuleLine,
+} from "./trustView";
+
+const STOPPED: Record<string, string> = story.persona.stopped;
+
+function Rules({ lines }: { lines: readonly RuleLine[] }) {
+  return (
+    <ul className="rules">
+      {lines.map((line) => (
+        <li key={line.rule}>
+          <span className={`verdict ${line.passes === null ? "result" : line.passes ? "pass" : "miss"}`}>
+            {line.passes === null ? "Result" : line.passes ? "Pass" : "Miss"}
+          </span>
+          <b>{line.rule}.</b> {line.text}
+        </li>
+      ))}
+    </ul>
+  );
+}
+
+const yesNo = (passes: boolean) => (passes ? "pass" : "miss");
+
+export default function Trust() {
+  const evidence = useEvidenceData();
+  const doc = evidence.data;
+
+  return (
+    <section className="ch" aria-labelledby="chapter-6">
+      <div className="wrap">
+        <p className="eyebrow">
+          6 · <span className="q">Does it hold up?</span>
+        </p>
+        <h1 id="chapter-6">
+          {WORDS.h1}{" "}
+          <span className="chip" data-source="real">
+            ● Real
+          </span>
+        </h1>
+        {WORDS.lede.map((text) => (
+          <p key={text} className="lede">
+            {text}
+          </p>
+        ))}
+        {evidence.error ? <p className="note">The data could not load: {evidence.error}</p> : null}
+        {!doc && !evidence.error ? <p className="note">Loading the results…</p> : null}
+        {doc ? (
+          <>
+            <h2 className="sub">{WORDS.rules_title}</h2>
+            <Rules lines={ruleLines(doc)} />
+            <figure className="tfig" tabIndex={0} aria-label={WORDS.chart_title}>
+              <figcaption className="eyebrow">{WORDS.chart_title}</figcaption>
+              <LevelChart e8={doc.e8} />
+            </figure>
+            <div className="tablewrap" role="region" aria-label="The 2010 results by system" tabIndex={0}>
+              <table className="results">
+                <caption>The 2010 results, {doc.e8.n.toLocaleString("en")} customers</caption>
+                <thead>
+                  <tr>
+                    <th scope="col">System</th>
+                    <th scope="col">Predicted</th>
+                    <th scope="col">Level</th>
+                    <th scope="col">Ranking</th>
+                    <th scope="col">Type order</th>
+                    <th scope="col">Type error</th>
+                    <th scope="col">Log-loss</th>
+                  </tr>
+                </thead>
+                <tbody>
+                  {SYSTEM_ORDER.map((id) => {
+                    const s = doc.e8.systems.find((x) => x.id === id);
+                    if (!s) return null;
+                    return (
+                      <tr key={id}>
+                        <th scope="row">{systemName(id)}</th>
+                        <td data-label="Predicted">{pct(s.predicted)}</td>
+                        <td data-label="Level">{s.level_label}</td>
+                        <td data-label="Ranking">{s.auc.toFixed(3)} ({yesNo(s.auc_passes)})</td>
+                        <td data-label="Type order">{s.spearman.toFixed(2)} ({yesNo(s.spearman_passes)})</td>
+                        <td data-label="Type error">{(s.median_error * 100).toFixed(1)} pts ({yesNo(s.median_error_passes)})</td>
+                        <td data-label="Log-loss">{s.log_loss.toFixed(3)}</td>
+                      </tr>
+                    );
+                  })}
+                </tbody>
+              </table>
+            </div>
+
+            <h2 className="sub">{WORDS.per_type_title}</h2>
+            <p className="note">{WORDS.per_type_note}</p>
+            <figure className="tfig" tabIndex={0} aria-label={WORDS.per_type_title}>
+              <PerTypeChart e8={doc.e8} />
+              <SystemKey />
+            </figure>
+
+            <h2 className="sub">
+              {WORDS.ai_title}{" "}
+              <span className="chip" data-source="ai-inferred">
+                ✦ AI
+              </span>
+            </h2>
+            <p className="lede">{WORDS.ai_lede}</p>
+            <div className="tablewrap" role="region" aria-label={WORDS.ai_table_title} tabIndex={0}>
+              <table className="results cells">
+                <caption>{WORDS.ai_table_title}</caption>
+                <thead>
+                  <tr>
+                    <th scope="col">The algorithm called</th>
+                    <th scope="col">What happened</th>
+                    <th scope="col">Customers</th>
+                    <th scope="col">The persona disagreed</th>
+                  </tr>
+                </thead>
+                <tbody>
+                  {cellRows(doc.ai_layer.cells).map((row) => (
+                    <tr key={`${row.called}-${row.happened}`}>
+                      <th scope="row">{row.called}</th>
+                      <td data-label="What happened">{row.happened}</td>
+                      <td data-label="Customers">{row.n.toLocaleString("en")}</td>
+                      <td data-label="The persona disagreed">{row.disagreed}</td>
+                    </tr>
+                  ))}
+                </tbody>
+              </table>
+            </div>
+            <p className="note">{WORDS.ai_cuts}</p>
+            <ul className="value">
+              <li>{WORDS.ai_value[0]}</li>
+              <li>{secondLookLine(doc.ai_layer.cells)}</li>
+              {WORDS.ai_value.slice(1).map((text) => (
+                <li key={text}>{text}</li>
+              ))}
+            </ul>
+            <p className="honest">{WORDS.ai_limit}</p>
+            <h3 className="sub3">{WORDS.ai_examples_title}</h3>
+            <ul className="examples">
+              {doc.ai_layer.examples.map((e) => (
+                <li key={e.thought}>
+                  <p className="meta">
+                    The algorithm: {pct(e.forest_p)} chance · really: {e.cell === "likely-no" ? "said no" : "said yes"} ·
+                    the persona: {STOPPED[e.stopped_at]}
+                  </p>
+                  <blockquote>“{e.thought}”</blockquote>
+                </li>
+              ))}
+            </ul>
+            <p className="note">{combinedLine(doc.ai_layer.combined)}</p>
+
+            <h2 className="sub">{WORDS.before_title}</h2>
+            <p className="note">
+              Held out while tuning (5 folds): ranking {doc.held_out.auc.toFixed(3)}. The test block,{" "}
+              {doc.e1.n.toLocaleString("en")} customers set aside before any model was built and opened once:
+            </p>
+            <Rules lines={e1Lines(doc.e1)} />
+            <figure className="tfig" tabIndex={0} aria-label={WORDS.calibration_title}>
+              <figcaption className="eyebrow">{WORDS.calibration_title}</figcaption>
+              <CalibrationChart heldOut={doc.held_out.calibration} testBlock={doc.e1.calibration} />
+            </figure>
+            <p className="note">{WORDS.simulator}</p>
+            <p className="note">{WORDS.answer_key}</p>
+
+            <h2 className="sub">What it means</h2>
+            <ul className="meaning">
+              {WORDS.meaning.map((text) => (
+                <li key={text}>{text}</li>
+              ))}
+            </ul>
+          </>
+        ) : null}
+        {doc ? <NextChapter from={6} /> : null}
+      </div>
+    </section>
+  );
+}
diff --git a/site/src/chapters/TrustCharts.tsx b/site/src/chapters/TrustCharts.tsx
new file mode 100644
index 0000000..4b23761
--- /dev/null
+++ b/site/src/chapters/TrustCharts.tsx
@@ -0,0 +1,167 @@
+/** Chapter 6's three SVG charts. Each mark has a shape and a direct label, so identity never rests on colour; each has
+ * a hover title; the tables beside them carry the same numbers. */
+import type { EvidenceDoc } from "../data/schema-types";
+import { MARK, markPath, pct, SYSTEM_ORDER, systemName, WORDS, xAt } from "./trustView";
+
+const W = 640;
+const LEFT = 200;
+const PLOT = W - LEFT - 56;
+const TICKS = [0, 0.2, 0.4, 0.6, 0.8, 1];
+
+function Axis({ y, top }: { y: number; top: number }) {
+  return (
+    <g className="axis" aria-hidden="true">
+      {TICKS.map((t) => (
+        <g key={t}>
+          <line x1={xAt(t, LEFT, PLOT)} x2={xAt(t, LEFT, PLOT)} y1={top} y2={y} />
+          <text x={xAt(t, LEFT, PLOT)} y={y + 16} textAnchor="middle">
+            {pct(t)}
+          </text>
+        </g>
+      ))}
+    </g>
+  );
+}
+
+/** Each real-data system's predicted share of yeses on 2010, its 95% range, the real share and the ±10-point band. */
+export function LevelChart({ e8 }: { e8: EvidenceDoc["e8"] }) {
+  const rowH = 44;
+  const top = 34;
+  const bottom = top + rowH * SYSTEM_ORDER.length;
+  const obs = xAt(e8.observed, LEFT, PLOT);
+  return (
+    <svg className="chart level" viewBox={`0 0 ${W} ${bottom + 28}`} role="img" aria-label={WORDS.chart_title}>
+      <rect className="band" x={xAt(e8.observed - 0.1, LEFT, PLOT)} y={top - 8} width={xAt(0.2, 0, PLOT)} height={bottom - top + 8}>
+        <title>{WORDS.band}</title>
+      </rect>
+      <Axis y={bottom} top={top - 8} />
+      <line className="observed" x1={obs} x2={obs} y1={top - 14} y2={bottom} />
+      <text className="observedlabel" x={obs} y={top - 18} textAnchor="middle">
+        {WORDS.observed}: {pct(e8.observed)}
+      </text>
+      {SYSTEM_ORDER.map((id, i) => {
+        const s = e8.systems.find((x) => x.id === id);
+        if (!s) return null;
+        const y = top + rowH * i + rowH / 2;
+        const [lo, hi] = s.gap_95;
+        return (
+          <g key={id} className="row">
+            <text className="name" x={LEFT - 12} y={y + 4} textAnchor="end">
+              {systemName(id)}
+            </text>
+            <line className="range" x1={xAt(e8.observed + (lo ?? 0), LEFT, PLOT)} x2={xAt(e8.observed + (hi ?? 0), LEFT, PLOT)} y1={y} y2={y} />
+            <path d={markPath(MARK[id].shape, xAt(s.predicted, LEFT, PLOT), y, 6)} style={{ fill: MARK[id].color }}>
+              <title>{`${systemName(id)}: ${pct(s.predicted)} predicted (${s.level_label})`}</title>
+            </path>
+            <text className="value" x={W - 8} y={y + 4} textAnchor="end">
+              {pct(s.predicted)}
+            </text>
+          </g>
+        );
+      })}
+    </svg>
+  );
+}
+
+/** Type by type: each scored type's real 2010 rate (its colour, a tick) against the three systems' predictions. */
+export function PerTypeChart({ e8 }: { e8: EvidenceDoc["e8"] }) {
+  const rowH = 30;
+  const top = 12;
+  const bottom = top + rowH * e8.types_scored.length;
+  return (
+    <svg className="chart pertype" viewBox={`0 0 ${W} ${bottom + 28}`} role="img" aria-label={WORDS.per_type_title}>
+      <Axis y={bottom} top={top} />
+      {e8.types_scored.map((t, i) => {
+        const y = top + rowH * i + rowH / 2;
+        return (
+          <g key={t.type_id} className="row">
+            <text className="name" x={LEFT - 12} y={y + 4} textAnchor="end">
+              Type {t.type_id} ({t.n})
+            </text>
+            <line className="real" x1={xAt(t.observed, LEFT, PLOT)} x2={xAt(t.observed, LEFT, PLOT)} y1={y - 10} y2={y + 10}
+              style={{ stroke: `var(--type-${t.type_id})` }}>
+              <title>{`Type ${t.type_id}: ${pct(t.observed)} really said yes`}</title>
+            </line>
+            {SYSTEM_ORDER.map((id) => {
+              const p = e8.systems.find((s) => s.id === id)?.per_type.find((x) => x.type_id === t.type_id)?.predicted;
+              return p === undefined ? null : (
+                <path key={id} d={markPath(MARK[id].shape, xAt(p, LEFT, PLOT), y, 4.5)}
+                  style={id === "forest" ? { fill: "none", stroke: MARK[id].color, strokeWidth: 1.5 } : { fill: MARK[id].color }}>
+                  <title>{`${systemName(id)}: ${pct(p)} predicted for type ${t.type_id}`}</title>
+                </path>
+              );
+            })}
+          </g>
+        );
+      })}
+    </svg>
+  );
+}
+
+/** The key under a chart: each system's shape and name, and what the coloured tick means. */
+export function SystemKey() {
+  return (
+    <ul className="key">
+      <li>
+        <svg width="14" height="16" aria-hidden="true">
+          <line x1="7" x2="7" y1="1" y2="15" style={{ stroke: "var(--dust)", strokeWidth: 3 }} />
+        </svg>
+        Real 2010 rate (in the type's colour)
+      </li>
+      {SYSTEM_ORDER.map((id) => (
+        <li key={id}>
+          <svg width="14" height="16" aria-hidden="true">
+            <path d={markPath(MARK[id].shape, 7, 8, 4.5)}
+              style={id === "forest" ? { fill: "none", stroke: MARK[id].color, strokeWidth: 1.5 } : { fill: MARK[id].color }} />
+          </svg>
+          {systemName(id)}
+        </li>
+      ))}
+    </ul>
+  );
+}
+
+/** Predicted against real yes-rate by tenth of customers: held out while tuning, and the test block. */
+export function CalibrationChart({ heldOut, testBlock }: {
+  heldOut: EvidenceDoc["held_out"]["calibration"];
+  testBlock: EvidenceDoc["e1"]["calibration"];
+}) {
+  const size = 300;
+  const pad = 40;
+  const max = 0.4;
+  const at = (v: number) => pad + (Math.min(v, max) / max) * (size - pad - 10);
+  const y = (v: number) => size - pad - (Math.min(v, max) / max) * (size - pad - 10);
+  const ticks = [0, 0.1, 0.2, 0.3, 0.4];
+  return (
+    <svg className="chart calib" viewBox={`0 0 ${size + 150} ${size}`} role="img" aria-label={WORDS.calibration_title}>
+      <g className="axis" aria-hidden="true">
+        {ticks.map((t) => (
+          <g key={t}>
+            <line x1={at(t)} x2={at(t)} y1={y(0)} y2={y(max)} />
+            <line x1={at(0)} x2={at(max)} y1={y(t)} y2={y(t)} />
+            <text x={at(t)} y={y(0) + 16} textAnchor="middle">{pct(t)}</text>
+            <text x={at(0) - 6} y={y(t) + 4} textAnchor="end">{pct(t)}</text>
+          </g>
+        ))}
+      </g>
+      <line className="diagonal" x1={at(0)} y1={y(0)} x2={at(max)} y2={y(max)} />
+      {heldOut.map((c, i) => (
+        <path key={`h${i}`} d={markPath("circle", at(c.predicted), y(c.observed), 4.5)} style={{ fill: "var(--star)" }}>
+          <title>{`${WORDS.held_out}: predicted ${pct(c.predicted)}, real ${pct(c.observed)}`}</title>
+        </path>
+      ))}
+      {testBlock.map((c, i) => (
+        <path key={`t${i}`} d={markPath("triangle", at(c.predicted), y(c.observed), 5)} style={{ fill: "var(--accent)" }}>
+          <title>{`${WORDS.test_block}: predicted ${pct(c.predicted)}, real ${pct(c.observed)}`}</title>
+        </path>
+      ))}
+      <g className="legend">
+        <path d={markPath("circle", size + 8, 40, 4.5)} style={{ fill: "var(--star)" }} />
+        <text x={size + 18} y={44}>Held out</text>
+        <path d={markPath("triangle", size + 8, 64, 5)} style={{ fill: "var(--accent)" }} />
+        <text x={size + 18} y={68}>Test block</text>
+        <text x={size + 2} y={96} className="note">Dashed: exact</text>
+      </g>
+    </svg>
+  );
+}
diff --git a/site/src/styles.css b/site/src/styles.css
index 5d077bd..f343c1d 100644
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -195,3 +195,44 @@ h1 .chip { vertical-align: middle; margin-left: 6px; letter-spacing: 0 }
 .sowhat { margin-bottom: 10px }
 .recorded { font-size: 0.88rem; margin-bottom: 8px }
 .answer.left .why { font-style: normal }
+
+/* chapter 6: can we trust it? */
+.rules { list-style: none; margin: 0 0 24px; padding: 0; display: grid; gap: 10px; max-width: 72ch }
+.rules li { line-height: 1.5 }
+.verdict { display: inline-block; min-width: 44px; margin-right: 8px; padding: 1px 8px; border-radius: 999px; font: 600 11px var(--font-data); text-transform: uppercase; letter-spacing: 0.04em; text-align: center; border: 1px solid var(--rule) }
+.verdict.pass { color: var(--star) } .verdict.miss { color: var(--dust); border-style: dashed } .verdict.result { color: var(--dust) }
+.tfig { margin: 8px 0 20px; max-width: 760px }
+.chart { width: 100%; height: auto; display: block }
+.chart text { font: 12px var(--font-data); fill: var(--dust) }
+.chart .name { fill: var(--star); font-family: var(--font-body) }
+.chart .axis line { stroke: var(--grid) }
+.chart .band { fill: var(--grid) }
+.chart .observed { stroke: var(--faint); stroke-width: 2; stroke-dasharray: 4 3 }
+.chart .range { stroke: var(--dust); stroke-width: 2 }
+.chart .real { stroke-width: 3 }
+.chart .diagonal { stroke: var(--faint); stroke-dasharray: 4 3 }
+.results { border-collapse: collapse; font-variant-numeric: tabular-nums; width: 100%; margin-bottom: 8px }
+.results caption { text-align: left; color: var(--dust); padding-bottom: 8px }
+.results th, .results td { text-align: left; padding: 6px 14px 6px 0; border-bottom: 1px solid var(--rule); white-space: nowrap }
+.results thead th { color: var(--dust); font: 500 12px var(--font-data); text-transform: uppercase; letter-spacing: 0.04em }
+.results tbody th { font-weight: 400 }
+.value, .meaning { margin: 12px 0 16px; padding-left: 20px; display: grid; gap: 8px; max-width: 72ch }
+.sub3 { font: 600 1rem var(--font-body); margin: 20px 0 10px }
+.examples { list-style: none; margin: 0 0 16px; padding: 0; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 300px), 1fr)); gap: 12px }
+.examples li { background: var(--panel); border-radius: 12px; padding: 12px 14px }
+.examples .meta { margin: 0 0 6px; color: var(--dust); font: 500 12px var(--font-data) }
+.examples blockquote { margin: 0 }
+@media (max-width: 600px) {
+  .results thead { display: none }
+  .results tr { display: grid; gap: 2px; padding: 10px 0; border-bottom: 1px solid var(--rule) }
+  .results th, .results td { border: 0; padding: 0; white-space: normal }
+  .results td::before { content: attr(data-label) ": "; color: var(--dust) }
+}
+.key { list-style: none; margin: 6px 0 0; padding: 0; display: flex; flex-wrap: wrap; gap: 6px 18px; color: var(--dust); font-size: 0.88rem }
+.key li { display: inline-flex; align-items: center; gap: 6px }
+.chart.calib { max-width: 460px }
+@media (max-width: 600px) {
+  .tfig { overflow-x: auto }
+  .tfig .chart { min-width: 560px }
+  .tfig .chart.calib { min-width: 400px }
+}
```

## Rules
- Only these three files: two new, one appended to.
- **After your edits, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site exec vitest run tests/chapter6.test.tsx tests/trust-view.test.ts`. Other test files wait for brief B-065 and may fail until then: don't open them or try to fix them.
