# Brief B-109: copy fixes from the cold read (exact-code brief, four one-line edits)

## Goal
Edit `site/src/board/DepartureBoard.tsx`, `site/src/findings/FindingsList.tsx`, `site/src/findings/words.ts` and
`site/src/limits/Limits.tsx` exactly as below. The tests in `site/tests/board.test.tsx`, `site/tests/departures.test.tsx`,
`site/tests/findings-lines.test.tsx`, `site/tests/findings-list.test.tsx` and `site/tests/limits.test.tsx` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/board/DepartureBoard.tsx`
- `site/src/findings/FindingsList.tsx`
- `site/src/findings/words.ts`
- `site/src/limits/Limits.tsx`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`** or any other file. Never install anything.

## Context
M8, after a cold reader of the page (2026-12-20) flagged wording that says more than its numbers: "predicts as well
as any model" and "cut the error" for a gain whose interval includes zero; "the readers help" with no number behind
it; "rates by trait" that the page does not show; "every share is a lower bound" applied to shares it does not
cover; "test departments" never defined; and a national base that did not say it counts published municipalities
only. Each fix changes words only, never a number.

## The edits (new files: every line after `+`; edits: the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/board/DepartureBoard.tsx b/site/src/board/DepartureBoard.tsx
index 8a72ee6..c5c6100 100644
--- a/site/src/board/DepartureBoard.tsx
+++ b/site/src/board/DepartureBoard.tsx
@@ -24,7 +24,7 @@ export function nationalLine(board: Board): string {
   const n = board.nacional;
   return (
     `National rate: ${formatRate(n.porcentaje)} of households (${N.format(n.hogares_emigrante)} of ` +
-    `${N.format(n.hogares)}). Near means within ${N.format(board.cerca_puntos)} percentage point of it. ` +
+    `${N.format(n.hogares)} in published municipalities). Near means within ${N.format(board.cerca_puntos)} percentage point of it. ` +
     "A lower bound: households that left whole are not counted."
   );
 }
diff --git a/site/src/findings/FindingsList.tsx b/site/src/findings/FindingsList.tsx
index 284fe7b..871a118 100644
--- a/site/src/findings/FindingsList.tsx
+++ b/site/src/findings/FindingsList.tsx
@@ -70,7 +70,7 @@ export function FindingsList({ data }: { data: Findings }) {
         <p className="findings-verdict">{everyCheckLine(data.se_sostiene)}</p>
       </Finding>
       <Finding
-        title="Earlier emigration predicts as well as any model"
+        title="No model beat earlier emigration"
         lines={[
           ...predictionLines(data.prediccion),
           "The 4 test departments, opened once afterwards and not a clean holdout, question this finding.",
diff --git a/site/src/findings/words.ts b/site/src/findings/words.ts
index 069e6ed..da3bfd6 100644
--- a/site/src/findings/words.ts
+++ b/site/src/findings/words.ts
@@ -100,14 +100,14 @@ export function predictionLines(p: Findings["prediccion"]): [string, string] {
   const verdict = p.supera
     ? `At least one of the ${p.modelos} models beat the baseline that uses only earlier emigration.`
     : `None of the ${p.modelos} models beat the baseline that uses only earlier emigration.`;
-  const best = `The best, ${MODEL_WORDS[p.mejor] ?? p.mejor}, cut the mean absolute error by ${signed(p.mejora)} percentage points (95% interval ${signed(p.ic[0])} to ${signed(p.ic[1])}); the rule needed at least 0.5 with the interval above zero.`;
+  const best = `The best, ${MODEL_WORDS[p.mejor] ?? p.mejor}, had an estimated gain in mean absolute error of ${signed(p.mejora)} percentage points (95% interval ${signed(p.ic[0])} to ${signed(p.ic[1])}); the rule needed at least 0.5 with the interval above zero.`;
   return [verdict, best];
 }
 
 /** The Part 4 finding: the yearly rate of leaving in 2008–2017, with its counts. */
 export function part4Line(p: Findings["parte4"]): string {
   const rate = pct(p.eventos / p.persona_anios);
-  return `People in the 18 development departments in 2008–2017 left at about ${rate} a year, and were still abroad in 2018: ${count.format(p.eventos)} departures in ${count.format(p.persona_anios)} person-years. The rates by trait come from a ${WINNER_WORDS[p.ganador] ?? p.ganador}, the only model of the bake-off inside its calibration limits.`;
+  return `People in the 18 development departments in 2008–2017 left at about ${rate} a year, and were still abroad in 2018: ${count.format(p.eventos)} departures in ${count.format(p.persona_anios)} person-years. The yearly rates by trait, in the linked document, come from a ${WINNER_WORDS[p.ganador] ?? p.ganador}, the only model of the bake-off inside its calibration limits.`;
 }
 
 /** The remittance finding: the national share, its base, and how many municipalities are published. */
@@ -124,7 +124,7 @@ export function readerLines(readers: Findings["lectores"]): [string, string] {
   const meets = readers.filter((r) => r.errores / r.celdas <= READ_BAR.error && r.superior <= READ_BAR.upper).length;
   const bar =
     meets === 0
-      ? "Neither meets the pre-registered bar on its own (error at most 0.5%, upper bound at most 1.0%): the readers help, but a person still checks."
+      ? "Neither meets the pre-registered bar on its own (error at most 0.5%, upper bound at most 1.0%), so a person still checks the values."
       : `${meets} of ${readers.length} meet the pre-registered bar on their own (error at most 0.5%, upper bound at most 1.0%).`;
   return [`Two AI readers read the scanned 2002 report cell by cell. ${each}.`, bar];
 }
diff --git a/site/src/limits/Limits.tsx b/site/src/limits/Limits.tsx
index 4a1ea19..8981b11 100644
--- a/site/src/limits/Limits.tsx
+++ b/site/src/limits/Limits.tsx
@@ -7,9 +7,9 @@ export const PROJECT = DOCS.slice(0, -"/docs".length);
 export const LIMITS: readonly string[] = [
   "It describes municipal patterns, not facts about any person or household.",
   "It shows associations, not causes: no design here isolates what made people leave.",
-  "It counts households that still had someone at home in 2018. Households that left whole are not counted, so every share is a lower bound.",
+  "It counts households that still had someone at home in 2018. Households that left whole are not counted, so every share of households with someone abroad is a lower bound.",
   "Small places are hidden: a municipal figure needs at least 1,000 households and 10 with someone abroad.",
-  "The 4 test departments were opened before this work and are not a clean holdout for anything shown here.",
+  "The models were fitted on 18 development departments; 4 test departments were kept apart, but they were opened before this work, so they are not a clean holdout for anything shown here.",
   "Reading errors in the scanned 2002 report were simulated 200 times and none changed a model input; the simulation does not cover the department totals, the earlier-emigration table or readings not on record.",
 ];
 
```

Reference ran: `npm --prefix site run check` (192 of 192 tests, build) and `npm --prefix site run e2e` (29 of 29, 1 skipped by
design: the phone-only desk test at 1440 px), 2026-12-20.

## Known pitfalls
- Each change is inside an existing string or template literal: change only the words shown, keep the `${...}` parts as they are.
- Copy every line exactly; keep each file's final newline.

## How to work
- Edit with small targeted edits, never rewriting a file. Run commands from the current folder; don't `cd`.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only edit the four files named in the goal.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/board.test.tsx tests/departures.test.tsx tests/findings-lines.test.tsx tests/findings-list.test.tsx tests/limits.test.tsx`
