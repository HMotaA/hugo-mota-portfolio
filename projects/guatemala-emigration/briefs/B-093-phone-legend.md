# Brief B-093: on phones the map and legend stay above the step text (exact-code brief, edits to one file)

## Goal
Apply exactly the edits below to `site/src/map/map.css`. The tests in `site/tests/map-css.test.ts` must pass. Do
not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/map/map.css` (only the lines the diff names)
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`** or any other file. Never install anything.

## Context
M8, the scroll map on phones. The step text used to scroll over the pinned map and its legend. Now, inside the phone
block, the pinned map and legend sit above the steps (`z-index: 3`), the map is capped at 32% of the screen height,
and the legend's spacing is compact, so the longest step fits below them on a 667 px screen. The judge checks the
result in the browser (`site/e2e/map.spec.ts`).

## The edits (the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/map/map.css b/site/src/map/map.css
index 542ba91..0a05839 100644
--- a/site/src/map/map.css
+++ b/site/src/map/map.css
@@ -100,7 +100,23 @@
     display: block;
   }
 
-  /* The panels are see-through; only the text box covers the map, at the bottom of the screen. */
+  /* The map and its legend stay on top; the step text scrolls beneath them and is read in the space below. */
+  .map-pin {
+    z-index: 3;
+  }
+
+  .map-stage {
+    max-height: 32vh;
+  }
+
+  /* A compact legend leaves room below the pinned block for the longest step on a 667 px screen. */
+  .map-legend p,
+  .map-legend ol,
+  .map-legend ul {
+    margin-block: var(--space-xs);
+  }
+
+  /* The panels are see-through; each text box sits at the bottom of the screen, below the pinned map. */
   .map-steps > li {
     min-height: 90vh;
     display: flex;
```

Reference ran: `npm --prefix site run check` (90 of 90 tests, build) and `npm --prefix site run e2e` (13 of 13),
2026-12-20.

## Known pitfalls
- Every new rule goes inside the `@media (max-width: 820px)` block, after `.map-body`, exactly as shown; the block
  stays last in the file.
- The comment line above the step panels changes too.
- Keep the file's final newline.

## How to work
- Small, targeted edits with the edit tool; never rewrite the file. Run commands from the current folder; don't `cd`.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only edit `site/src/map/map.css`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run lint && npm --prefix site run test -- tests/map-css.test.ts`
