# Brief B-094: the gold accent marks one thing per chapter (exact-code brief; M7 part A2, F3 at its minimum)

## Goal
The gold accent was on about 7 kinds of element per chapter, and on a data series in chapter 6. After this brief,
every page keeps gold only on the current-chapter pill and the focus ring, plus one element per chapter (the
hand-off link on chapters 1-4 and 6, the decision on chapter 5's fan, the closing link on chapter 7). Eyebrows,
selected types and cards, the run button, the slider and the caveat boxes go neutral; a caveat says "Caveat" in words.
Chapter 6's "algorithm with the types" triangles become `star`. DESIGN.md already states the rule.

Apply exactly the diff below. The unit tests (`site/tests/`) must all pass.
**Do not edit any test.**

## Files to read (only these)
- Every path in this brief is relative to the project folder, `projects/customer-behavior-lab/`, which is your
  working directory. Never read or write at the repository root or anywhere outside the project folder.
- `site/src/styles.css`, `site/src/chapters/TrustCharts.tsx`, `site/src/chapters/trustView.ts` and
  `site/src/app/NextChapter.tsx`, only to apply the edits. **Do not open any other file.** Don't `cd`.
- Do not read `docs/`, `briefs/`, `design/`, `reports/`, `site/tests/` or `site/e2e/`: everything you need is in
  this brief.

## Apply exactly this diff; change nothing else
```diff
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -39,7 +39,7 @@
 .typelist { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 8px }
 .typelist button { width: 100%; display: grid; grid-template-columns: auto 1fr; gap: 2px 10px; align-items: center; text-align: left; color: inherit; font: inherit; background: none; border: 1px solid var(--rule); border-radius: 14px; padding: 10px 12px; cursor: pointer }
 .typelist button:hover { background: var(--panel) }
-.typelist button[aria-pressed="true"] { background: var(--panel); border-color: var(--accent) }
+.typelist button[aria-pressed="true"] { background: var(--panel); border-color: var(--star) }
 .typelist .num { grid-row: span 2 }
 .tname { font-weight: 600; font-size: 0.95rem; line-height: 1.25 }
 .tmeta { font: 500 12px var(--font-data); color: var(--dust) }
@@ -58,14 +58,15 @@
 .labels { position: absolute; inset: 0; pointer-events: none }
 .labels button, .labels span { position: absolute; left: 0; top: 0; white-space: nowrap }
 .labels button { pointer-events: auto; font: 600 12px var(--font-body); color: var(--star); border: 0; padding: 2px 6px; border-radius: 999px; background: var(--veil-soft); cursor: pointer }
-.labels button.sel { color: var(--night); background: var(--accent) }
+.labels button.sel { color: var(--night); background: var(--star) }
 .labels span.tick { font: 500 12px var(--font-data); color: var(--dust) }
 .copy { position: absolute; top: 0; left: 0; right: 0; z-index: 2; pointer-events: none; padding-block: 40px 0; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)) }
 .copy .inner { max-width: 1080px; margin: 0 auto }
 .copy .inner > * { width: fit-content }
 .copy .lede { max-width: 44ch; margin: 0; text-shadow: 0 0 6px var(--night), 0 0 14px var(--night), 0 0 24px var(--night) }
 .copy h1 { text-shadow: 0 0 18px var(--night) }
-.q { color: var(--accent) }
+.eyebrow:has(.q) { color: var(--star) }
+.q { color: var(--dust) }
 .dock { padding-block: 20px 56px; display: grid; gap: 14px }
 .readout { font-family: var(--font-display); font-size: clamp(1.05rem, 2vw, 1.3rem); max-width: 44ch; line-height: 1.3; margin: 0; text-wrap: balance }
 .note { color: var(--dust); margin: 0 }
@@ -80,7 +81,7 @@
 .gallery { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 22px 18px; margin-bottom: 24px }
 .tcard { display: grid; gap: 4px; background: none; border: 0; padding: 10px; border-radius: 14px; text-align: left; color: inherit; font: inherit; cursor: pointer }
 .tcard:hover, .tcard[aria-pressed="true"] { background: var(--panel) }
-.tcard[aria-pressed="true"] { outline: 1px solid var(--accent) }
+.tcard[aria-pressed="true"] { outline: 1px solid var(--star) }
 .figs { display: grid; grid-template-columns: repeat(10, 1fr); gap: 4px; margin-bottom: 8px; max-width: 150px }
 .fig { aspect-ratio: 1; border-radius: 50%; display: block; background: var(--c) }
 .fig.no { background: var(--d); transform: scale(0.6) }
@@ -135,7 +136,8 @@
 .picker { display: grid; justify-items: start; gap: 6px; margin: 0 0 16px }
 .controls .picker { margin: 0 }
 .picker select { font: 500 14px var(--font-body); color: var(--star); background: var(--panel); border: 1px solid var(--rule); border-radius: 10px; padding: 8px 10px; max-width: 100% }
-.btn { font: 600 14px var(--font-body); color: var(--night); background: var(--accent); border: 0; border-radius: 999px; padding: 9px 18px; cursor: pointer }
+.btn { font: 600 14px var(--font-body); color: var(--night); background: var(--star); border: 0; border-radius: 999px; padding: 9px 18px; cursor: pointer }
+.btn:hover:not(:disabled) { background: var(--accent) }
 .btn:disabled { opacity: 0.5; cursor: default }
 .verdict { font-family: var(--font-display); font-size: clamp(1.05rem, 2vw, 1.3rem); line-height: 1.3; max-width: 52ch; margin: 0 0 14px; text-wrap: balance }
 .ch .note { max-width: 72ch }
@@ -174,13 +176,16 @@
 .nextch { max-width: 62ch; margin: 40px 0 8px; padding-top: 18px; border-top: 1px solid var(--rule); display: grid; gap: 8px }
 .nextch p { margin: 0; font-family: var(--font-display); font-size: 1.1rem; line-height: 1.35; text-wrap: balance }
 .nextch a { color: var(--accent); font: 600 14px var(--font-body); justify-self: start }
+/* chapter 5's one accent is its decision (the leading channel on the fan), so its hand-off link is a plain link */
+.nextch[data-from="5"] a { color: var(--star); text-decoration: underline }
 
 .riverhead { margin: 0 0 10px; color: var(--faint); font: 500 12px var(--font-data); text-transform: uppercase; letter-spacing: 0.04em }
 .riverhead span:last-child { text-align: right }
 
 
 /* chapter 3: the AI personas */
-.honest { max-width: 62ch; margin: 0 0 24px; padding: 12px 16px; border-left: 3px solid var(--accent); background: var(--panel); border-radius: 0 10px 10px 0 }
+.honest { max-width: 62ch; margin: 0 0 24px; padding: 12px 16px; border: 1px solid var(--rule); background: var(--panel); border-radius: 10px }
+.honest::before { content: "Caveat"; display: block; margin-bottom: 4px; color: var(--dust); font: 500 12px var(--font-data); letter-spacing: 0.08em; text-transform: uppercase }
 .call { margin: 8px 0 28px; max-width: 70ch }
 .call blockquote { margin: 6px 0 0; font-size: 1.05rem; line-height: 1.5 }
 .people { list-style: none; margin: 0 0 28px; padding: 0; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 380px), 1fr)); gap: 16px }
@@ -263,7 +268,7 @@
 .lever label:has(input:focus-visible) { outline: 2px solid var(--accent); outline-offset: 2px }
 .contact { margin: 28px 0 8px; max-width: 760px }
 .ratio { display: grid; gap: 6px; margin: 12px 0 }
-.ratio input { width: 100%; max-width: 420px; accent-color: var(--accent); background: transparent }
+.ratio input { width: 100%; max-width: 420px; accent-color: var(--star); background: transparent }
 .decisions { list-style: none; margin: 0 0 12px; padding: 0; display: grid; gap: 6px }
 .decisions li { display: grid; grid-template-columns: 26px minmax(0, 1fr) auto; gap: 2px 10px; align-items: center; padding: 6px 0; border-bottom: 1px solid var(--rule) }
 .decisions .meta { grid-column: 2 / 4; color: var(--dust); font: 500 12px var(--font-data) }
--- a/site/src/chapters/TrustCharts.tsx
+++ b/site/src/chapters/TrustCharts.tsx
@@ -151,14 +151,14 @@
         </path>
       ))}
       {testBlock.map((c, i) => (
-        <path key={`t${i}`} d={markPath("triangle", at(c.predicted), y(c.observed), 5)} style={{ fill: "var(--accent)" }}>
+        <path key={`t${i}`} d={markPath("triangle", at(c.predicted), y(c.observed), 5)} style={{ fill: MARK.forest_types.color }}>
           <title>{`${WORDS.test_block}: predicted ${pct(c.predicted)}, real ${pct(c.observed)}`}</title>
         </path>
       ))}
       <g className="legend">
         <path d={markPath("circle", size + 8, 40, 4.5)} style={{ fill: "var(--star)" }} />
         <text x={size + 18} y={44}>Held out</text>
-        <path d={markPath("triangle", size + 8, 64, 5)} style={{ fill: "var(--accent)" }} />
+        <path d={markPath("triangle", size + 8, 64, 5)} style={{ fill: MARK.forest_types.color }} />
         <text x={size + 18} y={68}>Test block</text>
         <text x={size + 2} y={96} className="note">Dashed: exact</text>
       </g>
--- a/site/src/chapters/trustView.ts
+++ b/site/src/chapters/trustView.ts
@@ -13,7 +13,7 @@
 export const MARK: Record<SystemId, { shape: "circle" | "square" | "triangle"; color: string }> = {
   forest: { shape: "circle", color: "var(--star)" },
   types: { shape: "square", color: "var(--dust)" },
-  forest_types: { shape: "triangle", color: "var(--accent)" },
+  forest_types: { shape: "triangle", color: "var(--star)" },
 };
 
 /** A share as a whole percentage: 0.4528 -> "45%". */
--- a/site/src/app/NextChapter.tsx
+++ b/site/src/app/NextChapter.tsx
@@ -15,7 +15,7 @@
   if (line === undefined) return null;
   const next = chapterNumber(from + 1);
   return (
-    <nav className="nextch" aria-label="Next chapter">
+    <nav className="nextch" aria-label="Next chapter" data-from={from}>
       <p>{line}</p>
       <Link to={`${next.path}${withOffer(withType("", selected), offer)}`}>
         Chapter {next.n}: {next.title} →
```

## Rules
- Only these four files; exactly the lines in the diff, with small targeted edits (never rewrite a whole file).
- Make one edit at a time (not several edits to the same file at once).
- In `TrustCharts.tsx` the same line change appears twice (two triangle paths): change both.
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run test && npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run build`
