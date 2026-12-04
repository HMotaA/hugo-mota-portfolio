# Brief B-073: chapter 5 says the exact count of futures, and its table scrolls in its own frame (exact-code brief; M6c)

## Goal
Two fixes found by the interaction sweep (plan `docs/plans/M6c-sweep-fixes.md`, approved):
1. The verdict rounded 159 of 200 futures to "80%" next to the label "Leaning", although 80% or more is "Robust". The
   verdict, the table and the label explanation now say the exact count ("159 of 200"; Robust is 160 or more).
2. On phones, "Show as a table" pushed the whole page sideways. The table now sits in the scrolling frame the other
   tables use.

Apply exactly the diff below. The tests in `site/tests/chapters45.test.tsx` and `site/tests/fan.test.ts` must pass, and
all other tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/src/chapters/fan.ts` and `site/src/chapters/Try.tsx`, only to apply the edits. **Do not open any other file.**
  Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/chapters/Try.tsx b/site/src/chapters/Try.tsx
index aa574d0..28b1fb0 100644
--- a/site/src/chapters/Try.tsx
+++ b/site/src/chapters/Try.tsx
@@ -46,8 +46,8 @@ export default function Try() {
         <p className="lede">
           One offer ({describeOffer(offer)}), four channels, and 200 possible futures drawn from the simulated message
           history. Each dot is one future's acceptance rate. The label says how often the leading
-          channel stays within 1 point of the best: <b>Robust</b> (80% of futures or more), <b>Leaning</b> (50–80%),
-          <b> Depends on assumptions</b> (under 50%). The numbers show the method, not real behaviour. Change
+          channel stays within 1 point of the best: <b>Robust</b> (160 of 200 futures or more), <b>Leaning</b> (100
+          to 159), <b>Depends on assumptions</b> (under 100). The numbers show the method, not real behaviour. Change
           the offer below the chart.
         </p>
         <div className="controls">
@@ -75,33 +75,37 @@ export default function Try() {
             <p className="note">{hasRecordedCall(offer) ? story.builder.recorded : story.builder.not_recorded}</p>
             <details className="astable">
               <summary>Show as a table</summary>
-              <table>
-                <caption>
-                  {name}: acceptance over {fan.n} futures
-                </caption>
-                <thead>
-                  <tr>
-                    <th scope="col">Channel</th>
-                    <th scope="col">Median</th>
-                    <th scope="col">Middle 80%</th>
-                    <th scope="col">Within 1 point of the best</th>
-                    <th scope="col">Label</th>
-                  </tr>
-                </thead>
-                <tbody>
-                  {fan.rows.map((row) => (
-                    <tr key={row.channel}>
-                      <th scope="row">{row.label}</th>
-                      <td>{row.median.toFixed(1)}%</td>
-                      <td>
-                        {row.p10.toFixed(1)}–{row.p90.toFixed(1)}%
-                      </td>
-                      <td>{Math.round(row.pWithin * 100)}% of futures</td>
-                      <td>{labelFor(row.pWithin, doc.constants)}</td>
+              <div className="tablewrap" role="region" aria-label="The 200 futures as a table" tabIndex={0}>
+                <table>
+                  <caption>
+                    {name}: acceptance over {fan.n} futures
+                  </caption>
+                  <thead>
+                    <tr>
+                      <th scope="col">Channel</th>
+                      <th scope="col">Median</th>
+                      <th scope="col">Middle 80%</th>
+                      <th scope="col">Within 1 point of the best</th>
+                      <th scope="col">Label</th>
                     </tr>
-                  ))}
-                </tbody>
-              </table>
+                  </thead>
+                  <tbody>
+                    {fan.rows.map((row) => (
+                      <tr key={row.channel}>
+                        <th scope="row">{row.label}</th>
+                        <td>{row.median.toFixed(1)}%</td>
+                        <td>
+                          {row.p10.toFixed(1)}–{row.p90.toFixed(1)}%
+                        </td>
+                        <td>
+                          {Math.round(row.pWithin * fan.n)} of {fan.n}
+                        </td>
+                        <td>{labelFor(row.pWithin, doc.constants)}</td>
+                      </tr>
+                    ))}
+                  </tbody>
+                </table>
+              </div>
             </details>
             <p className="note">
               White ticks are medians; the ring marks the leading channel's middle 80%. Futures from seed {seed}: Run
diff --git a/site/src/chapters/fan.ts b/site/src/chapters/fan.ts
index 8cf9298..961695a 100644
--- a/site/src/chapters/fan.ts
+++ b/site/src/chapters/fan.ts
@@ -128,8 +128,9 @@ export function fanData(run: Run, doc: EngineDoc, t: number, offer: Offer = doc.
 
 export function verdictText(fan: Fan, typeName: string): string {
   const lead = fan.rows[fan.leader];
-  const p = Math.round((lead?.pWithin ?? 0) * 100);
-  let text = `${lead?.label ?? ""} leads for ${typeName}: within 1 point of the best in ${p}% of ${fan.n} futures (${fan.label})`;
+  // The exact count of futures (M6c): a rounded percentage could cross the label's threshold (159 of 200 showed as 80%).
+  const k = Math.round((lead?.pWithin ?? 0) * fan.n);
+  let text = `${lead?.label ?? ""} leads for ${typeName}: within 1 point of the best in ${k} of ${fan.n} futures (${fan.label})`;
   if (fan.equivalents.length > 0) {
     const eqLabels = fan.equivalents.map((i) => fan.rows[i]?.label ?? "");
     text += `, as good: ${eqLabels.join(", ")}`;
```

## Rules
- Only these two files; exactly the lines in the diff, with small targeted edits (never rewrite a whole file).
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
