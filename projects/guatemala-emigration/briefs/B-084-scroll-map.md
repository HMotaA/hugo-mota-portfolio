# Brief B-084: the scroll map section with its states, steps and table (exact-code brief, two new files)

## Goal
Create `site/src/map/ScrollMap.tsx` and `site/src/map/map.css` with exactly the code below. The tests in
`site/tests/scroll-map.test.tsx` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/tests/scroll-map.test.tsx`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `site/public/`, `site/design/`** or any other file. The
  section imports `MapLegend`, `MapStage`, `mapSteps` and `useMapData` from `site/src/map/` and the types from
  `site/src/data/types.ts` (all written and tested); do not open or change them. Never install anything.

## Context
M8, the scroll map. The section loads the data, shows "Loading the map", a missing-data sentence with a link, or an
error with Retry; when ready it pins the stage and legend while four step paragraphs scroll past, and the paragraph
most in view sets the step. A button shows the same figures as two tables. The ecological sentence closes the
section in every state. The stylesheet uses tokens only; the phone rules come last so they win.

## The new files (copy exactly; the lines after each `+`)
```diff
diff --git a/site/src/map/ScrollMap.tsx b/site/src/map/ScrollMap.tsx
new file mode 100644
index 0000000..9431b4d
--- /dev/null
+++ b/site/src/map/ScrollMap.tsx
@@ -0,0 +1,139 @@
+// The scroll map section (M8, B-084): a pinned stage whose step follows the paragraph in view, with every state.
+import { useEffect, useRef, useState } from "react";
+import type { Board, Years } from "../data/types";
+import "./map.css";
+import { MapLegend } from "./MapLegend";
+import { MapStage } from "./MapStage";
+import { mapSteps } from "./steps";
+import { useMapData } from "./useMapData";
+
+export const ECOLOGICAL = "These are municipal patterns, not facts about any person or household.";
+export const REPO = "https://github.com/HMotaA/hugo-mota-portfolio";
+const N = new Intl.NumberFormat("en");
+const P2 = new Intl.NumberFormat("en", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
+
+/** The step of the entry most in view among those intersecting, or null when none is. */
+export function pickStep(entries: { isIntersecting: boolean; intersectionRatio: number; step: number }[]): number | null {
+  const seen = entries.filter((e) => e.isIntersecting);
+  if (seen.length === 0) return null;
+  return seen.reduce((a, b) => (b.intersectionRatio > a.intersectionRatio ? b : a)).step;
+}
+
+function FigureTables({ board, years }: { board: Board; years: Years }) {
+  return (
+    <div className="map-tables">
+      <table>
+        <caption>Households with someone abroad in 2018, by department (published municipalities)</caption>
+        <thead>
+          <tr>
+            <th scope="col">Department</th>
+            <th scope="col">Share of households (%)</th>
+            <th scope="col">Households with someone abroad</th>
+          </tr>
+        </thead>
+        <tbody>
+          {board.departamentos.map((d) => (
+            <tr key={d.id}>
+              <th scope="row">{d.nombre}</th>
+              <td>{P2.format(d.porcentaje)}</td>
+              <td>{N.format(d.hogares_emigrante)}</td>
+            </tr>
+          ))}
+        </tbody>
+      </table>
+      <table>
+        <caption>People still abroad in 2018, by year of leaving (all departments)</caption>
+        <thead>
+          <tr>
+            <th scope="col">Year of leaving</th>
+            <th scope="col">People</th>
+          </tr>
+        </thead>
+        <tbody>
+          {years.anios.map((a, i) => (
+            <tr key={a}>
+              <th scope="row">{a === "no_declarado" ? "Not declared" : a}</th>
+              <td>{years.nacional[i] === null ? "Hidden" : N.format(years.nacional[i] ?? 0)}</td>
+            </tr>
+          ))}
+        </tbody>
+      </table>
+    </div>
+  );
+}
+
+export function ScrollMap({ base }: { base: string }) {
+  const { state, retry } = useMapData(base);
+  const [step, setStep] = useState(1);
+  const [table, setTable] = useState(false);
+  const steps = useRef<HTMLOListElement>(null);
+  const ready = state.status === "ready";
+  useEffect(() => {
+    const list = steps.current;
+    if (!ready || !list || typeof IntersectionObserver === "undefined") return;
+    const io = new IntersectionObserver(
+      (entries) => {
+        const s = pickStep(
+          entries.map((e) => ({
+            isIntersecting: e.isIntersecting,
+            intersectionRatio: e.intersectionRatio,
+            step: Number((e.target as HTMLElement).dataset.step),
+          })),
+        );
+        if (s !== null) setStep(s);
+      },
+      { threshold: [0.25, 0.5, 0.75] },
+    );
+    for (const el of list.querySelectorAll("li[data-step]")) io.observe(el);
+    return () => io.disconnect();
+  }, [ready]);
+  return (
+    <section id="map" className="scroll-map" aria-labelledby="map-heading">
+      <h2 id="map-heading">Where and when</h2>
+      {state.status === "loading" ? (
+        <div className="map-placeholder" role="status">
+          Loading the map
+        </div>
+      ) : null}
+      {state.status === "empty" ? (
+        <p className="map-message">
+          The map data is missing from this build, so the map cannot be drawn. The tables behind it are in the{" "}
+          <a href={REPO}>project repository</a>.
+        </p>
+      ) : null}
+      {state.status === "error" ? (
+        <div className="map-message" role="alert">
+          <p>The map data did not load.</p>
+          <button type="button" onClick={retry}>
+            Retry
+          </button>
+        </div>
+      ) : null}
+      {state.status === "ready" ? (
+        <>
+          <div className="map-body">
+            <div className="map-pin">
+              <MapStage shapes={state.data.shapes} board={state.data.board} years={state.data.years} step={step} />
+              <MapLegend board={state.data.board} step={step} />
+            </div>
+            <ol className="map-steps" ref={steps}>
+              {mapSteps(state.data.board, state.data.years).map((s) => (
+                <li key={s.n} data-step={s.n} aria-current={s.n === step ? "step" : undefined}>
+                  <h3>{s.heading}</h3>
+                  <p>{s.text}</p>
+                </li>
+              ))}
+            </ol>
+          </div>
+          <button type="button" aria-expanded={table} aria-controls="map-table" onClick={() => setTable((t) => !t)}>
+            {table ? "Hide the figures" : "Show the figures as a table"}
+          </button>
+          <div id="map-table" hidden={!table}>
+            {table ? <FigureTables board={state.data.board} years={state.data.years} /> : null}
+          </div>
+        </>
+      ) : null}
+      <p className="ecological">{ECOLOGICAL}</p>
+    </section>
+  );
+}
diff --git a/site/src/map/map.css b/site/src/map/map.css
new file mode 100644
index 0000000..1607d5c
--- /dev/null
+++ b/site/src/map/map.css
@@ -0,0 +1,125 @@
+/* The scroll map (M8, B-084): tokens only. The stage pins while the step paragraphs scroll past it. */
+.scroll-map {
+  padding-block: var(--space-chapter);
+}
+
+/* Wide screens: the stage pins on the left while the steps scroll on the right. */
+.map-body {
+  display: grid;
+  grid-template-columns: minmax(0, 2fr) minmax(16rem, 1fr);
+  gap: var(--space-xl);
+  align-items: start;
+}
+
+.map-pin {
+  position: sticky;
+  top: 0;
+  background: var(--surface);
+  z-index: 1;
+}
+
+.map-stage {
+  display: block;
+  width: 100%;
+  height: auto;
+}
+
+.map-placeholder {
+  aspect-ratio: 1000 / 640;
+  display: grid;
+  place-items: center;
+  background: var(--surface-2);
+  color: var(--ink-muted);
+}
+
+.map-legend {
+  font-family: var(--font-small-family);
+  font-size: var(--font-small-size);
+  color: var(--ink-muted);
+}
+
+.map-legend-bands {
+  display: flex;
+  flex-wrap: wrap;
+  gap: var(--space-xs) var(--space-md);
+  list-style: none;
+  padding: 0;
+  margin: var(--space-xs) 0;
+}
+
+.map-legend-swatch {
+  display: inline-block;
+  width: 0.875rem;
+  height: 0.875rem;
+  margin-inline-end: var(--space-sm);
+  vertical-align: -0.125rem;
+}
+
+.map-steps {
+  list-style: none;
+  padding: 0;
+  position: relative;
+  z-index: 2;
+}
+
+.map-steps > li {
+  min-height: 70vh;
+  max-width: var(--space-measure);
+  padding: var(--space-md);
+  background: var(--surface);
+  border-inline-start: var(--space-focus-ring-width) solid var(--rule);
+}
+
+.map-steps > li[aria-current="step"] {
+  border-inline-start-color: var(--accent);
+}
+
+.map-tables table {
+  border-collapse: collapse;
+  margin-block: var(--space-md);
+  font-family: var(--font-data-family);
+  font-size: var(--font-data-size);
+}
+
+.map-tables th,
+.map-tables td {
+  padding: var(--space-xs) var(--space-sm);
+  border-bottom: 1px solid var(--grid);
+  text-align: start;
+}
+
+.map-tables td {
+  text-align: end;
+}
+
+/* Below breakpoint-sticky (820px; custom properties cannot be used in media queries): one column, the steps scroll
+   over the pinned stage. */
+@media (max-width: 820px) {
+  .map-body {
+    display: block;
+  }
+
+  /* The panels are see-through; only the text box covers the map, at the bottom of the screen. */
+  .map-steps > li {
+    min-height: 90vh;
+    display: flex;
+    flex-direction: column;
+    justify-content: flex-end;
+    padding: 0;
+    background: none;
+    border-inline-start: 0;
+    pointer-events: none;
+  }
+
+  .map-steps > li > h3,
+  .map-steps > li > p {
+    margin: 0;
+    padding: var(--space-sm) var(--space-md);
+    background: var(--surface);
+    pointer-events: auto;
+  }
+
+  .map-steps > li[aria-current="step"] > h3 {
+    border-inline-start: var(--space-focus-ring-width) solid var(--accent);
+  }
+}
```

Reference ran: `npm --prefix site run check` (typecheck, lint, 76 of 76 tests, build), 2026-12-19.

## Known pitfalls
- Copy the CSS in this order: the `@media` block must stay last.
- No colour literal anywhere; colours are CSS variables, as written.
- Both files end with exactly one newline (lint checks the TypeScript one).

## How to work
- Create both files with the write tool. Run commands from the current folder; don't `cd`. Keep your reasoning
  short.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only create `site/src/map/ScrollMap.tsx` and `site/src/map/map.css`; no other file, inside or outside the repo.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/scroll-map.test.tsx`
