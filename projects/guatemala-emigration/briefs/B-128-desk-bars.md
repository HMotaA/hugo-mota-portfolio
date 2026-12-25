# Brief B-128: the desk names the bars it missed and shows an editor's note (exact-code brief, edits to 2 files)

## Goal
Edit `site/src/data/types.ts`, `site/src/desk/DeskTickets.tsx` exactly as below. The tests must pass:
`site/tests/desk-tickets.test.tsx`, `site/tests/desk.test.tsx`. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/data/types.ts`
- `site/src/desk/DeskTickets.tsx`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `results/`, `site/public/`** or any other file.
  Never install anything.

## Context
The desk said the assistant missed 4 of its 7 bars without naming them, and one recorded answer needs an editor's 
note. This brief names the missed bars from the data and shows the note under the recorded answer, which itself stays 
exactly as recorded.

## The edits (the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/data/types.ts b/site/src/data/types.ts
index 622d25d..e3aedb9 100644
--- a/site/src/data/types.ts
+++ b/site/src/data/types.ts
@@ -71,6 +71,7 @@ export interface DeskAnswer {
   kind: string;
   question: string;
   run: string;
+  nota_editor: string | null;
   refused: boolean;
   refusal_reason: string | null;
   closest_honest_answer: string | null;
@@ -81,6 +82,7 @@ export interface DeskAnswer {
 
 export interface Desk {
   nota: string;
+  barras_fallidas: string[];
   respuestas: DeskAnswer[];
 }
 
diff --git a/site/src/desk/DeskTickets.tsx b/site/src/desk/DeskTickets.tsx
index 1b9243a..071bdd8 100644
--- a/site/src/desk/DeskTickets.tsx
+++ b/site/src/desk/DeskTickets.tsx
@@ -24,6 +24,21 @@ export const SOURCE_KIND_WORDS: Record<DeskCitation["kind"], string> = {
   doc_section: "Study document",
 };
 
+export const BAR_WORDS: Record<string, string> = {
+  numeric_exact: "exact numbers",
+  citation: "right sources",
+  trap_recall: "refusing what it must refuse",
+  refusal_precision: "answering what it can answer",
+  suppressed: "no hidden counts",
+  wording_violations: "no wording violations",
+  schema_valid: "a valid answer format every time",
+};
+
+/** Items as a phrase: "a", "a and b", "a, b and c". */
+export function listWords(items: string[]): string {
+  return items.length < 2 ? items.join("") : `${items.slice(0, -1).join(", ")} and ${items.at(-1) ?? ""}`;
+}
+
 /** The run's missed bars from its note: "4 of 7 bars missed" gives [4, 7]; null when the note does not say. */
 export function missedBars(nota: string): [number, number] | null {
   const m = /(\d+) of (\d+) bars missed/.exec(nota);
@@ -34,7 +49,8 @@ export function missedBars(nota: string): [number, number] | null {
 export function deskLine(desk: Desk): string {
   const bars = missedBars(desk.nota);
   const run = `These ${desk.respuestas.length} answers were recorded from the one sealed run of the study's assistant`;
-  const missed = bars ? `, which missed ${bars[0]} of its ${bars[1]} bars` : "";
+  const names = listWords(desk.barras_fallidas.map((b) => BAR_WORDS[b] ?? b));
+  const missed = bars ? `, which missed ${bars[0]} of the ${bars[1]} bars set before it ran: ${names}` : "";
   return `${run}${missed}. They were chosen from the answers that passed every check, and each one is shown as recorded.`;
 }
 
@@ -44,7 +60,7 @@ export function sourceDetail(c: DeskCitation): string {
   return c.locator;
 }
 
-/** One recorded answer: badges, the answer, the refusal reason or the claims, and the sources. */
+/** One recorded answer: badges, the answer, any editor's note, the refusal reason or the claims, and the sources. */
 export function AnswerPanel({ answer }: { answer: DeskAnswer }) {
   return (
     <div className="desk-answer" id={`answer-${answer.qid}`}>
@@ -52,6 +68,7 @@ export function AnswerPanel({ answer }: { answer: DeskAnswer }) {
         <span className="badge">AI-inferred</span> <span className="badge">Recorded</span> {answer.run}
       </p>
       <p>{answer.answer_short}</p>
+      {answer.nota_editor ? <p className="desk-note">Editor&apos;s note: {answer.nota_editor}</p> : null}
       {answer.refused ? (
         <p>
           Refused because {REFUSAL_WORDS[answer.refusal_reason ?? ""] ?? answer.refusal_reason ?? "no reason was given"}.
```

## How to work
- Small, targeted edits with the edit tool; never rewrite a whole file. Copy the lines exactly, spaces included.
- Run commands from the current folder; don't `cd`.
- In the diff, a leading `+`, `-` or space is the diff's own mark, not part of the line.

## Rules
- Only edit `site/src/data/types.ts`, `site/src/desk/DeskTickets.tsx`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/desk-tickets.test.tsx tests/desk.test.tsx`

Reference ran: `npm --prefix site run check` (206 of 206) and `npm --prefix site run e2e` (32 of 32 run, 1 skipped by design), 2026-12-24.
