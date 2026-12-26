# Brief B-127: findings say no more than their numbers (exact-code brief, edits to 3 files)

## Goal
Edit `site/src/data/types.ts`, `site/src/findings/words.ts`, `site/src/findings/FindingsList.tsx` exactly as below. The tests must pass:
`site/tests/findings-words.test.tsx`, `site/tests/findings-lines.test.tsx`, `site/tests/findings-list.test.tsx`, `site/tests/findings.test.tsx`. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/data/types.ts`
- `site/src/findings/words.ts`
- `site/src/findings/FindingsList.tsx`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `results/`, `site/public/`** or any other file.
  Never install anything.

## Context
The final review found findings sentences that said more than the numbers do. Municipalities do not fall into stable 
types, the gap between the two types could be chance, one row holds on only one of two neighbour graphs, and one row 
was never in the reading-error simulation. This brief changes the words and adds the four fields the export now 
carries. Site code only; every number comes from the data file.

## The edits (the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/data/types.ts b/site/src/data/types.ts
index 3a0f7a0..622d25d 100644
--- a/site/src/data/types.ts
+++ b/site/src/data/types.ts
@@ -99,6 +99,7 @@ export interface FindingHolds {
   razon_odds_ic: [number, number];
   holm: number;
   z_espacial: number;
+  z_espacial_knn5: number;
   lecturas: [number, number];
 }
 
@@ -116,10 +117,11 @@ export interface Findings {
     municipios: number;
     grupos: FindingType[];
     diferencias: { entrada: string; tipo_1: number; tipo_2: number }[];
+    razon: { valor: number; ic: [number, number]; departamentos: [number, number] };
   };
   se_sostiene: FindingHolds[];
-  prediccion: { modelos: number; mejor: string; mejora: number; ic: [number, number]; supera: boolean };
-  parte4: { eventos: number; persona_anios: number; ganador: string };
+  prediccion: { modelos: number; mejor: string; mejora: number; ic: [number, number]; supera: boolean; detecta: [number, number] };
+  parte4: { eventos: number; persona_anios: number; ganador: string; urbana_holm: number };
   remesas: { hogares_si: number; hogares_no: number; municipios: number; municipios_mostrados: number };
   lectores: FindingReader[];
 }
diff --git a/site/src/findings/FindingsList.tsx b/site/src/findings/FindingsList.tsx
index 871a118..17c4e3f 100644
--- a/site/src/findings/FindingsList.tsx
+++ b/site/src/findings/FindingsList.tsx
@@ -9,9 +9,12 @@ import {
   part4Line,
   predictionLines,
   readerLines,
+  readingWords,
   remittanceLine,
+  spatialWords,
   typesLines,
-  Z_95,
+  typesTitle,
+  urbanPeopleLine,
 } from "./words";
 
 /** One finding: its title, its lines, and the results document it comes from. */
@@ -34,7 +37,7 @@ function Finding({ title, lines, doc, children }: { title: string; lines: string
 export function FindingsList({ data }: { data: Findings }) {
   return (
     <div className="findings-list">
-      <Finding title="Two kinds of municipality" lines={typesLines(data.tipos)} doc="results-part3-municipios.md" />
+      <Finding title={typesTitle(data.tipos)} lines={typesLines(data.tipos)} doc="results-part3-municipios.md" />
       <Finding
         title="What holds"
         lines={[
@@ -49,7 +52,7 @@ export function FindingsList({ data }: { data: Findings }) {
               <th scope="col">Condition</th>
               <th scope="col">Odds ratio (95% interval)</th>
               <th scope="col">Holm, 12 coefficients</th>
-              <th scope="col">With a spatial term</th>
+              <th scope="col">With a spatial term, twice</th>
               <th scope="col">Reading error</th>
             </tr>
           </thead>
@@ -59,15 +62,14 @@ export function FindingsList({ data }: { data: Findings }) {
                 <th scope="row">{HOLDS_WORDS[r.termino] ?? r.termino}</th>
                 <td>{oddsWords(r)}</td>
                 <td>{r.holm < HOLM_LEVEL ? "holds" : "does not hold"}</td>
-                <td>{Math.abs(r.z_espacial) >= Z_95 ? "holds" : "loses its signal"}</td>
-                <td>
-                  held in {r.lecturas[0]} of {r.lecturas[1]} readings
-                </td>
+                <td>{spatialWords(r)}</td>
+                <td>{readingWords(r)}</td>
               </tr>
             ))}
           </tbody>
         </table>
         <p className="findings-verdict">{everyCheckLine(data.se_sostiene)}</p>
+        <p>{urbanPeopleLine(data.parte4)}</p>
       </Finding>
       <Finding
         title="No model beat earlier emigration"
diff --git a/site/src/findings/words.ts b/site/src/findings/words.ts
index da3bfd6..7dfc8d8 100644
--- a/site/src/findings/words.ts
+++ b/site/src/findings/words.ts
@@ -6,6 +6,8 @@ import type { Findings, FindingHolds } from "../data/types";
 export const DOCS = "https://github.com/HMotaA/hugo-mota-portfolio/blob/feat/guatemala-emigration/projects/guatemala-emigration/docs";
 export const HOLM_LEVEL = 0.05;
 export const Z_95 = 1.96;
+// The one row whose only input was outside the reading-error simulation (docs/results-part2.md, Reading error).
+export const UNTESTED_READING = "emig_previa_1992_2002_pct";
 // The pre-registered reading bar (docs/prereg-extraction.md, H1): error at most 0.5%, upper bound at most 1.0%.
 export const READ_BAR = { error: 0.005, upper: 0.01 };
 
@@ -57,17 +59,39 @@ export function signed(x: number): string {
   return `${x < 0 ? "−" : "+"}${Math.abs(x)}`;
 }
 
-/** Whether a stable row survives both later checks: Holm across the 12 coefficients and the spatial term. */
+/** On how many of the two neighbour graphs (Delaunay, k = 5) the row keeps its signal once a spatial term is added. */
+export function graphsHeld(r: FindingHolds): number {
+  return [r.z_espacial, r.z_espacial_knn5].filter((z) => Math.abs(z) >= Z_95).length;
+}
+
+/** The spatial check in words: "holds", "holds on one of two graphs" or "loses its signal". */
+export function spatialWords(r: FindingHolds): string {
+  return ["loses its signal", "holds on one of two graphs", "holds"][graphsHeld(r)] ?? "";
+}
+
+/** The reading-error check in words; earlier emigration comes from a table the simulation left out. */
+export function readingWords(r: FindingHolds): string {
+  if (r.termino === UNTESTED_READING) return "not tested: its table was left out";
+  return `held in ${r.lecturas[0]} of ${r.lecturas[1]} readings`;
+}
+
+/** Whether a stable row survives both later checks: Holm across the 12 coefficients and the spatial term, twice. */
 export function holdsEverywhere(r: FindingHolds): boolean {
-  return r.holm < HOLM_LEVEL && Math.abs(r.z_espacial) >= Z_95;
+  return r.holm < HOLM_LEVEL && graphsHeld(r) === 2;
 }
 
-/** The line under the table: which rows hold under every check, named in table order. */
+/** The line under the table: which rows hold under every check in it, named in table order. */
 export function everyCheckLine(rows: FindingHolds[]): string {
   const names = rows.filter(holdsEverywhere).map((r) => (HOLDS_WORDS[r.termino] ?? r.termino).split(",")[0] ?? "");
-  if (names.length === 0) return "None of them holds under every check.";
-  if (names.length === 1) return `Only ${(names[0] ?? "").toLowerCase()} holds under every check.`;
-  return `${names.join(", ")} hold under every check.`;
+  if (names.length === 0) return "None of them holds under every check in this table.";
+  if (names.length === 1) return `Only ${(names[0] ?? "").toLowerCase()} holds under every check in this table.`;
+  return `${names.join(", ")} hold under every check in this table.`;
+}
+
+/** The urban share in Part 4's model of people: whether it survives a Holm adjustment there. */
+export function urbanPeopleLine(p: Findings["parte4"]): string {
+  const verdict = p.urbana_holm < HOLM_LEVEL ? "survives" : "does not survive";
+  return `In the later model of people (Part 4), urban share points the same way but ${verdict} a Holm adjustment (p = ${p.urbana_holm.toPrecision(2)}).`;
 }
 
 /** The odds ratio and its interval as stored: "0.746 (0.649 to 0.858)". */
@@ -78,30 +102,41 @@ export function oddsWords(r: FindingHolds): string {
 
 const count = new Intl.NumberFormat("en-US");
 
-/** The types finding: the shares by type, then the inputs that set them apart. */
+/** The types finding's title, from the pre-registered verdict. */
+export function typesTitle(f: Findings["tipos"]): string {
+  return f.estable ? "Kinds of municipality" : "No stable types of municipality";
+}
+
+/** The types finding: the verdict and the shares by type, their ratio, then the inputs that set them apart. */
 export function typesLines(f: Findings["tipos"]): [string, string, string] {
   const byShare = [...f.grupos].sort((a, b) => b.cuota - a.cuota);
   const shares = byShare
     .map((g) => `type ${g.tipo} (${g.municipios} municipalities): ${storedPct(g.cuota)}, 95% interval ${storedPct(g.ic[0])} to ${storedPct(g.ic[1])}`)
     .join("; ");
-  const lead = `The ${f.municipios} development municipalities fall into ${f.k} types by their 2002 conditions. Households with someone who left in 2008–2018: ${shares}.`;
+  const grade = f.estable
+    ? `The ${f.municipios} development municipalities fall into ${f.k} types by their 2002 conditions, stable by the pre-registered rule.`
+    : `No way of sorting the ${f.municipios} development municipalities into types by their 2002 conditions passes the pre-registered rule. The rule's fallback, ${f.k} types, is shown only as a rough split.`;
+  const lead = `${grade} Households with someone who left in 2008–2018: ${shares}.`;
+  const [low, high] = f.razon.ic;
+  const reading = low <= 1 && high >= 1 ? "so the gap could be chance" : "so the gap is more than chance";
+  const [higher, both] = f.razon.departamentos;
+  const ratio = `Type 2's share is ${f.razon.valor} times type 1's, but the 95% interval is ${low} to ${high} when whole departments are resampled, ${reading}. Type 2 is higher in ${higher} of the ${both} departments that have both types.`;
   const diffs = f.diferencias
     .map((d) => `${INPUT_WORDS[d.entrada] ?? d.entrada} (${signed(d.tipo_2)} against ${signed(d.tipo_1)} standard deviations)`)
     .join(", ");
   const apart = `Type 2 differs from type 1 most in ${diffs}.`;
-  const grade = f.estable
-    ? "Stable by the pre-registered rule."
-    : "Unstable by the pre-registered rule: a finer split fits better but does not reproduce, so read the two types as a rough split.";
-  return [lead, apart, grade];
+  return [lead, ratio, apart];
 }
 
-/** The prediction finding: whether any model beat the earlier-emigration baseline, and the best gain. */
-export function predictionLines(p: Findings["prediccion"]): [string, string] {
+/** The prediction finding: whether any model beat the baseline, the best gain, and the gain the rule could detect. */
+export function predictionLines(p: Findings["prediccion"]): [string, string, string] {
   const verdict = p.supera
     ? `At least one of the ${p.modelos} models beat the baseline that uses only earlier emigration.`
     : `None of the ${p.modelos} models beat the baseline that uses only earlier emigration.`;
   const best = `The best, ${MODEL_WORDS[p.mejor] ?? p.mejor}, had an estimated gain in mean absolute error of ${signed(p.mejora)} percentage points (95% interval ${signed(p.ic[0])} to ${signed(p.ic[1])}); the rule needed at least 0.5 with the interval above zero.`;
-  return [verdict, best];
+  const [least, most] = p.detecta;
+  const power = `With 18 departments, that rule could reliably find only gains of ${least.toFixed(2)} to ${most.toFixed(2)} points, depending on the model. A smaller gain could exist and go unseen.`;
+  return [verdict, best, power];
 }
 
 /** The Part 4 finding: the yearly rate of leaving in 2008–2017, with its counts. */
```

## How to work
- Small, targeted edits with the edit tool; never rewrite a whole file. Copy the lines exactly, spaces included.
- Run commands from the current folder; don't `cd`.
- In the diff, a leading `+`, `-` or space is the diff's own mark, not part of the line.

## Rules
- Only edit `site/src/data/types.ts`, `site/src/findings/words.ts`, `site/src/findings/FindingsList.tsx`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/findings-words.test.tsx tests/findings-lines.test.tsx tests/findings-list.test.tsx tests/findings.test.tsx`

Reference ran: `npm --prefix site run check` (204 of 204) and `npm --prefix site run e2e` (32 of 32 run, 1 skipped by design), 2026-12-24.
