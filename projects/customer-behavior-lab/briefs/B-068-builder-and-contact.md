# Brief B-068: the offer builder and whom to contact (exact-code brief; M5b plan, sections 2-3)

## Goal
Chapters 4 and 5 gain the offer builder: four switches (when it's sent, wording, money locked for, rate) that write
`?offer=` (B-067), with the ledes describing the chosen offer. Chapter 5 also gains **whom to contact**: a value-to-cost
slider and, for each type, contact or not, how many of the 20 forests agree, the label and the break-even ratio, with
the caveat beside it. `site/src/engine/decisionB.ts` is the browser copy of the Python rule, checked against a fixture
the Python code wrote (`site/fixtures/decision_b.json`). Words come from `story.json` (`builder`, `contact`).

Apply exactly the diff below. The tests in `site/tests/builder.test.tsx` and `site/tests/chapters45.test.tsx` must
pass, and all other tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/src/chapters/Try.tsx`, `site/src/chapters/Why.tsx`, `site/src/styles.css`, only to apply the edits; the three
  other files are new, created whole from the diff. **Do not open any other file.** Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/chapters/OfferSwitches.tsx b/site/src/chapters/OfferSwitches.tsx
new file mode 100644
index 0000000..7565fd3
--- /dev/null
+++ b/site/src/chapters/OfferSwitches.tsx
@@ -0,0 +1,57 @@
+/** The offer builder's four switches (chapters 4 and 5): each lever a pair of radio buttons. The chosen offer lives in
+ * the URL (?offer=), so chapters 4 and 5 and a shared link show the same offer. */
+import story from "../content/story.json";
+import { EXAMPLE_OFFER, sameOffer, type Offer } from "../engine/offer";
+
+const WORDS = story.builder;
+type Lever = keyof Offer;
+const LEVERS: { key: Lever; values: readonly (string | number)[] }[] = [
+  { key: "timing", values: ["after_payday", "before_payday"] },
+  { key: "clarity", values: ["plain", "jargon"] },
+  { key: "lock_in_months", values: [3, 12] },
+  { key: "rate_pct", values: [2, 3] },
+];
+
+export function OfferSwitches({ offer, onChange }: { offer: Offer; onChange: (offer: Offer) => void }) {
+  return (
+    <fieldset className="switches">
+      <legend>
+        {WORDS.title}
+        {sameOffer(offer, EXAMPLE_OFFER) ? <span className="chip">{WORDS.example}</span> : null}
+      </legend>
+      {LEVERS.map(({ key, values }) => {
+        const words: Record<string, string> = WORDS.levers[key];
+        return (
+          <div key={key} className="lever" role="radiogroup" aria-label={words.label}>
+            <span className="eyebrow">{words.label}</span>
+            {values.map((value) => (
+              <label key={String(value)} className={offer[key] === value ? "on" : ""}>
+                <input
+                  type="radio"
+                  name={key}
+                  checked={offer[key] === value}
+                  onChange={() => onChange({ ...offer, [key]: value } as Offer)}
+                />
+                {words[String(value)]}
+              </label>
+            ))}
+          </div>
+        );
+      })}
+      <p className="note">{WORDS.assumptions}</p>
+    </fieldset>
+  );
+}
+
+/** Whether chapter 3 holds recorded AI answers for this offer's call (the example and its three one-change calls). */
+export function hasRecordedCall(offer: Offer): boolean {
+  if (offer.timing !== "after_payday") return false;
+  const changes = [offer.clarity !== "plain", offer.lock_in_months !== 3, offer.rate_pct !== 2].filter(Boolean).length;
+  return changes <= 1;
+}
+
+/** The offer in words: "a plain 3-month offer at 2%, sent after payday". */
+export function describeOffer(offer: Offer): string {
+  return `a ${offer.clarity === "plain" ? "plain" : "jargon"} ${offer.lock_in_months}-month offer at ${offer.rate_pct}%, ` +
+    `sent ${offer.timing === "after_payday" ? "after" : "before"} payday`;
+}
diff --git a/site/src/chapters/Try.tsx b/site/src/chapters/Try.tsx
index b02110a..6803145 100644
--- a/site/src/chapters/Try.tsx
+++ b/site/src/chapters/Try.tsx
@@ -2,16 +2,20 @@
  * (one dot each), the medians, the leading channel and how sure it is. Run again draws 200 new futures and keeps them
  * in the link (?seed=). Loaded lazily with the engine data. */
 import { useMemo } from "react";
+import story from "../content/story.json";
 import { useSeed } from "../app/seed";
 import { NextChapter } from "../app/NextChapter";
 import { useSelectedType } from "../app/selectedType";
 import { useEngineData } from "../data/engineData";
+import { useOffer } from "../engine/offer";
 import { useTypesData } from "../data/typesData";
 import { useRun } from "../engine/useRun";
 import { labelFor } from "../engine/summary";
 import { fanData, verdictText } from "./fan";
 import { FanChart } from "./FanChart";
 import { BenchNote } from "./BenchNote";
+import { describeOffer, hasRecordedCall, OfferSwitches } from "./OfferSwitches";
+import { WhomToContact } from "./WhomToContact";
 import { shownType, TypePicker } from "./TypePicker";
 
 export default function Try() {
@@ -25,7 +29,9 @@ export default function Try() {
   const type = shownType(selected, types);
   const name = types.find((t) => t.type_id === type)?.name ?? `Type ${type}`;
   const run = useRun(doc, seed);
-  const fan = useMemo(() => (doc && run ? fanData(run, doc, type - 1) : null), [doc, run, type]);
+  const [offer, chooseOffer] = useOffer();
+  const fan = useMemo(() => (doc && run ? fanData(run, doc, type - 1, offer) : null), [doc, run, type, offer]);
+  const names = useMemo(() => Object.fromEntries((site.data?.types ?? []).map((t) => [t.type_id, t.name])), [site.data]);
   const error = site.error ?? engine.error;
 
   return (
@@ -38,12 +44,14 @@ export default function Try() {
           How to reach this type: 200 possible futures <span className="chip syn">◇ Synthetic</span>
         </h1>
         <p className="lede">
-          One offer (plain, 3 months, 2%, sent after payday), four channels, and 200 possible futures drawn from the
-          simulated message history. Each dot is one future's acceptance rate. The label says how often the leading
+          One offer ({describeOffer(offer)}), four channels, and 200 possible futures drawn from the simulated message
+          history. Each dot is one future's acceptance rate. The label says how often the leading
           channel stays within 1 point of the best: <b>Robust</b> (80% of futures or more), <b>Leaning</b> (50–80%),
-          <b> Depends on assumptions</b> (under 50%). The numbers show the method, not real behaviour. Deciding
-          whom to call, and building your own offer, come next.
+          <b> Depends on assumptions</b> (under 50%). The numbers show the method, not real behaviour. Build
+          your own offer with the switches; whom to call is below.
         </p>
+        <OfferSwitches offer={offer} onChange={chooseOffer} />
+        <p className="note">{hasRecordedCall(offer) ? story.builder.recorded : story.builder.not_recorded}</p>
         <div className="controls">
           {types.length > 0 ? <TypePicker types={types} value={type} onChange={select} /> : null}
           <button type="button" className="btn" onClick={runAgain} disabled={!fan}>
@@ -101,6 +109,7 @@ export default function Try() {
             </p>
           </>
         ) : null}
+        {doc ? <WhomToContact block={doc.decision_b} names={names} /> : null}
         <BenchNote doc={doc} />
         {fan ? <NextChapter from={5} /> : null}
       </div>
diff --git a/site/src/chapters/WhomToContact.tsx b/site/src/chapters/WhomToContact.tsx
new file mode 100644
index 0000000..2774116
--- /dev/null
+++ b/site/src/chapters/WhomToContact.tsx
@@ -0,0 +1,45 @@
+/** Whom to contact (decision B, chapter 5): a value-to-cost slider, and for each type contact or not, how many of the
+ * 20 forests agree, the label and the type's break-even ratio. Real data (standardized); the ratio is illustrative. */
+import { useMemo, useState } from "react";
+import story from "../content/story.json";
+import type { EngineDoc } from "../data/schema-types";
+import { decide, positionOf, ratioAt } from "../engine/decisionB";
+
+const WORDS = story.contact;
+const DEFAULT_RATIO = 20;
+
+export function WhomToContact({ block, names }: { block: EngineDoc["decision_b"]; names: Record<number, string> }) {
+  const [position, setPosition] = useState(positionOf(DEFAULT_RATIO));
+  const ratio = ratioAt(position);
+  const rows = useMemo(() => decide(block.rates, ratio, block.robust, block.leaning), [block, ratio]);
+  return (
+    <section className="contact" aria-labelledby="whom">
+      <h2 className="sub" id="whom">
+        {WORDS.title}{" "}
+        <span className="chip" data-source="real">
+          ● Real model, standardized
+        </span>
+      </h2>
+      <p className="note">{WORDS.lede}</p>
+      <label className="ratio">
+        <span>{WORDS.slider.replace("{r}", String(ratio))}</span>
+        <input type="range" min={0} max={1000} step={1} value={position} onChange={(e) => setPosition(Number(e.target.value))} />
+        <span className="note">{WORDS.illustrative}</span>
+      </label>
+      <ul className="decisions">
+        {rows.map((row) => (
+          <li key={row.type_id} className={row.contact ? "yes" : "no"}>
+            <span className="num" style={{ background: `var(--type-${row.type_id})` }}>{row.type_id}</span>
+            <span className="tname">{names[row.type_id] ?? `Type ${row.type_id}`}</span>
+            <b>{row.contact ? WORDS.contact : WORDS.skip}</b>
+            <span className="meta">
+              {row.label} · {WORDS.agree.replace("{n}", String(Math.round(row.agree * 20)))} ·{" "}
+              {WORDS.break_even.replace("{r}", row.breakEven.toFixed(1))}
+            </span>
+          </li>
+        ))}
+      </ul>
+      <p className="honest">{WORDS.caveat}</p>
+    </section>
+  );
+}
diff --git a/site/src/chapters/Why.tsx b/site/src/chapters/Why.tsx
index 3008a74..ce9f2f5 100644
--- a/site/src/chapters/Why.tsx
+++ b/site/src/chapters/Why.tsx
@@ -6,7 +6,9 @@ import { NextChapter } from "../app/NextChapter";
 import { useSelectedType } from "../app/selectedType";
 import { useEngineData } from "../data/engineData";
 import { useTypesData } from "../data/typesData";
+import { useOffer } from "../engine/offer";
 import { useRun } from "../engine/useRun";
+import { describeOffer, OfferSwitches } from "./OfferSwitches";
 import { riverRows } from "./rivers";
 import { RiversChart } from "./RiversChart";
 import { shownType, TypePicker } from "./TypePicker";
@@ -19,8 +21,9 @@ export default function Why() {
   const type = shownType(selected, types);
   const name = types.find((t) => t.type_id === type)?.name ?? `Type ${type}`;
   const doc = engine.data;
+  const [offer, chooseOffer] = useOffer();
   const run = useRun(doc, doc?.constants.seed ?? 0);
-  const rows = useMemo(() => (doc && run ? riverRows(run, doc, type - 1) : null), [doc, run, type]);
+  const rows = useMemo(() => (doc && run ? riverRows(run, doc, type - 1, offer) : null), [doc, run, type, offer]);
   const error = site.error ?? engine.error;
 
   return (
@@ -35,10 +38,10 @@ export default function Why() {
         <p className="lede">
           <b>{name}</b>
           {selected === null ? " (the type that says yes most often; pick another below)" : ""}: out of 100 contacted on
-          each channel with a plain 3-month offer at 2%, sent after payday, how many open the message and how many say
-          yes: the rivers below. The message history is simulated, so these numbers show the method, not real behaviour.
+          each channel with {describeOffer(offer)}, how many open the message and how many say yes: the rivers below. The message history is simulated, so these numbers show the method, not real behaviour.
         </p>
         {types.length > 0 ? <TypePicker types={types} value={type} onChange={select} /> : null}
+        <OfferSwitches offer={offer} onChange={chooseOffer} />
         {error ? <p className="note">The data could not load: {error}</p> : null}
         {!rows && !error ? <p className="note">Loading the engine…</p> : null}
         {rows ? <RiversChart rows={rows} type={type} /> : null}
diff --git a/site/src/engine/decisionB.ts b/site/src/engine/decisionB.ts
new file mode 100644
index 0000000..7e8d243
--- /dev/null
+++ b/site/src/engine/decisionB.ts
@@ -0,0 +1,47 @@
+/** Decision B, whom to contact, in the browser: the same rule as spike/src/simulator/decision_b.py, parity-tested on a
+ * fixture the Python code wrote. rates[forest][type]: each forest's standardized chance of a yes per type (real data). */
+export type Label = "Robust" | "Leaning" | "Depends on assumptions";
+
+export interface Decision {
+  type_id: number;
+  rate: number;
+  contact: boolean;
+  /** Share of forests that agree with the decision. */
+  agree: number;
+  label: Label;
+  /** The value-to-cost ratio above which contacting this type pays (1 / its mean rate). */
+  breakEven: number;
+}
+
+/** Per type (1-10): contact or not at this value-to-cost ratio, how many forests agree, and the label. */
+export function decide(rates: readonly (readonly number[])[], ratio: number, robust: number, leaning: number): Decision[] {
+  const forests = rates.length;
+  const types = rates[0]?.length ?? 0;
+  const out: Decision[] = [];
+  for (let t = 0; t < types; t++) {
+    let pays = 0;
+    let sum = 0;
+    for (const row of rates) {
+      const r = row[t] ?? 0;
+      sum += r;
+      if (r * ratio > 1) pays += 1;
+    }
+    const share = pays / forests;
+    const contact = share >= 0.5;
+    const agree = contact ? share : 1 - share;
+    const label: Label = agree >= robust ? "Robust" : agree >= leaning ? "Leaning" : "Depends on assumptions";
+    const rate = sum / forests;
+    out.push({ type_id: t + 1, rate, contact, agree, label, breakEven: 1 / rate });
+  }
+  return out;
+}
+
+/** The slider's position (0-1000) as a ratio from 1 to 100 on a log scale, rounded to a whole number. */
+export function ratioAt(position: number): number {
+  return Math.round(10 ** ((Math.min(1000, Math.max(0, position)) / 1000) * 2));
+}
+
+/** The slider position for a ratio (the inverse of ratioAt, before rounding). */
+export function positionOf(ratio: number): number {
+  return Math.round((Math.log10(Math.min(100, Math.max(1, ratio))) / 2) * 1000);
+}
diff --git a/site/src/styles.css b/site/src/styles.css
index f343c1d..304cca9 100644
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -236,3 +236,20 @@ h1 .chip { vertical-align: middle; margin-left: 6px; letter-spacing: 0 }
   .tfig .chart { min-width: 560px }
   .tfig .chart.calib { min-width: 400px }
 }
+
+/* chapters 4-5: the offer builder and whom to contact */
+.switches { border: 1px solid var(--rule); border-radius: 14px; padding: 12px 16px 14px; margin: 0 0 16px; display: grid; gap: 10px; max-width: 760px }
+.switches legend { font: 600 0.95rem var(--font-body); padding: 0 6px; display: inline-flex; gap: 8px; align-items: center }
+.lever { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 8px }
+.lever .eyebrow { min-width: 128px }
+.lever label { display: inline-flex; align-items: center; gap: 6px; padding: 5px 12px; border: 1px solid var(--rule); border-radius: 999px; cursor: pointer; color: var(--dust); font-size: 0.9rem }
+.lever label.on { color: var(--night); background: var(--accent); border-color: var(--accent) }
+.lever input { position: absolute; opacity: 0; width: 1px; height: 1px }
+.lever label:has(input:focus-visible) { outline: 2px solid var(--accent); outline-offset: 2px }
+.contact { margin: 28px 0 8px; max-width: 760px }
+.ratio { display: grid; gap: 6px; margin: 12px 0 }
+.ratio input { width: 100%; max-width: 420px; accent-color: var(--accent) }
+.decisions { list-style: none; margin: 0 0 12px; padding: 0; display: grid; gap: 6px }
+.decisions li { display: grid; grid-template-columns: 26px minmax(0, 1fr) auto; gap: 2px 10px; align-items: center; padding: 6px 0; border-bottom: 1px solid var(--rule) }
+.decisions .meta { grid-column: 2 / 4; color: var(--dust); font: 500 12px var(--font-data) }
+.decisions li.no b { color: var(--dust); font-weight: 500 }
```

## Rules
- Only these six files: three new, three edited.
- **After your edits, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
