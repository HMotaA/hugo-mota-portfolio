# Brief B-092: the gap legend shares the band legend's layout (exact-code brief, one edit to one file)

## Goal
Apply exactly the edit below to `site/src/map/map.css`. The tests in `site/tests/map-css.test.ts` must pass. Do
not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/map/map.css` (only the lines the diff names)
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`** or any other file. Never install anything.

## Context
M8, the gap map. Its legend list (`.map-legend-gap`) showed default bullets; it now shares the band list's rule. The
judge also checks the result in the browser (`site/e2e/map.spec.ts`).

## The edit (the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/map/map.css b/site/src/map/map.css
index caf5431..542ba91 100644
--- a/site/src/map/map.css
+++ b/site/src/map/map.css
@@ -38,7 +38,8 @@
   color: var(--ink-muted);
 }
 
-.map-legend-bands {
+.map-legend-bands,
+.map-legend-gap {
   display: flex;
   flex-wrap: wrap;
   gap: var(--space-xs) var(--space-md);
```

Reference ran: `npm --prefix site run check` (89 of 89 tests, build) and `npm --prefix site run e2e` (11 of 11),
2026-12-19.

## Known pitfalls
- One selector line becomes two; change nothing else. Keep the file's final newline.

## How to work
- One targeted edit with the edit tool; never rewrite the file. Run commands from the current folder; don't `cd`.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only edit `site/src/map/map.css`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run lint && npm --prefix site run test -- tests/map-css.test.ts`
