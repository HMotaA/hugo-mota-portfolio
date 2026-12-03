# Brief B-061: chapter 3's question, and a note on a left-out first answer (exact-code brief; from the fourth story audit)

## Goal
A cold reader found chapter 3's question ("Why does a 30% customer still say no?") at odds with customers rated 3-10%,
and a card whose first answer is left out looked blank, like a bug. The question becomes "Why would someone still say
no?", and a left-out first answer on a card also says where the other moments are (the judge's words in
`story.json`). Apply exactly the diff below. The tests in `site/tests/chapter3.test.tsx` and
`site/tests/app-state.test.tsx` must pass, and all other tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/src/app/chapters.ts`, `site/src/chapters/Persona.tsx`, `site/src/styles.css`, only to apply the edits.
  **Do not open any other file.** Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/app/chapters.ts b/site/src/app/chapters.ts
index aa25b1a..310c460 100644
--- a/site/src/app/chapters.ts
+++ b/site/src/app/chapters.ts
@@ -13,7 +13,7 @@ export interface Chapter {
 export const CHAPTERS: readonly Chapter[] = [
   { n: 1, path: "/", title: "Meet them", question: "Who are the bank's customers?", arrives: null },
   { n: 2, path: "/types", title: "Ten kinds of people", question: "Who says yes?", arrives: null },
-  { n: 3, path: "/persona", title: "What the numbers can't see", question: "Why does a 30% customer still say no?", arrives: null },
+  { n: 3, path: "/persona", title: "What the numbers can't see", question: "Why would someone still say no?", arrives: null },
   { n: 4, path: "/why", title: "Why they say yes or no", question: "Where does the offer lose people?", arrives: null },
   { n: 5, path: "/try", title: "Try it", question: "What would my offer do?", arrives: null },
   { n: 6, path: "/trust", title: "Can we trust it?", question: "Does it hold up?", arrives: "M6" },
diff --git a/site/src/chapters/Persona.tsx b/site/src/chapters/Persona.tsx
index 0627457..fa08fa9 100644
--- a/site/src/chapters/Persona.tsx
+++ b/site/src/chapters/Persona.tsx
@@ -11,8 +11,16 @@ import {
 } from "./personaView";
 import { shownType, TypePicker } from "./TypePicker";
 
-function Answer({ answer, customerId }: { answer: PersonaAnswer; customerId: number }) {
-  if (answer.left_out !== null) return <p className="answer left">{leftOutLabel(answer.left_out)}</p>;
+/** One answer; a left-out one says why, and the first answer on a card (note) also says where the others are. */
+function Answer({ answer, customerId, note = false }: { answer: PersonaAnswer; customerId: number; note?: boolean }) {
+  if (answer.left_out !== null) {
+    return (
+      <p className="answer left">
+        {leftOutLabel(answer.left_out)}
+        {note ? <span className="why"> {WORDS.left_out_note}</span> : null}
+      </p>
+    );
+  }
   return (
     <blockquote className="answer">
       <p className="said">{stoppedLabel(answer.stopped_at)}</p>
@@ -43,7 +51,7 @@ function Person({ customer, typeRate }: { customer: PersonaCustomer; typeRate: n
         {WORDS.estimate}: <b>{percent(customer.estimate)}</b> {WORDS.estimate_note}
         {typeRate === null ? "." : `; ${percent(typeRate)} ${WORDS.type_rate}.`}
       </p>
-      {first ? <Answer answer={first} customerId={customer.customer_id} /> : null}
+      {first ? <Answer answer={first} customerId={customer.customer_id} note /> : null}
       <details className="more">
         <summary>{WORDS.moments}</summary>
         <p className="note">{WORDS.moments_note}</p>
@@ -87,7 +95,7 @@ export default function Persona() {
     <section className="ch" aria-labelledby="chapter-3">
       <div className="wrap">
         <p className="eyebrow">
-          3 · <span className="q">Why does a 30% customer still say no?</span>
+          3 · <span className="q">Why would someone still say no?</span>
         </p>
         <h1 id="chapter-3">
           {WORDS.h1}{" "}
diff --git a/site/src/styles.css b/site/src/styles.css
index 5b707e1..5d077bd 100644
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -194,3 +194,4 @@ h1 .chip { vertical-align: middle; margin-left: 6px; letter-spacing: 0 }
 .card .src { font: 500 11px var(--font-data); color: var(--dust); text-transform: uppercase; letter-spacing: 0.04em; margin-right: 4px }
 .sowhat { margin-bottom: 10px }
 .recorded { font-size: 0.88rem; margin-bottom: 8px }
+.answer.left .why { font-style: normal }
```

## Rules
- Only these three files.
- **After your edits, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
