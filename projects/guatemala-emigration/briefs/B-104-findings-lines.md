# Brief B-104: the sentence of each finding (exact-code brief, one edit)

## Goal
Edit `site/src/findings/words.ts` exactly as below. The tests in `site/tests/findings-lines.test.tsx` must pass. Do
not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/findings/words.ts`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`** or any other file. Never install anything.

## Context
M8, the short findings after the desk, part 2 of 3. This brief adds one function per finding that builds its
sentences from `data/hallazgos.json`: the two municipal types, the prediction verdict, the Part 4 yearly rate, the
remittance share and the 2002 readers. Every verdict word comes from the data, so a changed report changes the words.

## The edits (new files: every line after `+`; edits: the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/findings/words.ts b/site/src/findings/words.ts
index 0327baa..069e6ed 100644
--- a/site/src/findings/words.ts
+++ b/site/src/findings/words.ts
@@ -1,7 +1,7 @@
 // Words for the short findings after the desk (M8, B-103 and B-104): every number and every verdict is computed here
 // from data/hallazgos.json, so a changed report changes the words with it. A number the export already rounded to three
 // significant digits is shown as stored, never rounded again (B-101a: rounding twice turned 3.05 into 3.03).
-import type { FindingHolds } from "../data/types";
+import type { Findings, FindingHolds } from "../data/types";
 
 export const DOCS = "https://github.com/HMotaA/hugo-mota-portfolio/blob/feat/guatemala-emigration/projects/guatemala-emigration/docs";
 export const HOLM_LEVEL = 0.05;
@@ -75,3 +75,56 @@ export function oddsWords(r: FindingHolds): string {
   const [lo, hi] = r.razon_odds_ic;
   return `${r.razon_odds} (${lo} to ${hi})`;
 }
+
+const count = new Intl.NumberFormat("en-US");
+
+/** The types finding: the shares by type, then the inputs that set them apart. */
+export function typesLines(f: Findings["tipos"]): [string, string, string] {
+  const byShare = [...f.grupos].sort((a, b) => b.cuota - a.cuota);
+  const shares = byShare
+    .map((g) => `type ${g.tipo} (${g.municipios} municipalities): ${storedPct(g.cuota)}, 95% interval ${storedPct(g.ic[0])} to ${storedPct(g.ic[1])}`)
+    .join("; ");
+  const lead = `The ${f.municipios} development municipalities fall into ${f.k} types by their 2002 conditions. Households with someone who left in 2008–2018: ${shares}.`;
+  const diffs = f.diferencias
+    .map((d) => `${INPUT_WORDS[d.entrada] ?? d.entrada} (${signed(d.tipo_2)} against ${signed(d.tipo_1)} standard deviations)`)
+    .join(", ");
+  const apart = `Type 2 differs from type 1 most in ${diffs}.`;
+  const grade = f.estable
+    ? "Stable by the pre-registered rule."
+    : "Unstable by the pre-registered rule: a finer split fits better but does not reproduce, so read the two types as a rough split.";
+  return [lead, apart, grade];
+}
+
+/** The prediction finding: whether any model beat the earlier-emigration baseline, and the best gain. */
+export function predictionLines(p: Findings["prediccion"]): [string, string] {
+  const verdict = p.supera
+    ? `At least one of the ${p.modelos} models beat the baseline that uses only earlier emigration.`
+    : `None of the ${p.modelos} models beat the baseline that uses only earlier emigration.`;
+  const best = `The best, ${MODEL_WORDS[p.mejor] ?? p.mejor}, cut the mean absolute error by ${signed(p.mejora)} percentage points (95% interval ${signed(p.ic[0])} to ${signed(p.ic[1])}); the rule needed at least 0.5 with the interval above zero.`;
+  return [verdict, best];
+}
+
+/** The Part 4 finding: the yearly rate of leaving in 2008–2017, with its counts. */
+export function part4Line(p: Findings["parte4"]): string {
+  const rate = pct(p.eventos / p.persona_anios);
+  return `People in the 18 development departments in 2008–2017 left at about ${rate} a year, and were still abroad in 2018: ${count.format(p.eventos)} departures in ${count.format(p.persona_anios)} person-years. The rates by trait come from a ${WINNER_WORDS[p.ganador] ?? p.ganador}, the only model of the bake-off inside its calibration limits.`;
+}
+
+/** The remittance finding: the national share, its base, and how many municipalities are published. */
+export function remittanceLine(r: Findings["remesas"]): string {
+  const base = r.hogares_si + r.hogares_no;
+  return `${pct(r.hogares_si / base)} of households reported receiving remittances in 2018: ${count.format(r.hogares_si)} of the ${count.format(base)} that answered. Municipal shares pass the publication rule in ${r.municipios_mostrados} of ${r.municipios} municipalities. Measured in 2018, so this is described, never used as an input.`;
+}
+
+/** The 2002 readers finding: each reader's error with its upper bound, then whether any meets the bar alone. */
+export function readerLines(readers: Findings["lectores"]): [string, string] {
+  const each = readers
+    .map((r) => `${READER_WORDS[r.lector] ?? r.lector} misread ${count.format(r.errores)} of ${count.format(r.celdas)} cells (${pct(r.errores / r.celdas)}, upper bound ${storedPct(r.superior)})`)
+    .join("; ");
+  const meets = readers.filter((r) => r.errores / r.celdas <= READ_BAR.error && r.superior <= READ_BAR.upper).length;
+  const bar =
+    meets === 0
+      ? "Neither meets the pre-registered bar on its own (error at most 0.5%, upper bound at most 1.0%): the readers help, but a person still checks."
+      : `${meets} of ${readers.length} meet the pre-registered bar on their own (error at most 0.5%, upper bound at most 1.0%).`;
+  return [`Two AI readers read the scanned 2002 report cell by cell. ${each}.`, bar];
+}
```

Reference ran: `npm --prefix site run check` (169 of 169 tests, build) and `npm --prefix site run e2e` (23 of 23, 1 skipped by
design: the phone-only test at 1440 px), 2026-12-20.

## Known pitfalls
- The type import gains `Findings`: `import type { Findings, FindingHolds } from "../data/types";`.
- `const count` sits after `oddsWords`, before the new functions, after a blank line.
- The dashes in 2008–2018 and 2008–2017 are U+2013 (–).
- Copy every line exactly, comments included; keep the final newline.

## How to work
- Small, targeted edits with the edit tool; never rewrite the file. Run commands from the current folder; don't `cd`.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only edit `site/src/findings/words.ts`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/findings-lines.test.tsx`
