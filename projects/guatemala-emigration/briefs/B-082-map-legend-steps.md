# Brief B-082: the scroll map's step text and legend (exact-code brief, two new files)

## Goal
Create `site/src/map/steps.ts` and `site/src/map/MapLegend.tsx` with exactly the code below. The tests in
`site/tests/map-legend.test.tsx` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/tests/map-legend.test.tsx`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `site/public/`, `site/design/`** or any other file. The
  new files import the types `Board` and `Years` from `site/src/data/types.ts` and `bandFill` from
  `site/src/map/geometry.ts` (both already written and tested); do not open or change them. Never install anything.

## Context
M8, the scroll map. `steps.ts` builds the four step paragraphs from the site data, so no number on the page is typed
by hand. `MapLegend` shows the fill's five bands with their unit and base, the national share, and from step 2 a
line legend that says the last year is partial.

## The new files (copy exactly; the lines after each `+`)
```diff
diff --git a/site/src/map/steps.ts b/site/src/map/steps.ts
new file mode 100644
index 0000000..11f7b67
--- /dev/null
+++ b/site/src/map/steps.ts
@@ -0,0 +1,55 @@
+// The scroll map's step text (M8, B-082), built from the site data so no number is typed.
+import type { Board, Years } from "../data/types";
+
+export interface MapStep {
+  n: number;
+  heading: string;
+  text: string;
+}
+
+const P2 = new Intl.NumberFormat("en", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
+const P1 = new Intl.NumberFormat("en", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
+const N = new Intl.NumberFormat("en");
+const LATE_FROM = 2013;
+
+/** Year label and count for each shown national year, the undeclared bin left out. */
+function declared(years: Years): [string, number][] {
+  return years.anios.flatMap((a, i) => {
+    const v = years.nacional[i];
+    return a !== "no_declarado" && v !== null && v !== undefined ? [[a, v] as [string, number]] : [];
+  });
+}
+
+/** The four steps of the scroll map, each a heading and one paragraph from the data. */
+export function mapSteps(board: Board, years: Years): MapStep[] {
+  const [a, b, c] = board.departamentos;
+  const pct = (p: number) => `${P2.format(p)}%`;
+  const dec = declared(years);
+  const total = dec.reduce((s, [, v]) => s + v, 0);
+  const late = dec.filter(([y]) => Number(y) >= LATE_FROM).reduce((s, [, v]) => s + v, 0);
+  const peak = dec.reduce((m, x) => (x[1] > m[1] ? x : m), ["", -1] as [string, number]);
+  const nd = years.nacional[years.anios.indexOf("no_declarado")] ?? null;
+  const ndText = nd === null ? "" : ` ${N.format(nd)} people have no declared year.`;
+  return [
+    {
+      n: 1,
+      heading: "Where",
+      text: `${a?.nombre ?? ""} leads: ${pct(a?.porcentaje ?? 0)} of its households had someone abroad in 2018, against ${pct(board.nacional.porcentaje)} nationally. The shade is each department's share of households, from published municipalities only.`,
+    },
+    {
+      n: 2,
+      heading: "When they left",
+      text: `Each line runs from a department to the year its emigrants left, weighted by people. Of the ${N.format(total)} still abroad in 2018 with a declared year, ${P1.format((100 * late) / (total || 1))}% left in ${LATE_FROM} to 2018. The census does not record where they went.`,
+    },
+    {
+      n: 3,
+      heading: "The highest shares",
+      text: `${a?.nombre ?? ""} ${pct(a?.porcentaje ?? 0)}, ${b?.nombre ?? ""} ${pct(b?.porcentaje ?? 0)} and ${c?.nombre ?? ""} ${pct(c?.porcentaje ?? 0)} of households had someone abroad in 2018.`,
+    },
+    {
+      n: 4,
+      heading: "Year by year",
+      text: `The largest year is ${peak[0]}, with ${N.format(peak[1])} people still abroad in 2018. Earlier years count only those who had not returned by 2018, so they are undercounted by design, and 2018 covers part of the year.${ndText}`,
+    },
+  ];
+}
diff --git a/site/src/map/MapLegend.tsx b/site/src/map/MapLegend.tsx
new file mode 100644
index 0000000..2b1d71b
--- /dev/null
+++ b/site/src/map/MapLegend.tsx
@@ -0,0 +1,46 @@
+// The scroll map's legend (M8, B-082): the five fill bands with their unit and base, and the lines from step 2.
+import type { Board } from "../data/types";
+import { bandFill } from "./geometry";
+
+const P2 = new Intl.NumberFormat("en", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
+const P0 = new Intl.NumberFormat("en", { maximumFractionDigits: 1 });
+
+/** Labels for the bands cut at `cortes`: under the first, each "x% to under y%", then "z% or more". */
+export function bandLabels(cortes: number[]): string[] {
+  const f = (v: number) => `${P0.format(v)}%`;
+  const first = cortes[0];
+  const last = cortes.at(-1);
+  if (first === undefined || last === undefined) return [];
+  return [
+    `Under ${f(first)}`,
+    ...cortes.slice(1).map((c, i) => `${f(cortes[i] ?? 0)} to under ${f(c)}`),
+    `${f(last)} or more`,
+  ];
+}
+
+interface Props {
+  board: Board;
+  step: number;
+}
+
+export function MapLegend({ board, step }: Props) {
+  return (
+    <div className="map-legend">
+      <p className="map-legend-title">Households with someone abroad in 2018 (%), published municipalities</p>
+      <ol className="map-legend-bands">
+        {bandLabels(board.cortes).map((label, i) => (
+          <li key={label}>
+            <span className="map-legend-swatch" style={{ background: bandFill(i + 1) }} aria-hidden="true" />
+            {label}
+          </li>
+        ))}
+      </ol>
+      <p className="map-legend-national">National: {P2.format(board.nacional.porcentaje)}%</p>
+      {step >= 2 ? (
+        <p className="map-legend-lines">
+          Lines: people still abroad in 2018, by year of leaving; width by count. 2018 covers part of the year.
+        </p>
+      ) : null}
+    </div>
+  );
+}
```

Reference ran: `npm --prefix site run check` (typecheck, lint, 56 of 56 tests, build), 2026-12-19.

## Known pitfalls
- No colour literal anywhere: the swatches use `bandFill`, as written.
- Keep every `?? ""`, `?? 0` and `?? null` as written; no non-null assertion.
- Both files end with exactly one newline (lint fails otherwise).

## How to work
- Create both files with the write tool. Run commands from the current folder; don't `cd`. Keep your reasoning
  short.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only create `site/src/map/steps.ts` and `site/src/map/MapLegend.tsx`; no other file, inside or outside the repo.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/map-legend.test.tsx`
