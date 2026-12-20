# Brief B-087: put the scroll map on the page (exact-code brief, edits to one file)

## Goal
Apply exactly the edits below to `site/src/App.tsx`. The tests in `site/tests/app.test.tsx` must pass. Do not edit
any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/App.tsx`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`** or any other file. `ScrollMap` is exported from `site/src/map/ScrollMap.tsx` (written and tested);
  do not open or change it. Never install anything.

## Context
M8. The page lists its first section, "Where and when", in the nav and renders the scroll map after the nav, loading
its data from the site's base path.

## The edits (the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/App.tsx b/site/src/App.tsx
index 04c7420..81e670d 100644
--- a/site/src/App.tsx
+++ b/site/src/App.tsx
@@ -1,6 +1,8 @@
-// T-803 scaffold: the page shell with an empty section list. Sections (board, scroll map, manifest, information
-// desk, findings, limits and method) are added one brief at a time, in the order of docs/ui-plan.md.
-export const SECTIONS: readonly { id: string; title: string }[] = [];
+import { ScrollMap } from "./map/ScrollMap";
+
+// The page shell. Sections (board, scroll map, manifest, information desk, findings, limits and method) are added one
+// brief at a time, in the order of docs/ui-plan.md; the board will come before the map.
+export const SECTIONS: readonly { id: string; title: string }[] = [{ id: "map", title: "Where and when" }];
 
 export function App() {
   return (
@@ -18,6 +20,7 @@ export function App() {
             ))}
           </ol>
         </nav>
+        <ScrollMap base={import.meta.env.BASE_URL} />
       </main>
       <footer>
         <p>
```

Reference ran: `npm --prefix site run check` (typecheck, lint, 78 of 78 tests, build) and `npm --prefix site run
e2e` (8 of 8), 2026-12-19.

## Known pitfalls
- The import goes above the comment, as shown; keep the file's final newline.

## How to work
- Small, targeted edits with the edit tool; never rewrite the whole file. Run commands from the current folder;
  don't `cd`. Keep your reasoning short.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only edit `site/src/App.tsx`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/app.test.tsx`
