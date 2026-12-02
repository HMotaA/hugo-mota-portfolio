# Brief B-025d: galaxy labels that never collide or clip (spec brief + exact edits)

## Goal
1. Create `site/src/galaxy/labels.ts` with the function below (spec: you write the code).
2. Apply the diff to `site/src/chapters/GalaxyCanvas.tsx` exactly (small targeted edits, one hunk at a time).
3. Apply the diff to `site/src/styles.css` exactly.

The tests in `site/tests/galaxy-labels.test.ts` and all other tests must pass. **Do not edit any test.**

## Why (the judge's ui-audit found it)
At 1,440 px three type labels sat on top of each other and one hid under the heading; at 375 px labels were cut off at
the right edge. Labels must stay inside the canvas, never overlap each other or the page text, and the chosen type's
label must always show.

## Files to read (only these)
- `site/tests/galaxy-labels.test.ts`
- `site/src/chapters/GalaxyCanvas.tsx` and `site/src/styles.css` (you edit them)
- **Do not open any other file.** `LabelPlace` (from `./scene`) is `{ x: number; y: number; visible: boolean }`: a
  point's projected position on the canvas in CSS pixels. Don't `cd`. Don't run `npm install`.

## 1. `site/src/galaxy/labels.ts` (spec; write exactly these rules, with no extra conditions)
Start the file with this comment:
```ts
/** Where the galaxy's labels go this frame: each kept inside the canvas, none on top of another. The chosen type's
 * label is placed first so it always shows; then the other types in type order; then the ring ticks. A label that
 * would overlap one already placed, or an obstacle (the page text over the canvas), is hidden for this frame. */
import type { LabelPlace } from "./scene";
```
Exports:
```ts
/** A label's top-left corner in CSS pixels, and whether to show it. */
export interface LabelSpot { left: number; top: number; visible: boolean }
export interface Box { left: number; top: number; width: number; height: number }
export const EDGE = 8;   // keep labels this far inside the canvas
export const GAP = 4;    // minimum space between two shown labels

/** Type labels sit centred above their point; tick labels start just right of theirs, centred vertically. Both are
 * clamped inside [EDGE, canvas - EDGE] when they fit. sizes give each label's [width, height] in CSS pixels. */
export function layoutLabels(
  types: readonly LabelPlace[],
  typeSizes: readonly (readonly [number, number])[],
  ticks: readonly LabelPlace[],
  tickSizes: readonly (readonly [number, number])[],
  canvas: { width: number; height: number },
  selectedIndex: number | null,
  obstacles: readonly Box[] = [],
): { types: LabelSpot[]; ticks: LabelSpot[] }
```
Rules:
- Two boxes overlap when they come closer than `GAP` on both axes:
  `a.left < b.left + b.width + GAP && b.left < a.left + a.width + GAP && a.top < b.top + b.height + GAP && b.top < a.top + a.height + GAP`.
- `clampX(x, w) = min(max(x, EDGE), max(EDGE, canvas.width - EDGE - w))`; `clampY` the same with height.
- `placed` starts as a copy of `obstacles`.
- Order of the type labels: if `selectedIndex` is a valid index (0 ≤ i < types.length), that one first, then all others
  in index order; otherwise index order.
- For each type label i in that order (size `[w, h]`, missing sizes count as `[0, 0]`):
  box = `{ left: clampX(x - w / 2, w), top: clampY(y - h - 6, h), width: w, height: h }`;
  visible = `place.visible && no box in placed overlaps it`; if visible, push it to `placed`.
- Then each tick i in index order: box = `{ left: clampX(x + 8, w), top: clampY(y - h / 2, h), width: w, height: h }`,
  same visibility rule, same push.
- Return spots in the input order (`types[i]`, `ticks[i]`), each `{ left, top, visible }`.

## 2. Diff for `site/src/chapters/GalaxyCanvas.tsx` (apply exactly)
```diff
diff --git a/site/src/chapters/GalaxyCanvas.tsx b/site/src/chapters/GalaxyCanvas.tsx
index 415b820..23ef774 100644
--- a/site/src/chapters/GalaxyCanvas.tsx
+++ b/site/src/chapters/GalaxyCanvas.tsx
@@ -2,7 +2,8 @@
  * type labels pinned to their groups every frame without re-rendering React. */
 import { useEffect, useRef } from "react";
 import type { Galaxy } from "../data/load";
-import type { GalaxyScene, LabelPlace } from "../galaxy/scene";
+import { layoutLabels, type Box, type LabelSpot } from "../galaxy/labels";
+import type { GalaxyScene } from "../galaxy/scene";
 
 interface Props {
   galaxy: Galaxy;
@@ -26,18 +27,39 @@ export function GalaxyCanvas({ galaxy, names, selected, onSelect, reducedMotion
     if (!el) return;
     let live = true;
     let observer: ResizeObserver | null = null;
-    const move = (node: HTMLElement | null | undefined, p: LabelPlace | undefined) => {
-      if (!node || !p) return;
-      node.style.transform = `translate(${p.x.toFixed(1)}px, ${p.y.toFixed(1)}px)`;
-      node.hidden = !p.visible;
+    const move = (node: HTMLElement | null | undefined, spot: LabelSpot | undefined) => {
+      if (!node || !spot) return;
+      node.style.transform = `translate(${spot.left.toFixed(1)}px, ${spot.top.toFixed(1)}px)`;
+      node.style.visibility = spot.visible ? "visible" : "hidden";
     };
+    /** Each block of page text that floats over the canvas (desktop layout), in canvas pixels; none when the text
+     * sits above the canvas (phones). */
+    const obstacles = (): Box[] => {
+      const blocks = el.closest(".stage")?.querySelectorAll(".copy .inner > *") ?? [];
+      const c = el.getBoundingClientRect();
+      return [...blocks]
+        .map((b) => b.getBoundingClientRect())
+        .filter((r) => r.bottom > c.top && r.top < c.bottom)
+        .map((r) => ({ left: r.left - c.left, top: r.top - c.top, width: r.width, height: r.height }));
+    };
+    const size = (node: HTMLElement | null | undefined): readonly [number, number] =>
+      node ? [node.offsetWidth, node.offsetHeight] : [0, 0];
     void import("../galaxy/scene").then(({ createGalaxyScene }) => {
       if (!live) return;
       const s = createGalaxyScene(el, galaxy, {
         reducedMotion,
         onLabels: (types, ticks) => {
-          types.forEach((p, i) => move(typeLabels.current[i], p));
-          ticks.forEach((p, i) => move(tickLabels.current[i], p));
+          const spots = layoutLabels(
+            types,
+            typeLabels.current.map(size),
+            ticks,
+            tickLabels.current.map(size),
+            { width: el.clientWidth, height: el.clientHeight },
+            selectedNow.current === null ? null : selectedNow.current - 1,
+            obstacles(),
+          );
+          spots.types.forEach((spot, i) => move(typeLabels.current[i], spot));
+          spots.ticks.forEach((spot, i) => move(tickLabels.current[i], spot));
         },
       });
       scene.current = s;
```

## 3. Diff for `site/src/styles.css` (apply exactly)
```diff
diff --git a/site/src/styles.css b/site/src/styles.css
index cf0257a..5c47588 100644
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -57,12 +57,14 @@ h2 { font-size: clamp(1.7rem, 4vw, 2.8rem); line-height: 1.02; max-width: 20ch }
 .sky canvas { position: absolute; inset: 0; width: 100%; height: 100%; display: block; cursor: grab; touch-action: pan-y }
 .labels { position: absolute; inset: 0; pointer-events: none }
 .labels button, .labels span { position: absolute; left: 0; top: 0; white-space: nowrap }
-.labels button { pointer-events: auto; font: 600 12px var(--font-body); color: var(--star); border: 0; padding: 2px 6px; border-radius: 999px; background: var(--veil-soft); cursor: pointer; margin: -22px 0 0 -40px }
+.labels button { pointer-events: auto; font: 600 12px var(--font-body); color: var(--star); border: 0; padding: 2px 6px; border-radius: 999px; background: var(--veil-soft); cursor: pointer }
 .labels button.sel { color: var(--night); background: var(--accent) }
-.labels span.tick { font: 500 11px var(--font-data); color: var(--dust); margin: -8px 0 0 8px }
+.labels span.tick { font: 500 11px var(--font-data); color: var(--dust) }
 .copy { position: absolute; top: 0; left: 0; right: 0; z-index: 2; pointer-events: none; padding-block: 40px 0; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)) }
 .copy .inner { max-width: 1080px; margin: 0 auto }
-.copy .lede { max-width: 44ch; margin: 0 }
+.copy .inner > * { width: fit-content }
+.copy .lede { max-width: 44ch; margin: 0; text-shadow: 0 0 6px var(--night), 0 0 14px var(--night), 0 0 24px var(--night) }
+.copy h1 { text-shadow: 0 0 18px var(--night) }
 .q { color: var(--accent) }
 .dock { padding-block: 20px 56px; display: grid; gap: 14px }
 .readout { font-family: var(--font-display); font-size: clamp(1.05rem, 2vw, 1.3rem); max-width: 44ch; line-height: 1.3; margin: 0; text-wrap: balance }
@@ -75,7 +77,7 @@ h2 { font-size: clamp(1.7rem, 4vw, 2.8rem); line-height: 1.02; max-width: 20ch }
 }
 
 /* chapter 2: 100 real customers per type */
-.gallery { display: grid; grid-template-columns: repeat(auto-fill, minmax(176px, 1fr)); gap: 22px 18px; margin-bottom: 24px }
+.gallery { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 22px 18px; margin-bottom: 24px }
 .tcard { display: grid; gap: 4px; background: none; border: 0; padding: 10px; border-radius: 14px; text-align: left; color: inherit; font: inherit; cursor: pointer }
 .tcard:hover, .tcard[aria-pressed="true"] { background: var(--panel) }
 .tcard[aria-pressed="true"] { outline: 1px solid var(--accent) }
```

## How to work
- Create `labels.ts` with the write tool. Apply each hunk of the two diffs with a small targeted edit; never rewrite
  a whole file. Lines starting with `-` are removed, `+` added, the rest are context.
- Run commands from the current folder; don't `cd`. If a check fails, fix `labels.ts` with small targeted edits.

## Rules
- Only these three files. No new dependencies. No colour literals, no `console`.
- These must pass: `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`,
  `npm --prefix site run build`. (The judge runs the end-to-end tests.)
