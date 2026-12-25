# Brief B-131: findings sentences a cold reader could misread (exact-code brief, edits to 3 files)

## Goal
Edit `site/src/findings/words.ts`, `site/src/findings/FindingsList.tsx`, `site/src/findings/Findings.tsx` exactly as below. The tests must pass:
`site/tests/findings-lines.test.tsx`, `site/tests/findings-list.test.tsx`, `site/tests/findings.test.tsx`. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/findings/words.ts`
- `site/src/findings/FindingsList.tsx`
- `site/src/findings/Findings.tsx`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `results/`, `site/public/`** or any other file.
  Never install anything.

## Context
A cold review of the corrected findings found four sentences that could still mislead: the one method that was tried
read as every possible way of sorting, two intervals that do not overlap sat beside a sentence saying the gap could
be chance, the detectable gain read as a window, and figures computed after the results were not labelled. This brief
rewrites them and explains the two table checks in plain words.

## The edits (the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/findings/Findings.tsx b/site/src/findings/Findings.tsx
index cdeb1de..dbd5a78 100644
--- a/site/src/findings/Findings.tsx
+++ b/site/src/findings/Findings.tsx
@@ -11,7 +11,7 @@ export const FINDINGS_PATH = "data/hallazgos.json";
 export const BLANK_FINDINGS = 6;
 export const LEAD =
   "Six more findings, each with its number, its interval where it has one, and how firm it is by the rules written " +
-  "before the results. Each links to the document it comes from.";
+  "before the results and the checks run after them. Each links to the document it comes from.";
 
 /** The findings section: the six findings once loaded, outlines while loading, a message otherwise. */
 export function Findings({ base }: { base: string }) {
diff --git a/site/src/findings/FindingsList.tsx b/site/src/findings/FindingsList.tsx
index 17c4e3f..fa59c3a 100644
--- a/site/src/findings/FindingsList.tsx
+++ b/site/src/findings/FindingsList.tsx
@@ -41,12 +41,16 @@ export function FindingsList({ data }: { data: Findings }) {
       <Finding
         title="What holds"
         lines={[
-          "Four 2002 conditions met the pre-registered rule: an interval that excludes zero, and the same sign in at least 80% of 200 refits that each leave out 3 departments. Two later checks narrow them.",
+          "Four 2002 conditions met the pre-registered rule: an interval that excludes zero, and the same sign in at least 80% of 200 refits that each leave out 3 departments. Checks run after the results narrow them.",
+          "Holm corrects for testing 12 conditions at once. The spatial term lets neighbouring municipalities resemble each other, with neighbours drawn in two ways.",
         ]}
         doc="results-part2.md"
       >
         <table className="findings-table">
-          <caption>The four associations, per standard deviation of each condition</caption>
+          <caption>
+            The four associations, per standard deviation of each condition: 58.8 km for the border distance, 26.7 points
+            for urban share. Within a department both usually differ by less.
+          </caption>
           <thead>
             <tr>
               <th scope="col">Condition</th>
diff --git a/site/src/findings/words.ts b/site/src/findings/words.ts
index 7dfc8d8..7e500f2 100644
--- a/site/src/findings/words.ts
+++ b/site/src/findings/words.ts
@@ -111,16 +111,16 @@ export function typesTitle(f: Findings["tipos"]): string {
 export function typesLines(f: Findings["tipos"]): [string, string, string] {
   const byShare = [...f.grupos].sort((a, b) => b.cuota - a.cuota);
   const shares = byShare
-    .map((g) => `type ${g.tipo} (${g.municipios} municipalities): ${storedPct(g.cuota)}, 95% interval ${storedPct(g.ic[0])} to ${storedPct(g.ic[1])}`)
+    .map((g) => `type ${g.tipo} (${g.municipios} municipalities): ${storedPct(g.cuota)}`)
     .join("; ");
   const grade = f.estable
     ? `The ${f.municipios} development municipalities fall into ${f.k} types by their 2002 conditions, stable by the pre-registered rule.`
-    : `No way of sorting the ${f.municipios} development municipalities into types by their 2002 conditions passes the pre-registered rule. The rule's fallback, ${f.k} types, is shown only as a rough split.`;
+    : `No number of types of the ${f.municipios} development municipalities, by their 2002 conditions, passes the pre-registered rule. A split into ${f.k} types comes back when the data are resampled, but finer splits fit better and do not come back, so it is shown only as a rough split.`;
   const lead = `${grade} Households with someone who left in 2008–2018: ${shares}.`;
   const [low, high] = f.razon.ic;
-  const reading = low <= 1 && high >= 1 ? "so the gap could be chance" : "so the gap is more than chance";
+  const reading = low <= 1 && high >= 1 ? "so the data cannot rule out no gap" : "so chance alone is an unlikely explanation";
   const [higher, both] = f.razon.departamentos;
-  const ratio = `Type 2's share is ${f.razon.valor} times type 1's, but the 95% interval is ${low} to ${high} when whole departments are resampled, ${reading}. Type 2 is higher in ${higher} of the ${both} departments that have both types.`;
+  const ratio = `Type 2's share is ${f.razon.valor} times type 1's. With whole departments resampled (computed after the results), the 95% interval is ${low} to ${high}, ${reading}. Type 2 is higher in ${higher} of the ${both} departments that have both types.`;
   const diffs = f.diferencias
     .map((d) => `${INPUT_WORDS[d.entrada] ?? d.entrada} (${signed(d.tipo_2)} against ${signed(d.tipo_1)} standard deviations)`)
     .join(", ");
@@ -135,7 +135,7 @@ export function predictionLines(p: Findings["prediccion"]): [string, string, str
     : `None of the ${p.modelos} models beat the baseline that uses only earlier emigration.`;
   const best = `The best, ${MODEL_WORDS[p.mejor] ?? p.mejor}, had an estimated gain in mean absolute error of ${signed(p.mejora)} percentage points (95% interval ${signed(p.ic[0])} to ${signed(p.ic[1])}); the rule needed at least 0.5 with the interval above zero.`;
   const [least, most] = p.detecta;
-  const power = `With 18 departments, that rule could reliably find only gains of ${least.toFixed(2)} to ${most.toFixed(2)} points, depending on the model. A smaller gain could exist and go unseen.`;
+  const power = `With 18 departments, a gain had to be at least ${least.toFixed(2)} to ${most.toFixed(2)} points, depending on the model, to be found 4 times in 5 (computed after the results). A smaller gain could exist and go unseen.`;
   return [verdict, best, power];
 }
 
```

## How to work
- Small, targeted edits with the edit tool; never rewrite a whole file. Copy the lines exactly, spaces included.
- Run commands from the current folder; don't `cd`.
- In the diff, a leading `+`, `-` or space is the diff's own mark, not part of the line.

## Rules
- Only edit `site/src/findings/words.ts`, `site/src/findings/FindingsList.tsx`, `site/src/findings/Findings.tsx`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/findings-lines.test.tsx tests/findings-list.test.tsx tests/findings.test.tsx`

Reference ran: `npm --prefix site run check` (206 of 206) and `npm --prefix site run e2e` (32 of 32 run, 1 skipped by design), 2026-12-24.
