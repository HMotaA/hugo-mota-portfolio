# Brief B-072: chapter 6's badges get their own class, and its charts keep readable labels on phones (exact-code brief; M6b)

## Goal
Two fixes found by the new layout and CSS checks (plan `docs/plans/M6b-audit-fixes.md`, F1 and F2):
1. Chapter 6's Pass/Miss/Result badge reused the class `verdict`, which chapter 5's verdict sentence already owns, so
   chapter 5's sentence showed as a tiny uppercase pill. The badge becomes `rbadge`; chapter 5 keeps `verdict`.
2. On phones, chapter 6's chart labels rendered at about 10.5 px. Slightly wider charts (they scroll inside their
   frame) bring them to about 11.2 px.

Apply exactly the diff below. The tests in `site/tests/styles.test.ts` and `site/tests/chapter6.test.tsx` must pass,
and all other tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/src/chapters/Trust.tsx` and `site/src/styles.css`, only to apply the edits. **Do not open any other file.**
  Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/chapters/Trust.tsx b/site/src/chapters/Trust.tsx
index 6d92808..3b6b7f7 100644
--- a/site/src/chapters/Trust.tsx
+++ b/site/src/chapters/Trust.tsx
@@ -15,7 +15,7 @@ function Rules({ lines }: { lines: readonly RuleLine[] }) {
     <ul className="rules">
       {lines.map((line) => (
         <li key={line.rule}>
-          <span className={`verdict ${line.passes === null ? "result" : line.passes ? "pass" : "miss"}`}>
+          <span className={`rbadge ${line.passes === null ? "result" : line.passes ? "pass" : "miss"}`}>
             {line.passes === null ? "Result" : line.passes ? "Pass" : "Miss"}
           </span>
           <b>{line.rule}.</b> {line.text}
diff --git a/site/src/styles.css b/site/src/styles.css
index 614d2a7..23b4efb 100644
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -199,8 +199,8 @@ h1 .chip { vertical-align: middle; margin-left: 6px; letter-spacing: 0 }
 /* chapter 6: can we trust it? */
 .rules { list-style: none; margin: 0 0 24px; padding: 0; display: grid; gap: 10px; max-width: 72ch }
 .rules li { line-height: 1.5 }
-.verdict { display: inline-block; min-width: 44px; margin-right: 8px; padding: 1px 8px; border-radius: 999px; font: 600 11px var(--font-data); text-transform: uppercase; letter-spacing: 0.04em; text-align: center; border: 1px solid var(--rule) }
-.verdict.pass { color: var(--star) } .verdict.miss { color: var(--dust); border-style: dashed } .verdict.result { color: var(--dust) }
+.rbadge { display: inline-block; min-width: 44px; margin-right: 8px; padding: 1px 8px; border-radius: 999px; font: 600 11px var(--font-data); text-transform: uppercase; letter-spacing: 0.04em; text-align: center; border: 1px solid var(--rule) }
+.rbadge.pass { color: var(--star) } .rbadge.miss { color: var(--dust); border-style: dashed } .rbadge.result { color: var(--dust) }
 .tfig { margin: 8px 0 20px; max-width: 760px }
 .chart { width: 100%; height: auto; display: block }
 .chart text { font: 12px var(--font-data); fill: var(--dust) }
@@ -233,8 +233,8 @@ h1 .chip { vertical-align: middle; margin-left: 6px; letter-spacing: 0 }
 .chart.calib { max-width: 460px }
 @media (max-width: 600px) {
   .tfig { overflow-x: auto }
-  .tfig .chart { min-width: 560px }
-  .tfig .chart.calib { min-width: 400px }
+  .tfig .chart { min-width: 600px }
+  .tfig .chart.calib { min-width: 420px }
 }
 
 /* chapters 4-5: the offer builder and whom to contact */
```

## Rules
- Only these two files; exactly the lines in the diff, with small targeted edits (never rewrite a whole file).
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
