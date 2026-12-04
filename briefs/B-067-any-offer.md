# Brief B-067: chapters 4 and 5 can show any of the 16 offers (exact-code brief; M5b plan, section 2)

## Goal
One engine run already holds all 16 offers on 4 channels; chapters 4 and 5 only ever read the example offer. This
brief adds `site/src/engine/offer.ts` (the `Offer` type, the `?offer=after-plain-3-2` URL value and the `useOffer`
hook), types `offerIndex` with `Offer`, and lets `fanData` and `riverRows` take an offer (the example offer when none
is given, so nothing changes yet on the pages). Apply exactly the diff below. The tests in `site/tests/offer.test.tsx`
must pass, and all other tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/src/engine/acceptance.ts`, `site/src/chapters/fan.ts`, `site/src/chapters/rivers.ts`, only to apply the edits;
  `offer.ts` is new, created whole from the diff. **Do not open any other file.** Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/chapters/fan.ts b/site/src/chapters/fan.ts
index 91d9820..8cf9298 100644
--- a/site/src/chapters/fan.ts
+++ b/site/src/chapters/fan.ts
@@ -5,6 +5,7 @@
 import type { EngineDoc } from "../data/schema-types";
 import { fanSlice, offerIndex } from "../engine/acceptance";
 import { summarize, type Label } from "../engine/summary";
+import type { Offer } from "../engine/offer";
 import type { Run } from "../engine/run";
 import { CHANNEL_LABEL, DISPLAY_CHANNELS, type Channel, engineChannel } from "./rivers";
 
@@ -72,9 +73,10 @@ export function quantile(values: readonly number[], q: number): number {
 /*  fanData                                                            */
 /* ------------------------------------------------------------------ */
 
-export function fanData(run: Run, doc: EngineDoc, t: number): Fan {
+/** The fan for type index t (0-9) and an offer (the document's example offer when none is given). */
+export function fanData(run: Run, doc: EngineDoc, t: number, offer: Offer = doc.example_offer): Fan {
   const d = run.dims;
-  const { o } = offerIndex(doc.levels, doc.example_offer);
+  const { o } = offerIndex(doc.levels, offer);
   const slice = fanSlice(run.A, d, t, o);
   const summary = summarize(slice, d.n, d.C, doc.constants);
 
diff --git a/site/src/chapters/rivers.ts b/site/src/chapters/rivers.ts
index 3165ada..5384895 100644
--- a/site/src/chapters/rivers.ts
+++ b/site/src/chapters/rivers.ts
@@ -3,6 +3,7 @@
  * Channels are shown in the story's order; the engine keeps them alphabetical. */
 
 import type { EngineDoc } from "../data/schema-types";
+import type { Offer } from "../engine/offer";
 import type { Run } from "../engine/run";
 import { offerCount, offerIndex } from "../engine/acceptance";
 
@@ -26,11 +27,11 @@ export function engineChannel(doc: EngineDoc, channel: Channel): number {
   return c;
 }
 
-/** One row per channel, in display order, for type index t (0-9) and the document's example offer. */
-export function riverRows(run: Run, doc: EngineDoc, t: number): RiverRow[] {
+/** One row per channel, in display order, for type index t (0-9) and an offer (the example offer when none is given). */
+export function riverRows(run: Run, doc: EngineDoc, t: number, offer: Offer = doc.example_offer): RiverRow[] {
   const d = run.dims;
   const O = offerCount(d);
-  const { o, tau } = offerIndex(doc.levels, doc.example_offer);
+  const { o, tau } = offerIndex(doc.levels, offer);
 
   const result: RiverRow[] = [];
 
diff --git a/site/src/engine/acceptance.ts b/site/src/engine/acceptance.ts
index 315016f..8633b10 100644
--- a/site/src/engine/acceptance.ts
+++ b/site/src/engine/acceptance.ts
@@ -3,6 +3,7 @@
  * lock-in, rate, as in engine.json. */
 
 import type { EngineDoc } from "../data/schema-types";
+import type { Offer } from "./offer";
 
 /** The sizes of the axes: n futures, T types, C channels, then timing, clarity, lock-in, rate. */
 export interface Dims { n: number; T: number; C: number; tau: number; k: number; l: number; r: number }
@@ -63,7 +64,7 @@ export function decisionValues(A: ArrayLike<number>, d: Dims, axis: 0 | 1 | 2 |
 }
 
 /** An offer's index in engine order (timing, clarity, lock-in, rate) and its timing index; throws for an unknown level. */
-export function offerIndex(levels: EngineDoc["levels"], offer: EngineDoc["example_offer"]): { o: number; tau: number } {
+export function offerIndex(levels: EngineDoc["levels"], offer: Offer): { o: number; tau: number } {
   const tau = levels.timing.indexOf(offer.timing);
   const k = levels.clarity.indexOf(offer.clarity);
   const l = levels.lock_in_months.indexOf(offer.lock_in_months);
diff --git a/site/src/engine/offer.ts b/site/src/engine/offer.ts
new file mode 100644
index 0000000..23d4dc7
--- /dev/null
+++ b/site/src/engine/offer.ts
@@ -0,0 +1,54 @@
+/** An offer: its four levers. The chosen offer lives in the URL as ?offer=after-plain-3-2 (timing, clarity, lock-in in
+ * months, rate in % a year); the story's example offer writes nothing, so its links stay clean. */
+import { useCallback } from "react";
+import { useSearchParams } from "react-router";
+
+export interface Offer {
+  timing: "after_payday" | "before_payday";
+  clarity: "plain" | "jargon";
+  lock_in_months: 3 | 12;
+  rate_pct: 2 | 3;
+}
+
+export const EXAMPLE_OFFER: Offer = { timing: "after_payday", clarity: "plain", lock_in_months: 3, rate_pct: 2 };
+
+/** The offer for "after-plain-3-2" and the like; null for anything else. */
+export function parseOfferParam(value: string | null): Offer | null {
+  const m = value === null ? null : /^(after|before)-(plain|jargon)-(3|12)-(2|3)$/.exec(value);
+  if (!m) return null;
+  return {
+    timing: m[1] === "after" ? "after_payday" : "before_payday",
+    clarity: m[2] as Offer["clarity"],
+    lock_in_months: Number(m[3]) as Offer["lock_in_months"],
+    rate_pct: Number(m[4]) as Offer["rate_pct"],
+  };
+}
+
+/** The ?offer= value for an offer. */
+export function offerParam(offer: Offer): string {
+  return `${offer.timing === "after_payday" ? "after" : "before"}-${offer.clarity}-${offer.lock_in_months}-${offer.rate_pct}`;
+}
+
+export function sameOffer(a: Offer, b: Offer): boolean {
+  return a.timing === b.timing && a.clarity === b.clarity && a.lock_in_months === b.lock_in_months && a.rate_pct === b.rate_pct;
+}
+
+/** The search string with ?offer set to offer (removed for the example offer), other parameters kept in order. */
+export function withOffer(search: string, offer: Offer): string {
+  const params = new URLSearchParams(search);
+  if (sameOffer(offer, EXAMPLE_OFFER)) params.delete("offer");
+  else params.set("offer", offerParam(offer));
+  const text = params.toString();
+  return text ? `?${text}` : "";
+}
+
+/** [the chosen offer (the example when none or invalid), a setter that writes it to the URL]. */
+export function useOffer(): [Offer, (offer: Offer) => void] {
+  const [params, setParams] = useSearchParams();
+  const offer = parseOfferParam(params.get("offer")) ?? EXAMPLE_OFFER;
+  const choose = useCallback(
+    (next: Offer) => setParams((current) => new URLSearchParams(withOffer(current.toString(), next))),
+    [setParams],
+  );
+  return [offer, choose];
+}
```

## Rules
- Only these four files.
- **After your edits, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
