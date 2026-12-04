# Brief B-074: chapters 3-5 hold their layout while their data loads (exact-code brief; M6d)

## Goal
Chapter 5 jumped while it loaded (layout shift 0.11 on a laptop and 0.20 on a phone), and CI's Lighthouse check
failed on it. The jumps:
- the type picker appeared late and made the controls row 23 px taller;
- the chart replaced a one-line note;
- "Whom to contact" rendered before the chart, then was pushed down.

With this diff, the picker is always drawn (disabled, "Loading…", until the types arrive), the chart's space is
reserved while the engine loads, and "Whom to contact" appears with the chart. Plan: `docs/plans/M6d-layout-shift.md`
(approved).

Apply exactly the diff below. The tests in `site/tests/type-picker.test.tsx` must pass, and all other tests keep
passing. **Do not edit any test.**

## Files to read (only these)
- `site/src/chapters/TypePicker.tsx`, `site/src/chapters/Try.tsx`, `site/src/chapters/Why.tsx`,
  `site/src/chapters/Persona.tsx` and `site/src/styles.css`, only to apply the edits. **Do not open any other file.**
  Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/chapters/Persona.tsx b/site/src/chapters/Persona.tsx
index 6416102..95c899d 100644
--- a/site/src/chapters/Persona.tsx
+++ b/site/src/chapters/Persona.tsx
@@ -119,7 +119,7 @@ export default function Persona() {
           </p>
         ))}
         <p className="honest">{WORDS.honest}</p>
-        {types.length > 0 ? <TypePicker types={types} value={type} onChange={select} /> : null}
+        <TypePicker types={types} value={type} onChange={select} />
         {error ? <p className="note">The data could not load: {error}</p> : null}
         {!doc && !error ? <p className="note">Loading the personas…</p> : null}
         {doc ? (
diff --git a/site/src/chapters/Try.tsx b/site/src/chapters/Try.tsx
index 28b1fb0..142753b 100644
--- a/site/src/chapters/Try.tsx
+++ b/site/src/chapters/Try.tsx
@@ -51,13 +51,17 @@ export default function Try() {
           the offer below the chart.
         </p>
         <div className="controls">
-          {types.length > 0 ? <TypePicker types={types} value={type} onChange={select} /> : null}
+          <TypePicker types={types} value={type} onChange={select} />
           <button type="button" className="btn" onClick={runAgain} disabled={!fan}>
             Run again
           </button>
         </div>
         {error ? <p className="note">The data could not load: {error}</p> : null}
-        {!fan && !error ? <p className="note">Loading the engine…</p> : null}
+        {!fan && !error ? (
+          <div className="fanfig" aria-busy="true">
+            <p className="note fanwait">Loading the engine…</p>
+          </div>
+        ) : null}
         {fan && doc ? (
           <>
             <div className="fanfig">
@@ -113,7 +117,7 @@ export default function Try() {
             </p>
           </>
         ) : null}
-        {doc ? <WhomToContact block={doc.decision_b} names={names} /> : null}
+        {fan && doc ? <WhomToContact block={doc.decision_b} names={names} /> : null}
         <BenchNote doc={doc} />
         {fan ? <NextChapter from={5} /> : null}
       </div>
diff --git a/site/src/chapters/TypePicker.tsx b/site/src/chapters/TypePicker.tsx
index 5a76ed7..889fbb3 100644
--- a/site/src/chapters/TypePicker.tsx
+++ b/site/src/chapters/TypePicker.tsx
@@ -20,7 +20,9 @@ export function TypePicker({ types, value, onChange }:
   return (
     <label className="picker">
       <span className="eyebrow">Type</span>
-      <select value={value} onChange={(event) => onChange(Number(event.target.value))}>
+      {/* While the types load, the same control, disabled, holds its place so nothing below moves (M6d). */}
+      <select value={value} disabled={sorted.length === 0} onChange={(event) => onChange(Number(event.target.value))}>
+        {sorted.length === 0 ? <option value={value}>Loading…</option> : null}
         {sorted.map((t) => (
           <option key={t.type_id} value={t.type_id}>
             {t.type_id} · {t.name}
diff --git a/site/src/chapters/Why.tsx b/site/src/chapters/Why.tsx
index 667f605..c18bd5b 100644
--- a/site/src/chapters/Why.tsx
+++ b/site/src/chapters/Why.tsx
@@ -44,7 +44,7 @@ export default function Why() {
           each channel with {describeOffer(offer)}, how many open the message and how many say
           yes: the rivers below. The message history is simulated, so these numbers show the method, not real behaviour.
         </p>
-        {types.length > 0 ? <TypePicker types={types} value={type} onChange={select} /> : null}
+        <TypePicker types={types} value={type} onChange={select} />
         <OfferSwitches offer={offer} onChange={chooseOffer} />
         {error ? <p className="note">The data could not load: {error}</p> : null}
         {!rows && !error ? <p className="note">Loading the engine…</p> : null}
diff --git a/site/src/styles.css b/site/src/styles.css
index 23b4efb..3a89a19 100644
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -124,7 +124,8 @@ h2 { font-size: clamp(1.7rem, 4vw, 2.8rem); line-height: 1.02; max-width: 20ch }
 /* chapter 5: the fan */
 .fanfig { background: var(--panel); border-radius: 14px; padding: 12px 12px 4px; max-width: 860px; margin-bottom: 14px }
 canvas.fan { width: 100%; height: 300px; display: block }
-@media (max-width: 640px) { canvas.fan { height: 280px } }
+.fanwait { height: 300px; margin: 0; display: grid; place-items: center }
+@media (max-width: 640px) { canvas.fan, .fanwait { height: 280px } }
 
 /* chapters 4 and 5: badges in headings, controls, the verdict */
 h1 .chip { vertical-align: middle; margin-left: 6px; letter-spacing: 0 }
```

## Rules
- Only these five files; exactly the lines in the diff, with small targeted edits (never rewrite a whole file).
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
