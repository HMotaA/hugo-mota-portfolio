# Brief B-070: chapter 3's call switch, chapter 4's refusal panel, and the offer kept across chapters (exact-code brief; M5b plan, sections 1, 4-5)

## Goal
- **Chapter 3** gains a switch between the example call, the same call asked again, and three calls that each change
  one thing (`?call=`): the call's words, its answers (the moments stay the same), a note that "asked again" is the
  yardstick for chance, the 12-month call's wording finding, and a line on why the 40 customers refused that call.
  New `site/src/chapters/CallSwitch.tsx`.
- **Chapter 4** gains "Why they refuse": the chosen type's refusal families and top three themes, each with an
  untested lever, and the caveat. New `site/src/chapters/Refusals.tsx`; chapter 4 loads `persona.json` for it.
- **Chapter 5's** switches move below the chart (so the 200 futures stay above the fold and play on load), and the
  lede shortens to match.
- **The next-chapter link** keeps the chosen offer as well as the type.

Apply exactly the diff below. The tests in `site/tests/calls.test.tsx`, `story.test.tsx` and `chapters45.test.tsx`
must pass, and all other tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/src/chapters/Persona.tsx`, `Why.tsx`, `Try.tsx`, `site/src/app/NextChapter.tsx`, `site/src/main.tsx`,
  `site/src/styles.css`, only to apply the edits; the two other files are new, created whole from the diff.
  **Do not open any other file.** Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/app/NextChapter.tsx b/site/src/app/NextChapter.tsx
index 232f850..229b512 100644
--- a/site/src/app/NextChapter.tsx
+++ b/site/src/app/NextChapter.tsx
@@ -1,7 +1,8 @@
 /** The hand-off at the end of a chapter: one line that carries the story on (from the judge's story.json), and a link
- * to the next chapter that keeps the chosen type. */
+ * to the next chapter that keeps the chosen type and offer. */
 import { Link } from "react-router";
 import story from "../content/story.json";
+import { useOffer, withOffer } from "../engine/offer";
 import { chapterNumber } from "./chapters";
 import { useSelectedType, withType } from "./selectedType";
 
@@ -9,13 +10,14 @@ const LINES: Record<string, string> = story.next;
 
 export function NextChapter({ from }: { from: number }) {
   const [selected] = useSelectedType();
+  const [offer] = useOffer();
   const line = LINES[String(from)];
   if (line === undefined) return null;
   const next = chapterNumber(from + 1);
   return (
     <nav className="nextch" aria-label="Next chapter">
       <p>{line}</p>
-      <Link to={`${next.path}${withType("", selected)}`}>
+      <Link to={`${next.path}${withOffer(withType("", selected), offer)}`}>
         Chapter {next.n}: {next.title} →
       </Link>
     </nav>
diff --git a/site/src/chapters/CallSwitch.tsx b/site/src/chapters/CallSwitch.tsx
new file mode 100644
index 0000000..075316b
--- /dev/null
+++ b/site/src/chapters/CallSwitch.tsx
@@ -0,0 +1,51 @@
+/** Chapter 3's call switch (M5b): the example call, the same call asked again, and three calls that each change one
+ * thing. The choice lives in the URL (?call=); the cards and moments never change, only the call's words. */
+import { useCallback } from "react";
+import { useSearchParams } from "react-router";
+import story from "../content/story.json";
+import type { PersonaDoc } from "../data/schema-types";
+
+export const CALL_IDS = ["example", "same", "jargon", "12-months", "3-percent"] as const;
+export type CallId = (typeof CALL_IDS)[number];
+type Summary = PersonaDoc["calls"]["refusals"]["example"];
+
+const NAMES: Record<CallId, string> = story.calls.names;
+const FAMILY: Record<string, string> = story.refusals.families;
+
+/** The call for a ?call= value; the example for anything else. */
+export function parseCall(value: string | null): CallId {
+  return (CALL_IDS as readonly string[]).includes(value ?? "") ? (value as CallId) : "example";
+}
+
+/** [the chosen call, a setter that writes ?call= (removed for the example)]. */
+export function useCall(): [CallId, (call: CallId) => void] {
+  const [params, setParams] = useSearchParams();
+  const call = parseCall(params.get("call"));
+  const choose = useCallback((next: CallId) => setParams((current) => {
+    const copy = new URLSearchParams(current);
+    if (next === "example") copy.delete("call");
+    else copy.set("call", next);
+    return copy;
+  }), [setParams]);
+  return [call, choose];
+}
+
+/** A refusal summary's families in words: "Money right now 74% · The message 15% · The offer doesn't fit 11%". */
+export function familiesLine(summary: Summary): string {
+  const parts = Object.entries(summary.families).map(([f, share]) => `${FAMILY[f] ?? f} ${Math.round(share * 100)}%`);
+  return parts.length ? `${parts.join(" · ")} (${summary.total} refusals)` : "no refusals";
+}
+
+export function CallSwitch({ call, onChange }: { call: CallId; onChange: (call: CallId) => void }) {
+  return (
+    <div className="lever calls" role="radiogroup" aria-label={story.calls.label}>
+      <span className="eyebrow">{story.calls.label}</span>
+      {CALL_IDS.map((id) => (
+        <label key={id} className={call === id ? "on" : ""}>
+          <input type="radio" name="call" checked={call === id} onChange={() => onChange(id)} />
+          {NAMES[id]}
+        </label>
+      ))}
+    </div>
+  );
+}
diff --git a/site/src/chapters/Persona.tsx b/site/src/chapters/Persona.tsx
index fa08fa9..7b7405e 100644
--- a/site/src/chapters/Persona.tsx
+++ b/site/src/chapters/Persona.tsx
@@ -2,6 +2,7 @@
  * and what their AI personas said to the bank's call in three moments, with the card each persona was given. The
  * answers were recorded before 2010 was opened; a failing one is shown as left out, never replaced. Loaded lazily. */
 import { NextChapter } from "../app/NextChapter";
+import story from "../content/story.json";
 import { useSelectedType } from "../app/selectedType";
 import { usePersonaData } from "../data/personaData";
 import { useTypesData } from "../data/typesData";
@@ -9,6 +10,7 @@ import {
   bankLine, customersOf, footerLine, leftOutLabel, percent, personaLabel, sourceLabel, stoppedLabel, whoLine, WORDS,
   type PersonaAnswer, type PersonaCustomer,
 } from "./personaView";
+import { CallSwitch, familiesLine, useCall, type CallId } from "./CallSwitch";
 import { shownType, TypePicker } from "./TypePicker";
 
 /** One answer; a left-out one says why, and the first answer on a card (note) also says where the others are. */
@@ -34,8 +36,15 @@ function Answer({ answer, customerId, note = false }: { answer: PersonaAnswer; c
   );
 }
 
-function Person({ customer, typeRate }: { customer: PersonaCustomer; typeRate: number | null }) {
-  const first = customer.answers[0];
+/** The customer's three answers for the chosen call, each with its moment (the moments never change). */
+export function answersFor(customer: PersonaCustomer, call: CallId): PersonaAnswer[] {
+  if (call === "example") return customer.answers;
+  return customer.calls[call].map((a, i) => ({ ...a, moment: customer.answers[i]?.moment ?? "" }));
+}
+
+function Person({ customer, typeRate, call }: { customer: PersonaCustomer; typeRate: number | null; call: CallId }) {
+  const answers = answersFor(customer, call);
+  const first = answers[0];
   return (
     <li className="person">
       <h3>
@@ -56,7 +65,7 @@ function Person({ customer, typeRate }: { customer: PersonaCustomer; typeRate: n
         <summary>{WORDS.moments}</summary>
         <p className="note">{WORDS.moments_note}</p>
         <ol className="moments">
-          {customer.answers.map((answer) => (
+          {answers.map((answer) => (
             <li key={answer.moment}>
               <p className="when">{answer.moment}</p>
               <Answer answer={answer} customerId={customer.customer_id} />
@@ -88,6 +97,7 @@ export default function Persona() {
   const info = types.find((t) => t.type_id === type);
   const name = info?.name ?? `Type ${type}`;
   const doc = persona.data;
+  const [call, chooseCall] = useCall();
   const customers = doc ? customersOf(doc, type) : [];
   const error = site.error ?? persona.error;
 
@@ -116,15 +126,21 @@ export default function Persona() {
           <>
             <figure className="call">
               <figcaption className="eyebrow">{WORDS.call}</figcaption>
-              <blockquote>{doc.script}</blockquote>
+              <blockquote>{call === "example" ? doc.script : doc.calls.texts[call]}</blockquote>
             </figure>
+            <CallSwitch call={call} onChange={chooseCall} />
+            {call === "example" ? null : <p className="note">{story.calls.note}</p>}
+            {call === "12-months" ? <p className="honest">{story.calls.finding_12}</p> : null}
+            <p className="note reasons">
+              {story.calls.reasons}: {familiesLine(doc.calls.refusals[call])}
+            </p>
             <h2 className="sub">
               <b>{name}</b>
               {selected === null ? " (the type that says yes most often; pick another above)" : ""}: four customers
             </h2>
             <ul className="people">
               {customers.map((customer) => (
-                <Person key={customer.customer_id} customer={customer} typeRate={info?.yes_rate ?? null} />
+                <Person key={customer.customer_id} customer={customer} typeRate={info?.yes_rate ?? null} call={call} />
               ))}
             </ul>
             <p className="note sowhat">{WORDS.so_what}</p>
diff --git a/site/src/chapters/Refusals.tsx b/site/src/chapters/Refusals.tsx
new file mode 100644
index 0000000..6149842
--- /dev/null
+++ b/site/src/chapters/Refusals.tsx
@@ -0,0 +1,46 @@
+/** Why a type's personas refused the example call (chapter 4): the share of each family of reasons and the top three
+ * themes, each with the lever a bank could try (an untested idea). From persona.json; AI-inferred, recorded. */
+import story from "../content/story.json";
+import type { PersonaDoc } from "../data/schema-types";
+
+const WORDS = story.refusals;
+const THEME: Record<string, string> = WORDS.themes;
+const FAMILY: Record<string, string> = WORDS.families;
+
+export function pctWhole(share: number): string {
+  return `${Math.round(share * 100)}%`;
+}
+
+export function Refusals({ summary }: { summary: PersonaDoc["types"][number]["refusals"] }) {
+  if (summary.total === 0) return null;
+  return (
+    <section className="refusals" aria-labelledby="refusals">
+      <h2 className="sub" id="refusals">
+        {WORDS.title}{" "}
+        <span className="chip" data-source="ai-inferred">
+          ✦ AI
+        </span>
+      </h2>
+      <p className="note">{WORDS.lede}</p>
+      <ul className="families">
+        {Object.entries(summary.families).map(([family, share]) => (
+          <li key={family}>
+            <span className="bar" style={{ width: pctWhole(share) }} aria-hidden="true" />
+            <span>
+              {FAMILY[family] ?? family}: <b>{pctWhole(share)}</b>
+            </span>
+          </li>
+        ))}
+      </ul>
+      <p className="note">{WORDS.of.replace("{n}", summary.total.toLocaleString("en"))}</p>
+      <ol className="themes">
+        {summary.top.map((t) => (
+          <li key={t.theme}>
+            <b>{THEME[t.theme] ?? t.theme}</b> ({pctWhole(t.share)}) · {WORDS.lever}: {t.lever}
+          </li>
+        ))}
+      </ol>
+      <p className="honest">{WORDS.caveat}</p>
+    </section>
+  );
+}
diff --git a/site/src/chapters/Try.tsx b/site/src/chapters/Try.tsx
index 2734117..aa574d0 100644
--- a/site/src/chapters/Try.tsx
+++ b/site/src/chapters/Try.tsx
@@ -47,11 +47,9 @@ export default function Try() {
           One offer ({describeOffer(offer)}), four channels, and 200 possible futures drawn from the simulated message
           history. Each dot is one future's acceptance rate. The label says how often the leading
           channel stays within 1 point of the best: <b>Robust</b> (80% of futures or more), <b>Leaning</b> (50–80%),
-          <b> Depends on assumptions</b> (under 50%). The numbers show the method, not real behaviour. Build
-          your own offer with the switches; whom to call is below.
+          <b> Depends on assumptions</b> (under 50%). The numbers show the method, not real behaviour. Change
+          the offer below the chart.
         </p>
-        <OfferSwitches offer={offer} onChange={chooseOffer} />
-        <p className="note">{hasRecordedCall(offer) ? story.builder.recorded : story.builder.not_recorded}</p>
         <div className="controls">
           {types.length > 0 ? <TypePicker types={types} value={type} onChange={select} /> : null}
           <button type="button" className="btn" onClick={runAgain} disabled={!fan}>
@@ -73,6 +71,8 @@ export default function Try() {
             <p className="verdict" aria-live="polite">
               {verdictText(fan, name)}.
             </p>
+            <OfferSwitches offer={offer} onChange={chooseOffer} />
+            <p className="note">{hasRecordedCall(offer) ? story.builder.recorded : story.builder.not_recorded}</p>
             <details className="astable">
               <summary>Show as a table</summary>
               <table>
diff --git a/site/src/chapters/Why.tsx b/site/src/chapters/Why.tsx
index 541ad6f..3a0ec81 100644
--- a/site/src/chapters/Why.tsx
+++ b/site/src/chapters/Why.tsx
@@ -6,9 +6,11 @@ import { NextChapter } from "../app/NextChapter";
 import { useSelectedType } from "../app/selectedType";
 import { useEngineData } from "../data/engineData";
 import { useOffer } from "../engine/offer";
+import { usePersonaData } from "../data/personaData";
 import { useTypesData } from "../data/typesData";
 import { useRun } from "../engine/useRun";
 import { describeOffer, OfferSwitches } from "./OfferSwitches";
+import { Refusals } from "./Refusals";
 import { riverRows } from "./rivers";
 import { RiversChart } from "./RiversChart";
 import { shownType, TypePicker } from "./TypePicker";
@@ -16,6 +18,7 @@ import { shownType, TypePicker } from "./TypePicker";
 export default function Why() {
   const site = useTypesData();
   const engine = useEngineData();
+  const persona = usePersonaData();
   const [selected, select] = useSelectedType();
   const [offer, chooseOffer] = useOffer();
   const types = site.data?.types ?? [];
@@ -55,6 +58,9 @@ export default function Why() {
             AI personas said to this offer, and why some refused, is in chapter 3.
           </p>
         ) : null}
+        {rows && persona.data ? (
+          <Refusals summary={persona.data.types.find((t) => t.type_id === type)?.refusals ?? { total: 0, families: {}, top: [] }} />
+        ) : null}
         {rows ? <NextChapter from={4} /> : null}
       </div>
     </section>
diff --git a/site/src/main.tsx b/site/src/main.tsx
index 75d96f2..3546b64 100644
--- a/site/src/main.tsx
+++ b/site/src/main.tsx
@@ -21,6 +21,9 @@ if (path === "/why" || path === "/try") {
   import("./data/engineData").then((m) => m.engineData()).catch(() => undefined);
   import("./data/typesData").then((m) => m.typesData()).catch(() => undefined);
 }
+if (path === "/why") {
+  import("./data/personaData").then((m) => m.personaData()).catch(() => undefined);
+}
 if (path === "/trust") {
   import("./data/evidenceData").then((m) => m.evidenceData()).catch(() => undefined);
 }
diff --git a/site/src/styles.css b/site/src/styles.css
index 304cca9..614d2a7 100644
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -253,3 +253,10 @@ h1 .chip { vertical-align: middle; margin-left: 6px; letter-spacing: 0 }
 .decisions li { display: grid; grid-template-columns: 26px minmax(0, 1fr) auto; gap: 2px 10px; align-items: center; padding: 6px 0; border-bottom: 1px solid var(--rule) }
 .decisions .meta { grid-column: 2 / 4; color: var(--dust); font: 500 12px var(--font-data) }
 .decisions li.no b { color: var(--dust); font-weight: 500 }
+.refusals { margin: 28px 0 8px; max-width: 760px }
+.families { list-style: none; margin: 10px 0 6px; padding: 0; display: grid; gap: 6px }
+.families li { position: relative; padding: 4px 8px; border-radius: 8px; overflow: hidden }
+.families .bar { position: absolute; inset: 0 auto 0 0; background: var(--panel); border-right: 2px solid var(--dust); z-index: 0 }
+.families li > span:last-child { position: relative; z-index: 1 }
+.themes { margin: 8px 0 12px; padding-left: 20px; display: grid; gap: 6px }
+.calls { margin: 0 0 10px }
```

## Rules
- Only these eight files: two new, six edited.
- **After your edits, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
