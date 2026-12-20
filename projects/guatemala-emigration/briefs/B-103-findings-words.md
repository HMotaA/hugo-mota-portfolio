# Brief B-103: the findings' number words and what holds (exact-code brief, one new file, one edit)

## Goal
Create `site/src/findings/words.ts` and edit `site/src/data/types.ts` exactly as below. The tests in
`site/tests/findings-words.test.tsx` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/data/types.ts`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`** or any other file. Never install anything.

## Context
M8, the short findings after the desk, part 1 of 3. This brief adds the data types for `data/hallazgos.json`, the
labels, and the words for numbers and for the "What holds" table: a rate from two counts is rounded once; a number the
export already rounded is shown as stored, never rounded again. The next briefs add the sentence of each finding, then
the component.

## The edits (new files: every line after `+`; edits: the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/data/types.ts b/site/src/data/types.ts
index aeb1ff6..3a0f7a0 100644
--- a/site/src/data/types.ts
+++ b/site/src/data/types.ts
@@ -83,3 +83,43 @@ export interface Desk {
   nota: string;
   respuestas: DeskAnswer[];
 }
+
+export interface FindingType {
+  tipo: number;
+  municipios: number;
+  cuota: number;
+  ic: [number, number];
+}
+
+export interface FindingHolds {
+  termino: string;
+  estimado: number;
+  ic: [number, number];
+  razon_odds: number;
+  razon_odds_ic: [number, number];
+  holm: number;
+  z_espacial: number;
+  lecturas: [number, number];
+}
+
+export interface FindingReader {
+  lector: string;
+  celdas: number;
+  errores: number;
+  superior: number;
+}
+
+export interface Findings {
+  tipos: {
+    k: number;
+    estable: boolean;
+    municipios: number;
+    grupos: FindingType[];
+    diferencias: { entrada: string; tipo_1: number; tipo_2: number }[];
+  };
+  se_sostiene: FindingHolds[];
+  prediccion: { modelos: number; mejor: string; mejora: number; ic: [number, number]; supera: boolean };
+  parte4: { eventos: number; persona_anios: number; ganador: string };
+  remesas: { hogares_si: number; hogares_no: number; municipios: number; municipios_mostrados: number };
+  lectores: FindingReader[];
+}
diff --git a/site/src/findings/words.ts b/site/src/findings/words.ts
new file mode 100644
index 0000000..0327baa
--- /dev/null
+++ b/site/src/findings/words.ts
@@ -0,0 +1,77 @@
+// Words for the short findings after the desk (M8, B-103 and B-104): every number and every verdict is computed here
+// from data/hallazgos.json, so a changed report changes the words with it. A number the export already rounded to three
+// significant digits is shown as stored, never rounded again (B-101a: rounding twice turned 3.05 into 3.03).
+import type { FindingHolds } from "../data/types";
+
+export const DOCS = "https://github.com/HMotaA/hugo-mota-portfolio/blob/feat/guatemala-emigration/projects/guatemala-emigration/docs";
+export const HOLM_LEVEL = 0.05;
+export const Z_95 = 1.96;
+// The pre-registered reading bar (docs/prereg-extraction.md, H1): error at most 0.5%, upper bound at most 1.0%.
+export const READ_BAR = { error: 0.005, upper: 0.01 };
+
+export const INPUT_WORDS: Record<string, string> = {
+  Services: "services",
+  Housing: "poor housing",
+  Education: "education",
+  Farm: "farm work",
+  Labour: "labour-market activity",
+  Age: "household size",
+  Urban__urbana: "urban share",
+  Identity__maya: "Maya share",
+  Identity__idioma_maya: "Mayan-language share",
+  dist_capital_km: "distance to the capital",
+  dist_frontera_mx_km: "distance to the Mexican border",
+};
+export const HOLDS_WORDS: Record<string, string> = {
+  Urban__urbana: "Urban share, within departments",
+  emig_previa_1992_2002_pct: "Earlier emigration 1992–2002, between the 18 departments",
+  Education: "Education, within departments",
+  dist_frontera_mx_km: "Distance to the Mexican border, within departments",
+};
+export const MODEL_WORDS: Record<string, string> = {
+  a: "the national mean (a)",
+  c: "the multilevel model with a spatial term (c)",
+  d: "gradient boosting (d)",
+  e: "the Gaussian process (e)",
+  e_lineal: "the Gaussian process with earlier emigration as its linear mean (e)",
+};
+export const WINNER_WORDS: Record<string, string> = {
+  logistica: "logistic regression",
+  boosting: "gradient boosting",
+  mlp: "the neural-network ensemble",
+};
+export const READER_WORDS: Record<string, string> = { qwen: "Qwen", claude_blind: "Claude (reading blind)" };
+
+/** A rate computed here from two counts, as a percent with two decimals: 126202 / 78047224 gives "0.16%". */
+export function pct(x: number): string {
+  return `${(x * 100).toFixed(2)}%`;
+}
+
+/** A stored share (three significant digits) as a percent with the same digits: 0.0603 gives "6.03%". */
+export function storedPct(x: number): string {
+  return `${(x * 100).toPrecision(3)}%`;
+}
+
+/** A stored number as written, with a sign and a true minus sign: -0.135 gives "−0.135", 1.15 gives "+1.15". */
+export function signed(x: number): string {
+  return `${x < 0 ? "−" : "+"}${Math.abs(x)}`;
+}
+
+/** Whether a stable row survives both later checks: Holm across the 12 coefficients and the spatial term. */
+export function holdsEverywhere(r: FindingHolds): boolean {
+  return r.holm < HOLM_LEVEL && Math.abs(r.z_espacial) >= Z_95;
+}
+
+/** The line under the table: which rows hold under every check, named in table order. */
+export function everyCheckLine(rows: FindingHolds[]): string {
+  const names = rows.filter(holdsEverywhere).map((r) => (HOLDS_WORDS[r.termino] ?? r.termino).split(",")[0] ?? "");
+  if (names.length === 0) return "None of them holds under every check.";
+  if (names.length === 1) return `Only ${(names[0] ?? "").toLowerCase()} holds under every check.`;
+  return `${names.join(", ")} hold under every check.`;
+}
+
+/** The odds ratio and its interval as stored: "0.746 (0.649 to 0.858)". */
+export function oddsWords(r: FindingHolds): string {
+  const [lo, hi] = r.razon_odds_ic;
+  return `${r.razon_odds} (${lo} to ${hi})`;
+}
```

Reference ran: `npm --prefix site run check` (164 of 164 tests, build) and `npm --prefix site run e2e` (23 of 23, 1 skipped by
design: the phone-only test at 1440 px), 2026-12-20.

## Known pitfalls
- Create the folder `site/src/findings/` for the new file.
- The new types go at the end of `types.ts`, after a blank line.
- The minus sign in `signed` is U+2212 (−), not a hyphen; the dash in 1992–2002 is U+2013 (–).
- Some labels are not used yet; the next brief uses them. Keep them exported.
- Copy every line exactly, comments included; keep each file's final newline.

## How to work
- Create the new file with the file-writing tool; edit `types.ts` with small targeted edits, never rewriting it. Run
  commands from the current folder; don't `cd`.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only create `site/src/findings/words.ts`; only edit `site/src/data/types.ts`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/findings-words.test.tsx`
