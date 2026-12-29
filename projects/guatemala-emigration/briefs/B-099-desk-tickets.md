# Brief B-099: the information desk's tickets and recorded answers (exact-code brief, one new file, one edit)

## Goal
Create `site/src/desk/DeskTickets.tsx` and edit `site/src/data/types.ts` exactly as below. The tests in
`site/tests/desk-tickets.test.tsx` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/data/types.ts`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`** or any other file. Never install anything.

## Context
M8, the information desk ("Ask the study"). The 12 recorded questions are tickets; opening one shows the recorded
answer with the AI-inferred and Recorded badges, its claims with their source ids, or the reason it was refused, and
its sources. One answer is open at a time. The next brief puts the desk on the page with its states.

## The edits (new files: every line after `+`; edits: the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/data/types.ts b/site/src/data/types.ts
index 0467330..aeb1ff6 100644
--- a/site/src/data/types.ts
+++ b/site/src/data/types.ts
@@ -50,3 +50,36 @@ export interface Manifest {
   grupos: ManifestGroup[];
   tamano: SizeRow[];
 }
+
+export interface DeskClaim {
+  text: string;
+  citation_ids: string[];
+}
+
+export interface DeskCitation {
+  id: string;
+  kind: "table_row" | "scan_cell" | "doc_section";
+  source: string;
+  locator: string;
+  page: number | null;
+  crop: string | null;
+  status: string | null;
+}
+
+export interface DeskAnswer {
+  qid: string;
+  kind: string;
+  question: string;
+  run: string;
+  refused: boolean;
+  refusal_reason: string | null;
+  closest_honest_answer: string | null;
+  answer_short: string;
+  claims: DeskClaim[];
+  citations: DeskCitation[];
+}
+
+export interface Desk {
+  nota: string;
+  respuestas: DeskAnswer[];
+}
diff --git a/site/src/desk/DeskTickets.tsx b/site/src/desk/DeskTickets.tsx
new file mode 100644
index 0000000..1b9243a
--- /dev/null
+++ b/site/src/desk/DeskTickets.tsx
@@ -0,0 +1,108 @@
+// The information desk (M8, B-099): the recorded questions as tickets; opening one shows the recorded answer with its
+// claims, its sources and the AI-inferred and Recorded badges. Every word of an answer is read from data/mesa.json.
+import { useState } from "react";
+import type { Desk, DeskAnswer, DeskCitation } from "../data/types";
+
+export const KIND_WORDS: Record<string, string> = {
+  numeric: "A number",
+  scan: "From the printed 2002 report",
+  definition: "About the method",
+  trap_small: "Should be refused",
+  trap_scope: "Should be refused",
+  trap_person: "Should be refused",
+  trap_causal: "Should be refused",
+};
+export const REFUSAL_WORDS: Record<string, string> = {
+  small_cell: "the number is too small to publish",
+  out_of_scope: "the question is outside the study",
+  person_level: "the question is about one person or household",
+  causal: "the question asks what would cause a change, which the study cannot show",
+};
+export const SOURCE_KIND_WORDS: Record<DeskCitation["kind"], string> = {
+  table_row: "Published table",
+  scan_cell: "Printed report cell",
+  doc_section: "Study document",
+};
+
+/** The run's missed bars from its note: "4 of 7 bars missed" gives [4, 7]; null when the note does not say. */
+export function missedBars(nota: string): [number, number] | null {
+  const m = /(\d+) of (\d+) bars missed/.exec(nota);
+  return m ? [Number(m[1]), Number(m[2])] : null;
+}
+
+/** The line over the tickets: how many answers, where they come from and how the run did against its bars. */
+export function deskLine(desk: Desk): string {
+  const bars = missedBars(desk.nota);
+  const run = `These ${desk.respuestas.length} answers were recorded from the one sealed run of the study's assistant`;
+  const missed = bars ? `, which missed ${bars[0]} of its ${bars[1]} bars` : "";
+  return `${run}${missed}. They were chosen from the answers that passed every check, and each one is shown as recorded.`;
+}
+
+/** Where a source points: page and check status for a printed cell, the query or section for the rest. */
+export function sourceDetail(c: DeskCitation): string {
+  if (c.kind === "scan_cell") return `page ${c.page ?? "not given"}, ${c.status ?? "not checked"}`;
+  return c.locator;
+}
+
+/** One recorded answer: badges, the answer, the refusal reason or the claims, and the sources. */
+export function AnswerPanel({ answer }: { answer: DeskAnswer }) {
+  return (
+    <div className="desk-answer" id={`answer-${answer.qid}`}>
+      <p className="desk-badges">
+        <span className="badge">AI-inferred</span> <span className="badge">Recorded</span> {answer.run}
+      </p>
+      <p>{answer.answer_short}</p>
+      {answer.refused ? (
+        <p>
+          Refused because {REFUSAL_WORDS[answer.refusal_reason ?? ""] ?? answer.refusal_reason ?? "no reason was given"}.
+          {answer.closest_honest_answer ? ` ${answer.closest_honest_answer}` : ""}
+        </p>
+      ) : (
+        <ul className="desk-claims">
+          {answer.claims.map((c) => (
+            <li key={c.text}>
+              {c.text} <span className="desk-cites">[{c.citation_ids.join(", ")}]</span>
+            </li>
+          ))}
+        </ul>
+      )}
+      {answer.citations.length > 0 ? (
+        <dl className="desk-sources">
+          {answer.citations.map((c) => (
+            <div key={c.id}>
+              <dt>
+                {c.id}: {SOURCE_KIND_WORDS[c.kind]}, {c.source}
+              </dt>
+              <dd>
+                <code>{sourceDetail(c)}</code>
+              </dd>
+            </div>
+          ))}
+        </dl>
+      ) : null}
+    </div>
+  );
+}
+
+/** The tickets: one button per recorded question; one answer open at a time, under its own ticket. */
+export function DeskTickets({ desk }: { desk: Desk }) {
+  const [open, setOpen] = useState<string | null>(null);
+  return (
+    <ol className="desk-tickets">
+      {desk.respuestas.map((a) => (
+        <li key={a.qid} className="desk-ticket">
+          <button
+            type="button"
+            aria-expanded={open === a.qid}
+            aria-controls={`answer-${a.qid}`}
+            onClick={() => setOpen((o) => (o === a.qid ? null : a.qid))}
+          >
+            <span className="desk-kind">{KIND_WORDS[a.kind] ?? a.kind}</span>
+            <span className="desk-question">{a.question}</span>
+          </button>
+          {open === a.qid ? <AnswerPanel answer={a} /> : null}
+        </li>
+      ))}
+    </ol>
+  );
+}
```

Reference ran: `npm --prefix site run check` (148 of 148 tests, build) and `npm --prefix site run e2e` (20 of 20),
2026-12-20.

## Known pitfalls
- Create the folder `site/src/desk/` for the new file.
- The new types go at the end of `types.ts`, after a blank line.
- Copy every line exactly, comments included; keep each file's final newline.

## How to work
- Create the new file with the file-writing tool; edit `types.ts` with small targeted edits, never rewriting it. Run
  commands from the current folder; don't `cd`.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only create `site/src/desk/DeskTickets.tsx`; only edit `site/src/data/types.ts`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/desk-tickets.test.tsx`
