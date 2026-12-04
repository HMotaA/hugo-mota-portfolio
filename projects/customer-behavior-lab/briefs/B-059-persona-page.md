# Brief B-059: chapter 3's page (exact-code brief; M5 plan, section 3)

## Goal
The page itself, `site/src/chapters/Persona.tsx`: the question, heading and approved lede; the honest line before any answer; the bank's call word for word; for the chosen type, four customers, each with the bank's facts, the algorithm's estimate beside the type's real yes-rate, the persona's first answer (or "Left out" with its reason), and two closed sections: three moments, and the persona's card sentence by sentence; then the so-what line, the recording footer and the hand-off. Plus its styles at the end of `site/src/styles.css`.

Apply exactly the diff below. The tests in `site/tests/chapter3.test.tsx` must pass. **Do not edit any test.**

## Files to read (only these)
`site/src/styles.css`, only to append the styles; `Persona.tsx` is new, created whole from the diff. **Do not open any other file.** Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/chapters/Persona.tsx b/site/src/chapters/Persona.tsx
new file mode 100644
index 0000000..0627457
--- /dev/null
+++ b/site/src/chapters/Persona.tsx
@@ -0,0 +1,130 @@
+/** Chapter 3, What the numbers can't see: for the chosen type, four real customers, the algorithm's estimate for each,
+ * and what their AI personas said to the bank's call in three moments, with the card each persona was given. The
+ * answers were recorded before 2010 was opened; a failing one is shown as left out, never replaced. Loaded lazily. */
+import { NextChapter } from "../app/NextChapter";
+import { useSelectedType } from "../app/selectedType";
+import { usePersonaData } from "../data/personaData";
+import { useTypesData } from "../data/typesData";
+import {
+  bankLine, customersOf, footerLine, leftOutLabel, percent, personaLabel, sourceLabel, stoppedLabel, whoLine, WORDS,
+  type PersonaAnswer, type PersonaCustomer,
+} from "./personaView";
+import { shownType, TypePicker } from "./TypePicker";
+
+function Answer({ answer, customerId }: { answer: PersonaAnswer; customerId: number }) {
+  if (answer.left_out !== null) return <p className="answer left">{leftOutLabel(answer.left_out)}</p>;
+  return (
+    <blockquote className="answer">
+      <p className="said">{stoppedLabel(answer.stopped_at)}</p>
+      <p>“{answer.thought}”</p>
+      <footer>
+        <span className="chip" data-source="ai-inferred">
+          ✦ {personaLabel(customerId)}
+        </span>
+      </footer>
+    </blockquote>
+  );
+}
+
+function Person({ customer, typeRate }: { customer: PersonaCustomer; typeRate: number | null }) {
+  const first = customer.answers[0];
+  return (
+    <li className="person">
+      <h3>
+        Customer #{customer.customer_id} <span className="who">{whoLine(customer)}</span>
+      </h3>
+      <p className="bank">
+        <span className="chip" data-source="real">
+          ● Real
+        </span>{" "}
+        {bankLine(customer)}
+      </p>
+      <p className="estimate">
+        {WORDS.estimate}: <b>{percent(customer.estimate)}</b> {WORDS.estimate_note}
+        {typeRate === null ? "." : `; ${percent(typeRate)} ${WORDS.type_rate}.`}
+      </p>
+      {first ? <Answer answer={first} customerId={customer.customer_id} /> : null}
+      <details className="more">
+        <summary>{WORDS.moments}</summary>
+        <p className="note">{WORDS.moments_note}</p>
+        <ol className="moments">
+          {customer.answers.map((answer) => (
+            <li key={answer.moment}>
+              <p className="when">{answer.moment}</p>
+              <Answer answer={answer} customerId={customer.customer_id} />
+            </li>
+          ))}
+        </ol>
+      </details>
+      <details className="more">
+        <summary>{WORDS.card}</summary>
+        <p className="note">{WORDS.card_note}</p>
+        <ul className="card">
+          {customer.card.map((part) => (
+            <li key={part.text} data-source={part.source}>
+              <span className="src">{sourceLabel(part.source)}</span> {part.text}
+            </li>
+          ))}
+        </ul>
+      </details>
+    </li>
+  );
+}
+
+export default function Persona() {
+  const site = useTypesData();
+  const persona = usePersonaData();
+  const [selected, select] = useSelectedType();
+  const types = site.data?.types ?? [];
+  const type = shownType(selected, types);
+  const info = types.find((t) => t.type_id === type);
+  const name = info?.name ?? `Type ${type}`;
+  const doc = persona.data;
+  const customers = doc ? customersOf(doc, type) : [];
+  const error = site.error ?? persona.error;
+
+  return (
+    <section className="ch" aria-labelledby="chapter-3">
+      <div className="wrap">
+        <p className="eyebrow">
+          3 · <span className="q">Why does a 30% customer still say no?</span>
+        </p>
+        <h1 id="chapter-3">
+          {WORDS.h1}{" "}
+          <span className="chip" data-source="ai-inferred">
+            ✦ AI
+          </span>
+        </h1>
+        {WORDS.lede.map((text) => (
+          <p key={text} className="lede">
+            {text}
+          </p>
+        ))}
+        <p className="honest">{WORDS.honest}</p>
+        {types.length > 0 ? <TypePicker types={types} value={type} onChange={select} /> : null}
+        {error ? <p className="note">The data could not load: {error}</p> : null}
+        {!doc && !error ? <p className="note">Loading the personas…</p> : null}
+        {doc ? (
+          <>
+            <figure className="call">
+              <figcaption className="eyebrow">{WORDS.call}</figcaption>
+              <blockquote>{doc.script}</blockquote>
+            </figure>
+            <h2 className="sub">
+              <b>{name}</b>
+              {selected === null ? " (the type that says yes most often; pick another above)" : ""}: four customers
+            </h2>
+            <ul className="people">
+              {customers.map((customer) => (
+                <Person key={customer.customer_id} customer={customer} typeRate={info?.yes_rate ?? null} />
+              ))}
+            </ul>
+            <p className="note sowhat">{WORDS.so_what}</p>
+            <p className="note recorded">{footerLine(doc.recording)}</p>
+          </>
+        ) : null}
+        {doc ? <NextChapter from={3} /> : null}
+      </div>
+    </section>
+  );
+}
diff --git a/site/src/styles.css b/site/src/styles.css
index f47440e..5b707e1 100644
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -169,3 +169,28 @@ h1 .chip { vertical-align: middle; margin-left: 6px; letter-spacing: 0 }
 .riverhead { margin: 0 0 10px; color: var(--faint); font: 500 11px var(--font-data); text-transform: uppercase; letter-spacing: 0.04em }
 .riverhead span:last-child { text-align: right }
 
+
+/* chapter 3: the AI personas */
+.honest { max-width: 62ch; margin: 0 0 24px; padding: 12px 16px; border-left: 3px solid var(--accent); background: var(--panel); border-radius: 0 10px 10px 0 }
+.call { margin: 8px 0 28px; max-width: 70ch }
+.call blockquote { margin: 6px 0 0; font-size: 1.05rem; line-height: 1.5 }
+.people { list-style: none; margin: 0 0 28px; padding: 0; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 380px), 1fr)); gap: 16px }
+.person { background: var(--panel); border-radius: 14px; padding: 16px 18px; display: grid; gap: 10px; align-content: start; min-width: 0 }
+.person h3 { margin: 0; font: 600 1rem var(--font-body) }
+.person .who { display: block; color: var(--dust); font-weight: 400 }
+.person .bank, .person .estimate { margin: 0; color: var(--dust); font-size: 0.92rem }
+.person .estimate b { color: var(--star); font: 600 1rem var(--font-data) }
+.answer { margin: 0; padding: 10px 12px; border: 1px dotted var(--rule); border-radius: 10px; display: grid; gap: 6px }
+.answer p { margin: 0 }
+.answer .said { font: 500 12px var(--font-data); text-transform: uppercase; letter-spacing: 0.04em; color: var(--dust) }
+.answer footer .chip { white-space: normal }
+.answer.left { color: var(--dust); font-style: italic; border-style: dashed }
+.more summary { cursor: pointer; color: var(--dust); font: 500 13px var(--font-data) }
+.more[open] summary { margin-bottom: 8px }
+.more .note { margin-bottom: 8px; font-size: 0.9rem }
+.moments { margin: 0; padding-left: 18px; display: grid; gap: 12px }
+.moments .when { margin: 0 0 6px; color: var(--dust); font-size: 0.88rem }
+.card { list-style: none; margin: 0; padding: 0; display: grid; gap: 6px; font-size: 0.9rem }
+.card .src { font: 500 11px var(--font-data); color: var(--dust); text-transform: uppercase; letter-spacing: 0.04em; margin-right: 4px }
+.sowhat { margin-bottom: 10px }
+.recorded { font-size: 0.88rem; margin-bottom: 8px }
```

## Rules
- Only these two files: one new, one appended to.
- **After your edits, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`,
  `npm --prefix site exec vitest run tests/chapter3.test.tsx tests/persona-data.test.tsx`.
  Other test files wait for brief B-060 and may fail until then: don't open them or try to fix them.
