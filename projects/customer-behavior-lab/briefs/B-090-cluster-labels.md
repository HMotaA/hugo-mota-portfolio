# Brief B-090: every cluster on chapter 1 carries its name (exact-code brief; M7 part A2, F7)

## Goal
On chapter 1 the two biggest clusters, "Married graduates" and "Young single graduates", had no name: their usual label
spot, centred above the cluster, ran into the page text, so the collision rule hid them (plan
`docs/plans/M7-release-candidate.md` section 5, F7). This brief lets a type label try a few more spots next to its point
before it hides (below it, slid along its row, beside it), and draws the labels above the text veil on a darker pill so a
name over a bright cluster stays readable. The rule is recorded in `design/DESIGN.md` (Components, "Galaxy labels").

Apply exactly the diff below. The tests in `site/tests/galaxy-labels.test.ts` and
`site/e2e/galaxy-cluster-labels.spec.ts` must pass.
**Do not edit any test.**

## Files to read (only these)
- Every path in this brief is relative to the project folder, `projects/customer-behavior-lab/`, which is your
  working directory. Never read or write at the repository root or anywhere outside the project folder.
- `site/src/galaxy/labels.ts` and `site/src/styles.css`, only to apply the edits. **Do not open any other file.**
  Don't `cd`.
- Do not read `docs/`, `briefs/`, `reports/`, `design/`, `site/tests/` or `site/e2e/`: everything you need is in
  this brief.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/galaxy/labels.ts b/site/src/galaxy/labels.ts
index 1758dd6..9180d37 100644
--- a/site/src/galaxy/labels.ts
+++ b/site/src/galaxy/labels.ts
@@ -1,6 +1,7 @@
 /** Where the galaxy's labels go this frame: each kept inside the canvas, none on top of another. The chosen type's
- * label is placed first so it always shows; then the other types in type order; then the ring ticks. A label that
- * would overlap one already placed, or an obstacle (the page text over the canvas), is hidden for this frame. */
+ * label is placed first so it always shows; then the other types in type order; then the ring ticks. A type label
+ * tries a few spots around its point (typeBoxes); a label with no spot free of the labels already placed and of the
+ * obstacles (the page text over the canvas) is hidden for this frame. */
 import type { LabelPlace } from "./scene";
 
 /** A label's top-left corner in CSS pixels, and whether to show it. */
@@ -24,14 +25,37 @@ function clampY(y: number, h: number, ch: number): number {
   return Math.min(Math.max(y, EDGE), Math.max(EDGE, ch - EDGE - h));
 }
 
-function typeBox(p: LabelPlace, size: readonly [number, number], canvas: { width: number; height: number }): Box {
+export const REACH = 24; // a type label may start up to this far right of its point, or end this far left of it
+const STEP = 8;          // how finely a label slides along its row
+
+/** Where a type label may go, in order of preference: centred above its point (the usual place), centred below, then
+ * slid along the row above, then the row below (nearest the centre first, never further than REACH past the point;
+ * the spots just clear of the page text are among them),
+ * then beside the point. The first spot that is free is used. */
+function typeBoxes(
+  p: LabelPlace,
+  size: readonly [number, number],
+  canvas: { width: number; height: number },
+  obstacles: readonly Box[],
+): Box[] {
   const [w, h] = size;
-  return {
-    left: clampX(p.x - w / 2, w, canvas.width),
-    top: clampY(p.y - h - 6, h, canvas.height),
-    width: w,
-    height: h,
-  };
+  const centred = p.x - w / 2;
+  const slides: number[] = [];
+  for (let x = p.x - w - REACH; x <= p.x + REACH; x += STEP) slides.push(x);
+  // just clear of the page text, when that is within reach
+  for (const o of obstacles) for (const x of [o.left + o.width + GAP, o.left - GAP - w]) {
+    if (x >= p.x - w - REACH && x <= p.x + REACH) slides.push(x);
+  }
+  slides.sort((a, b) => Math.abs(a - centred) - Math.abs(b - centred));
+  const above = p.y - h - 6;
+  const below = p.y + 6;
+  const spots: [number, number][] = [
+    [centred, above], [centred, below],
+    ...slides.map((x): [number, number] => [x, above]),
+    ...slides.map((x): [number, number] => [x, below]),
+    [p.x + 8, p.y - h / 2], [p.x - w - 8, p.y - h / 2],
+  ];
+  return spots.map(([x, y]) => ({ left: clampX(x, w, canvas.width), top: clampY(y, h, canvas.height), width: w, height: h }));
 }
 
 function tickBox(p: LabelPlace, size: readonly [number, number], canvas: { width: number; height: number }): Box {
@@ -73,10 +97,11 @@ export function layoutLabels(
     const p = types[i];
     if (p === undefined) continue;
     const sz = typeSizes[i] ?? [0, 0];
-    const box = typeBox(p, sz, canvas);
-    const visible = p.visible && !placed.some((b) => overlaps(box, b));
-    typeSpots[i] = { left: box.left, top: box.top, visible };
-    if (visible) placed.push(box);
+    const boxes = typeBoxes(p, sz, canvas, obstacles);
+    const free = p.visible ? boxes.find((box) => !placed.some((b) => overlaps(box, b))) : undefined;
+    const box = free ?? boxes[0] ?? { left: 0, top: 0, width: 0, height: 0 };
+    typeSpots[i] = { left: box.left, top: box.top, visible: free !== undefined };
+    if (free) placed.push(free);
   }
 
   const tickSpots: LabelSpot[] = ticks.map(() => ({ left: 0, top: 0, visible: false }));
diff --git a/site/src/styles.css b/site/src/styles.css
index bc56870..94c8d37 100644
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -55,9 +55,9 @@ h2 { font-size: clamp(1.7rem, 4vw, 2.8rem); line-height: 1.02; max-width: 20ch }
 .stage::after { content: ""; position: absolute; inset: 0 auto 0 0; width: 46%; pointer-events: none; background: linear-gradient(90deg, var(--night) 0%, var(--veil-mid) 55%, var(--veil-0) 100%) }
 .sky { position: absolute; inset: 0 }
 .sky canvas { position: absolute; inset: 0; width: 100%; height: 100%; display: block; cursor: grab; touch-action: pan-y }
-.labels { position: absolute; inset: 0; pointer-events: none }
+.labels { position: absolute; inset: 0; z-index: 1; pointer-events: none }
 .labels button, .labels span { position: absolute; left: 0; top: 0; white-space: nowrap }
-.labels button { pointer-events: auto; font: 600 12px var(--font-body); color: var(--star); border: 0; padding: 2px 6px; border-radius: 999px; background: var(--veil-soft); cursor: pointer }
+.labels button { pointer-events: auto; font: 600 12px var(--font-body); color: var(--star); border: 0; padding: 2px 6px; border-radius: 999px; background: var(--veil-mid); cursor: pointer }
 .labels button.sel { color: var(--night); background: var(--accent) }
 .labels span.tick { font: 500 12px var(--font-data); color: var(--dust) }
 .copy { position: absolute; top: 0; left: 0; right: 0; z-index: 2; pointer-events: none; padding-block: 40px 0; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)) }
```

## Rules
- Only these two files; exactly the lines in the diff, with small targeted edits (never rewrite a whole file).
- In `labels.ts`, replace the whole `typeBox` function with `REACH`, `STEP` and `typeBoxes` as shown, and change only
  the lines shown inside `layoutLabels`. Keep `tickBox` and everything else as it is.
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run build && npm --prefix site run test -- tests/galaxy-labels.test.ts && npm --prefix site run e2e -- e2e/galaxy-cluster-labels.spec.ts --reporter=line && npm --prefix site run typecheck && npm --prefix site run lint`
