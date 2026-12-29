# Brief B-086: the legend explains the rail, and phone-sized rail labels (exact-code brief, edits to two files)

## Goal
Apply exactly the edits below to `site/src/map/MapLegend.tsx` and `site/src/map/map.css`. The tests in
`site/tests/map-legend.test.tsx` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/map/MapLegend.tsx` and `site/src/map/map.css` (only the lines the diff names)
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `site/public/`, `site/design/`, `site/tests/`** or any
  other file. Never install anything.

## Context
M8, the scroll map. The rail now shows "2018*" and "No year"; the line legend explains both. On phones the stage is
about 375 px wide, so the rail labels get a larger size inside the phone block, which stays last in the stylesheet.

## The edits (the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/map/MapLegend.tsx b/site/src/map/MapLegend.tsx
index 2b1d71b..b8f5a9f 100644
--- a/site/src/map/MapLegend.tsx
+++ b/site/src/map/MapLegend.tsx
@@ -38,7 +38,8 @@ export function MapLegend({ board, step }: Props) {
       <p className="map-legend-national">National: {P2.format(board.nacional.porcentaje)}%</p>
       {step >= 2 ? (
         <p className="map-legend-lines">
-          Lines: people still abroad in 2018, by year of leaving; width by count. 2018 covers part of the year.
+          Lines: people still abroad in 2018, by year of leaving; width by count. 2018* covers part of the year. No
+          year: the year was not declared.
         </p>
       ) : null}
     </div>
diff --git a/site/src/map/map.css b/site/src/map/map.css
index 1607d5c..caf5431 100644
--- a/site/src/map/map.css
+++ b/site/src/map/map.css
@@ -122,4 +122,9 @@
   .map-steps > li[aria-current="step"] > h3 {
     border-inline-start: var(--space-focus-ring-width) solid var(--accent);
   }
+
+  /* The stage is about 375 px wide here, so 36 units read at about 13 px. */
+  .map-rail-label {
+    font-size: 36px;
+  }
 }
```

Reference ran: `npm --prefix site run check` (typecheck, lint, 77 of 77 tests, build), 2026-12-19.

## Known pitfalls
- The legend sentence is split over two lines inside the JSX text, exactly as shown; JSX joins them with one space.
- The new CSS rule goes inside the `@media (max-width: 820px)` block, before its closing brace.

## How to work
- Small, targeted edits with the edit tool; never rewrite a whole file. Run commands from the current folder; don't
  `cd`. Keep your reasoning short.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only edit `site/src/map/MapLegend.tsx` and `site/src/map/map.css`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/map-legend.test.tsx`
