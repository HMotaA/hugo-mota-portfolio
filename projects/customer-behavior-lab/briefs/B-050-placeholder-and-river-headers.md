# Brief B-050: placeholder headers and the rivers' column heading (exact-code brief; from the second story audit)

## Goal
A second cold reader found placeholder chapters headed differently from built ones ("Chapter 3 of 7" against
"4 · question"), and the rivers' right-hand number unlabelled. Apply exactly the diff below. The tests in
`site/tests/app.test.tsx` and `site/tests/rivers.test.tsx` must pass, and all other tests keep passing.
**Do not edit any test.**

## Files to read (only these)
- `site/src/app/ChapterPlaceholder.tsx`, `site/src/chapters/RiversChart.tsx`, `site/src/styles.css`, only to apply
  the edits. **Do not open any other file.** Don't `cd`.

## Apply exactly this diff (lines with `-` go, lines with `+` come); change nothing else
```diff
diff --git a/site/src/app/ChapterPlaceholder.tsx b/site/src/app/ChapterPlaceholder.tsx
index 5c3f010..c74754a 100644
--- a/site/src/app/ChapterPlaceholder.tsx
+++ b/site/src/app/ChapterPlaceholder.tsx
@@ -12,9 +12,10 @@ export function ChapterPlaceholder({ chapter }: { chapter: Chapter }) {
   return (
     <section className="ch" aria-labelledby={`chapter-${chapter.n}`}>
       <div className="wrap">
-        <p className="eyebrow">Chapter {chapter.n} of 7</p>
+        <p className="eyebrow">
+          {chapter.n} · <span className="q">{chapter.question}</span>
+        </p>
         <h1 id={`chapter-${chapter.n}`}>{chapter.title}</h1>
-        <p className="lede">{chapter.question}</p>
         {teaser.map((text) => (
           <p key={text} className="teaser">
             {text}
diff --git a/site/src/chapters/RiversChart.tsx b/site/src/chapters/RiversChart.tsx
index d082c30..a8b9e59 100644
--- a/site/src/chapters/RiversChart.tsx
+++ b/site/src/chapters/RiversChart.tsx
@@ -9,6 +9,11 @@ const pct = (v: number): string => `${v.toFixed(2)}%`;
 export function RiversChart({ rows, type }: { rows: RiverRow[]; type: number }) {
   return (
     <div className="rivers tc" data-type={type}>
+      <p className="river riverhead" aria-hidden="true">
+        <span>Channel</span>
+        <span>Out of 100 contacted</span>
+        <span>Yes</span>
+      </p>
       <ul className="riverlist">
         {rows.map((row) => (
           <li className="river" key={row.channel}>
diff --git a/site/src/styles.css b/site/src/styles.css
index 0b88627..2a3712a 100644
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -166,3 +166,5 @@ h1 .chip { vertical-align: middle; margin-left: 6px; letter-spacing: 0 }
 .nextch p { margin: 0; font-family: var(--font-display); font-size: 1.1rem; line-height: 1.35; text-wrap: balance }
 .nextch a { color: var(--accent); font: 600 14px var(--font-body); justify-self: start }
 
+.riverhead { margin: 0 0 10px; color: var(--faint); font: 500 11px var(--font-data); text-transform: uppercase; letter-spacing: 0.04em }
+.riverhead span:last-child { text-align: right }
```

## Rules
- Only these three files; small edits, never a rewrite.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
