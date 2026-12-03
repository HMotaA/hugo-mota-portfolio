# Brief B-030: a speed meter for phones and the tab icon (spec brief + exact edits)

## Goal
1. Create `site/src/app/FpsMeter.tsx` (spec below: you write the code).
2. Apply the three diffs below exactly (`Shell.tsx`, `styles.css`, `index.html`).
3. Create `site/public/favicon.svg` exactly as given.

The tests in `site/tests/fps.test.tsx` and all other tests must pass. **Do not edit any test.**

## Why
The owner checks the galaxy's speed on an iPhone, where Safari has no console. Opening any page with `?fps` must show
the frame rate on screen. The live site also logs a 404 for the missing tab icon.

## Files to read (only these)
- `site/tests/fps.test.tsx`
- `site/src/app/Shell.tsx`, `site/src/styles.css`, `site/index.html` (you edit them)
- **Do not open any other file.** Don't `cd`. Don't run `npm install`.

## 1. `site/src/app/FpsMeter.tsx` (spec; write exactly these rules, with no extra conditions)
Start with this comment:
```ts
/** A speed meter for checking the galaxy on a phone, where there is no console: open any page with ?fps and, after a
 * 2-second settle, it counts frames for 5 seconds and shows the result in a corner. Invisible without ?fps. */
```
Imports: `useEffect`, `useState` from `react`; `useLocation` from `react-router`.

```ts
export const SETTLE_MS = 2000;
export const MEASURE_MS = 5000;

/** Frames per second over a run of requestAnimationFrame timestamps (ms): (frames - 1) / elapsed seconds. */
export function fpsFrom(timestamps: readonly number[]): number
//   fewer than 2 stamps -> 0; first = stamps[0], last = stamps[last]; last > first ? ((n - 1) * 1000) / (last - first) : 0

/** True when the query string asks for the meter (?fps, ?fps=1, ...). */
export function wantsMeter(search: string): boolean
//   new URLSearchParams(search).has("fps")

export function FpsMeter()
//   on = wantsMeter(useLocation().search); text state starts as "Measuring speed…" (the ellipsis is one character, U+2026)
//   useEffect, depending on [on]: if !on, do nothing. Otherwise run a requestAnimationFrame loop:
//     the first frame's time is `start`; from SETTLE_MS after start, push each frame's time to `stamps`;
//     keep requesting frames while now - start < SETTLE_MS + MEASURE_MS; then set text to
//     `${fpsFrom(stamps).toFixed(1)} fps over ${MEASURE_MS / 1000} s` and stop.
//     Clean-up: cancelAnimationFrame on the pending frame.
//   Render: null when !on; otherwise <p className="fps" role="status">{text}</p>
```

## 2. Diffs (apply exactly, one hunk at a time with the edit tool)
```diff
diff --git a/site/src/app/Shell.tsx b/site/src/app/Shell.tsx
index d0c0324..5e67da5 100644
--- a/site/src/app/Shell.tsx
+++ b/site/src/app/Shell.tsx
@@ -2,6 +2,7 @@
 import { useEffect } from "react";
 import { NavLink, Outlet, useLocation } from "react-router";
 import { CHAPTERS, chapterByPath } from "./chapters";
+import { FpsMeter } from "./FpsMeter";
 import { useSelectedType, withType } from "./selectedType";
 
 export const SITE_NAME = "Customer Behavior Lab";
@@ -35,6 +36,7 @@ export function Shell() {
       <main id="main" tabIndex={-1}>
         <Outlet />
       </main>
+      <FpsMeter />
     </>
   );
 }
```
```diff
diff --git a/site/src/styles.css b/site/src/styles.css
index 5c47588..dd3b225 100644
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -95,3 +95,5 @@ h2 { font-size: clamp(1.7rem, 4vw, 2.8rem); line-height: 1.02; max-width: 20ch }
 .astable caption { text-align: left; color: var(--dust); padding-bottom: 6px }
 .astable th, .astable td { text-align: left; padding: 4px 16px 4px 0; border-bottom: 1px solid var(--rule) }
 
+/* speed meter (?fps), for checking the galaxy on a phone */
+.fps { position: fixed; right: max(12px, env(safe-area-inset-right, 0px)); bottom: max(12px, env(safe-area-inset-bottom, 0px)); z-index: 30; margin: 0; padding: 6px 12px; border-radius: 999px; background: var(--accent); color: var(--night); font: 600 13px var(--font-data); font-variant-numeric: tabular-nums }
```
```diff
diff --git a/site/index.html b/site/index.html
index 78b3e71..2b26571 100644
--- a/site/index.html
+++ b/site/index.html
@@ -4,6 +4,7 @@
     <meta charset="utf-8" />
     <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
     <meta name="robots" content="noindex" />
+    <link rel="icon" href="/favicon.svg" type="image/svg+xml" />
     <title>Customer Behavior Lab</title>
   </head>
   <body>
```

## 3. `site/public/favicon.svg` (copy exactly; an image asset, the one place hex colours are allowed: they are the
night, two type pastels, the gold accent and type 7 from `design/DESIGN.md`)
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="#090d18"/><circle cx="11" cy="20" r="3" fill="#dea3a9"/><circle cx="17" cy="13" r="3" fill="#87d4c5"/><circle cx="23" cy="8" r="3.4" fill="#f8ca65"/><circle cx="21" cy="21" r="2.4" fill="#94a6f0"/></svg>
```

## How to work
- Create the new files with the write tool; edit the others with small targeted edits only.
- Run commands from the current folder; don't `cd`. If a check fails, fix `FpsMeter.tsx` with small targeted edits.

## Rules
- Only these five files. No new dependencies. No colour literals in TypeScript or CSS, no `console`.
- These must pass: `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`,
  `npm --prefix site run build`.
