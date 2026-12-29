# Brief B-091: the copy sweep (exact-code brief; M7 part A2, review findings 5 and 6)

## Goal
The A2 design review found words a cold reader trips on: "On 2010" (it should be "In 2010"), "the rivers below" over a bar
chart, "66, retired, unknown", "Robust" meaning two things on chapter 5, "pays above 15.9×", "forests" and "the judge" in
body copy, the seed and rounding rule in chapter 2's body text, and chapter 4's "simulated" caveat far below its chart.
This brief fixes them: the words in `story.json` and `model-card.json`, the one-line summary of a persona's customer,
the contact list's meta line, a caption on chapter 4's chart, and chapter 2's sampling rule moved inside "Show as a table".

Apply exactly the diff below. The unit tests (`site/tests/`) must all pass.
**Do not edit any test.**

## Files to read (only these)
- Every path in this brief is relative to the project folder, `projects/customer-behavior-lab/`, which is your
  working directory. Never read or write at the repository root or anywhere outside the project folder.
- The seven files in the diff, only to apply the edits: `site/src/content/story.json`, `site/src/content/model-card.json`,
  `site/src/chapters/WhomToContact.tsx`, `site/src/chapters/personaView.ts`, `site/src/chapters/Why.tsx`,
  `site/src/chapters/TenKinds.tsx`, `site/src/styles.css`. **Do not open any other file.** Don't `cd`.
- Do not read `docs/`, `briefs/`, `reports/`, `site/tests/`, `site/e2e/` or `site/audit/`: everything you need is in this brief.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/chapters/TenKinds.tsx b/site/src/chapters/TenKinds.tsx
index 6fe495f..194c12a 100644
--- a/site/src/chapters/TenKinds.tsx
+++ b/site/src/chapters/TenKinds.tsx
@@ -78,9 +78,9 @@ export function TenKinds() {
                 ))}
               </tbody>
             </table>
+            <p className="note">{data.types.sampling.rule}</p>
           </details>
         ) : null}
-        {data ? <p className="note">{data.types.sampling.rule}</p> : null}
         {data ? <NextChapter from={2} /> : null}
       </div>
     </section>
diff --git a/site/src/chapters/WhomToContact.tsx b/site/src/chapters/WhomToContact.tsx
index c220691..22b9f86 100644
--- a/site/src/chapters/WhomToContact.tsx
+++ b/site/src/chapters/WhomToContact.tsx
@@ -1,5 +1,6 @@
 /** Whom to contact (decision B, chapter 5): a value-to-cost slider, and for each type contact or not, how many of the
- * 20 forests agree, the label and the type's break-even ratio. Real data (standardized); the ratio is illustrative. */
+ * 20 forests agree and the type's break-even ratio (no Robust/Leaning label here: on this page that word means the
+ * futures of the chart above, M7 A2). Real data (standardized); the ratio is illustrative. */
 import { useMemo, useState } from "react";
 import story from "../content/story.json";
 import type { EngineDoc } from "../data/schema-types";
@@ -34,7 +35,7 @@ export function WhomToContact({ block, names }: { block: EngineDoc["decision_b"]
             <span className="tname">{names[row.type_id] ?? `Type ${row.type_id}`}</span>
             <b>{row.contact ? WORDS.contact : WORDS.skip}</b>
             <span className="meta">
-              {row.label} · {WORDS.agree.replace("{n}", String(Math.round(row.agree * 20)))} ·{" "}
+              {WORDS.agree.replace("{n}", String(Math.round(row.agree * 20)))} ·{" "}
               {WORDS.break_even.replace("{r}", row.breakEven.toFixed(1))}
             </span>
           </li>
diff --git a/site/src/chapters/Why.tsx b/site/src/chapters/Why.tsx
index 32e068c..d3f106a 100644
--- a/site/src/chapters/Why.tsx
+++ b/site/src/chapters/Why.tsx
@@ -43,20 +43,27 @@ export default function Why() {
           <b>{name}</b>
           {selected === null && known ? " (the type that says yes most often; pick another below)" : ""}: out of 100 contacted on
           each channel with {describeOffer(offer)}, how many open the message and how many say
-          yes: the rivers below. The message history is simulated, so these numbers show the method, not real behaviour.
+          yes: the bars below. The message history is simulated, so these numbers show the method, not real behaviour.
         </p>
         <TypePicker types={types} value={type} onChange={select} />
         <OfferSwitches offer={offer} onChange={chooseOffer} />
         {error ? <p className="note">The data could not load: {error}</p> : null}
         {!rows && !error ? <p className="note">Loading the engine…</p> : null}
-        {rows ? <RiversChart rows={rows} type={type} /> : null}
+        {rows ? (
+          <figure className="riversfig">
+            <figcaption className="note">
+              <span className="chip syn">◇ Synthetic</span> Simulated rates: they don't match the real yes-rates in chapter 2.
+              Compare the channels with each other.
+            </figcaption>
+            <RiversChart rows={rows} type={type} />
+          </figure>
+        ) : null}
         {rows ? (
           <p className="note">
             Averages over 200 possible futures (chapter 5 shows them one by one). Yes on a call-back counts people who
             never opened the message but said yes when the bank called. These rates come from a simulated history of a
             different offer, and how each channel does follows the simulator's stated rules (chapter 7), not real
-            campaigns, so they don't match the real yes-rates in chapter 2: compare the channels with each other. What
-            AI personas said to this offer, and why some refused, is in chapter 3.
+            campaigns. What AI personas said to this offer, and why some refused, is in chapter 3.
           </p>
         ) : null}
         {rows && persona.data ? (
diff --git a/site/src/chapters/personaView.ts b/site/src/chapters/personaView.ts
index 858a4e3..37d4770 100644
--- a/site/src/chapters/personaView.ts
+++ b/site/src/chapters/personaView.ts
@@ -22,9 +22,11 @@ export function percent(p: number): string {
   return p < 0.005 ? "under 1%" : `${Math.round(p * 100)}%`;
 }
 
-/** Who the customer is, in one line: "56, blue-collar, married, 6 years of school". */
+/** Who the customer is, in one line: "56, blue-collar, married, 6 years of school"; an unknown marital status reads
+ * "marital status unknown". */
 export function whoLine(c: PersonaCustomer): string {
-  return `${c.age}, ${c.job}, ${c.marital}, ${c.education}`;
+  const marital = c.marital === "unknown" ? "marital status unknown" : c.marital;
+  return `${c.age}, ${c.job}, ${marital}, ${c.education}`;
 }
 
 const yesNo = (value: boolean | null) => (value === null ? "unknown" : value ? "yes" : "no");
diff --git a/site/src/content/model-card.json b/site/src/content/model-card.json
index 17958b7..418a040 100644
--- a/site/src/content/model-card.json
+++ b/site/src/content/model-card.json
@@ -8,7 +8,7 @@
       "mark": "●",
       "name": "Real",
       "what": "A Portuguese bank's phone campaigns for a term deposit, May 2008 to November 2010: who each customer was and whether they said yes. Public data (UCI Bank Marketing, CC BY 4.0; Moro, Cortez & Rita, 2014). Real means it comes from this data, including the models fitted on it.",
-      "used_for": "The galaxy and the ten customer types (chapters 1 and 2), and the random forest's estimate for each customer on chapter 3."
+      "used_for": "The galaxy and the ten customer types (chapters 1 and 2), and the random forest's estimate for each customer in chapter 3."
     },
     {
       "source": "synthetic",
@@ -46,8 +46,8 @@
     { "layer": "synthetic", "label": "Check 3: Robust calls that were right", "display": "40 of 40", "file": "reports/simulator_pilot.json", "pointer": "/check_3_labels/by_label/Robust/right", "value": 40 },
     { "layer": "ai-inferred", "label": "AI persona answers recorded for 2008–09 customers (three moments each)", "display": "6,174", "file": "site/public/data/v1/persona.json", "pointer": "/checks/answers", "value": 6174 },
     { "layer": "ai-inferred", "label": "Passed the automated checks (format, gate order, English, figures in the facts)", "display": "5,719", "file": "site/public/data/v1/persona.json", "pointer": "/checks/passed", "value": 5719 },
-    { "layer": "ai-inferred", "label": "Shown on chapter 3 (four customers per type, three moments)", "display": "120", "file": "site/public/data/v1/persona.json", "pointer": "/checks/shown", "value": 120 },
-    { "layer": "ai-inferred", "label": "Of those, left out by the judge's hand check", "display": "12", "file": "site/public/data/v1/persona.json", "pointer": "/checks/hand_left_out", "value": 12 }
+    { "layer": "ai-inferred", "label": "Shown in chapter 3 (four customers per type, three moments)", "display": "120", "file": "site/public/data/v1/persona.json", "pointer": "/checks/shown", "value": 120 },
+    { "layer": "ai-inferred", "label": "Of those, left out by Claude's hand check", "display": "12", "file": "site/public/data/v1/persona.json", "pointer": "/checks/hand_left_out", "value": 12 }
   ],
   "protocol": [
     "2010 was locked before any model was built, and opened once, on 2 December 2026, under rules written on 30 November; its results are chapter 6.",
diff --git a/site/src/content/story.json b/site/src/content/story.json
index 4b6e40f..7be1bef 100644
--- a/site/src/content/story.json
+++ b/site/src/content/story.json
@@ -2,7 +2,7 @@
   "written_by": "judge",
   "big_idea": "An algorithm learns from past data who is likely to say yes but can't see the person, so AI simulates each customer, from who they are, their situation and the moment, to understand how they might respond.",
   "meet": {
-    "result": "Tested once on 2010, a year no model saw, by rules written first: 1 pass (the overall yes-rate) and 2 misses (ranking customers, ordering the types).",
+    "result": "Tested once in 2010, a year no model saw, by rules written first: 1 pass (the overall yes-rate) and 2 misses (ranking customers, ordering the types).",
     "to_trust": "The test, chapter 6",
     "to_contact": "Whom to contact, chapter 5"
   },
@@ -22,7 +22,7 @@
       "An algorithm learns from the past which types of customer are likely to say yes. But it can't see the person: even a customer it rates as likely can still say no, and it can't say why.",
       "Here AI simulates each customer as a persona, from who they are (their real bank data), their situation (a synthetic financial background) and the moment the offer arrives, and lets each one answer in their own words."
     ],
-    "honest": "These are AI personas, not the customers' own words. They don't predict who will say yes; they add why someone might not. On 2010 they disagreed with the algorithm both where it was wrong and where it was right (chapter 6).",
+    "honest": "These are AI personas, not the customers' own words. They don't predict who will say yes; they add why someone might not. In 2010 they disagreed with the algorithm both where it was wrong and where it was right (chapter 6).",
     "call": "The bank's call, word for word",
     "estimate": "The algorithm's estimate",
     "estimate_note": "chance of a yes",
@@ -31,7 +31,7 @@
     "moments": "Three moments",
     "moments_note": "The same call on three sampled days. The moments come from a synthetic background, so they show how circumstances change an answer, not how real people vary. The algorithm's estimate is the same for all three.",
     "card": "Show the persona's card",
-    "card_note": "Everything the persona was told, sentence by sentence. The money background, bank habits and staff notes are synthetic, written by this project's generator; the judge wrote the note templates.",
+    "card_note": "Everything the persona was told, sentence by sentence. The money background, bank habits and staff notes are synthetic, written by this project's generator; Claude, the project's reviewer, wrote the note templates.",
     "so_what": "Read the reasons, not the verdicts: the reason that comes up most is the next thing to test with real customers.",
     "footer": "Recorded {recorded} with {model}, before the 2010 data was opened. How the four were chosen: {rule} How the answers were checked: chapter 7.",
     "stopped": {
@@ -58,7 +58,7 @@
   "trust": {
     "h1": "What held up on a year no model saw",
     "lede": [
-      "On 2010, a year no model saw, the algorithm's predictions were tested once, by rules written before the results were opened. The bank called a very different list that year: 52 in 100 said yes, against 9 in 100 before.",
+      "In 2010, a year no model saw, the algorithm's predictions were tested once, by rules written before the results were opened. The bank called a very different list that year: 52 in 100 said yes, against 9 in 100 before.",
       "The channel simulator of chapters 4 and 5 is synthetic and could not be tested on real outcomes."
     ],
     "rules_title": "The 2010 test, rule by rule",
@@ -72,7 +72,7 @@
       "types": "The ten types alone",
       "forest_types": "The algorithm with the types"
     },
-    "chart_title": "Predicted share of yeses on 2010, against what happened",
+    "chart_title": "Predicted share of yeses in 2010, against what happened",
     "band": "Close enough: within 10 points",
     "observed": "What really happened",
     "per_type_title": "Type by type",
@@ -127,19 +127,19 @@
     },
     "example": "the story's example",
     "assumptions": "Differences between offers follow this project's stated assumptions (chapter 7), not measured behaviour.",
-    "recorded": "AI persona answers to this call are on chapter 3.",
+    "recorded": "AI persona answers to this call are in chapter 3.",
     "not_recorded": "AI persona answers are recorded for the example call and three one-change calls (plain words or jargon, 3 or 12 months, 2% or 3%), all sent as the example is; this offer has none."
   },
   "contact": {
     "title": "Whom to contact",
-    "lede": "From real data: 20 random forests, each trained on a different resample of the 2008–09 customers, estimate each type's chance of a yes, with everyone set to the same contact and campaign so the types compare fairly. Contacting a type pays when that chance times the value of a yes is more than the cost of a contact.",
+    "lede": "From real data: 20 versions of the algorithm, each trained on a different resample of the 2008–09 customers, estimate each type's chance of a yes, with everyone set to the same contact and campaign so the types compare fairly. Contacting a type pays when that chance times the value of a yes is more than the cost of a contact.",
     "slider": "A yes is worth {r} times the cost of a contact",
     "illustrative": "Illustrative: set it to your own numbers.",
     "contact": "Contact",
     "skip": "Don't contact",
-    "agree": "{n} of 20 forests agree",
-    "break_even": "pays above {r}×",
-    "caveat": "The 20 forests agree with each other on 2008–09. On 2010, the algorithm's order of the types did not hold (chapter 6)."
+    "agree": "{n} of 20 versions agree",
+    "break_even": "worth contacting above {r}×",
+    "caveat": "The 20 versions agree with each other on 2008–09. In 2010, the algorithm's order of the types did not hold (chapter 6)."
   },
   "calls": {
     "label": "The call",
@@ -156,7 +156,7 @@
   },
   "refusals": {
     "title": "Why they refuse, in the personas' words",
-    "lede": "Every recorded refusal of the example call by this type's AI personas, sorted into fixed themes by the local model (the judge hand-checked a sample). Each theme has a lever a bank could try.",
+    "lede": "Every recorded refusal of the example call by this type's AI personas, sorted into fixed themes by the local model (Claude, the project's reviewer, hand-checked a sample). Each theme has a lever a bank could try.",
     "lever": "Untested idea",
     "caveat": "The personas were stricter than real customers in 2010 (chapter 6), so read these as reasons to test, not as shares of real customers.",
     "of": "{n} refusals, from every recorded customer of this type (chapter 3 shows four of them)",
diff --git a/site/src/styles.css b/site/src/styles.css
index afad13c..8f1913d 100644
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -103,6 +103,7 @@ h2 { font-size: clamp(1.7rem, 4vw, 2.8rem); line-height: 1.02; max-width: 20ch }
 .tc[data-type="9"] { --c: var(--type-9); --d: var(--type-9-dim) } .tc[data-type="10"] { --c: var(--type-10); --d: var(--type-10-dim) }
 
 /* chapter 4: the rivers */
+.riversfig { margin: 0; display: grid; gap: 8px; max-width: 760px }
 .rivers { max-width: 760px; margin-bottom: 24px }
 .riverlist { list-style: none; margin: 0; padding: 0; display: grid; gap: 14px }
 .river { display: grid; grid-template-columns: 84px minmax(0, 1fr) 56px; gap: 10px; align-items: center }
```

## Rules
- Only these seven files; exactly the lines in the diff, with small targeted edits (never rewrite a whole file).
- Copy every character from the diff: the en dash in "2008–09", the "×" sign, the "◇" glyph and the straight apostrophes.
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run test && npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run build`
