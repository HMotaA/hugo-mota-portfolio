# Brief B-095: chapter 1's lede is star white over the galaxy (exact-code brief; M7 part A2, F2, found at the merge)

## Goal
Chapter 1's lede sits over the turning galaxy. Measured at each word's real colour (dust grey), one word is 10.1% under
3:1 at 1,024 px, over the 10% bar. In star white, with the same halo, the worst lede word is 1.7%. This brief changes
one declaration.

Apply exactly the diff below. The unit tests (`site/tests/`) must all pass.
**Do not edit any test.**

## Files to read (only these)
- Every path in this brief is relative to the project folder, `projects/customer-behavior-lab/`, which is your
  working directory. Never read or write at the repository root or anywhere outside the project folder.
- `site/src/styles.css`, only to apply the edit. **Do not open any other file.** Don't `cd`.
- Do not read `docs/`, `briefs/`, `design/`, `reports/`, `site/tests/` or `site/e2e/`: everything you need is in
  this brief.

## Apply exactly this diff; change nothing else
```diff
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -63,7 +63,7 @@
 .copy { position: absolute; top: 0; left: 0; right: 0; z-index: 2; pointer-events: none; padding-block: 40px 0; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)) }
 .copy .inner { max-width: 1080px; margin: 0 auto }
 .copy .inner > * { width: fit-content }
-.copy .lede { max-width: 30ch; margin: 0; text-shadow: 0 0 6px var(--night), 0 0 14px var(--night), 0 0 24px var(--night) }
+.copy .lede { max-width: 30ch; margin: 0; color: var(--star); text-shadow: 0 0 6px var(--night), 0 0 14px var(--night), 0 0 24px var(--night) }
 .copy h1 { text-shadow: 0 0 18px var(--night) }
 .eyebrow:has(.q) { color: var(--star) }
 .q { color: var(--dust) }
```

## Rules
- Only this file; exactly the line in the diff, as one small targeted edit (never rewrite the whole file).
- Every file ends with a newline.
- **After your edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run test && npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run build`
