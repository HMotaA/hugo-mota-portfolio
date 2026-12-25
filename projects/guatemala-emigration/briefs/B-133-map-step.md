# Brief B-133: the map marks the step most in view (exact-code brief, edits to 1 file)

## Goal
Edit `site/src/map/ScrollMap.tsx` exactly as below. The tests must pass:
`site/tests/scroll-map.test.tsx`. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/map/ScrollMap.tsx`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `results/`, `site/public/`** or any other file.
  Never install anything.

## Context
The map marks the step (paragraph) most in view while the reader scrolls. The browser's observer lists only the steps
whose visibility just changed, and the page picked the largest among those. With step 2 fully in view and step 3
entering at 36%, only step 3 is reported, so the map moved to step 3: 40 of 40 loads ended on the wrong step. This
brief keeps the last report of every step and compares them all, and asks the observer to report more often.

## The edits (the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/map/ScrollMap.tsx b/site/src/map/ScrollMap.tsx
index 33c2b71..734b76d 100644
--- a/site/src/map/ScrollMap.tsx
+++ b/site/src/map/ScrollMap.tsx
@@ -13,8 +13,12 @@ export const REPO = "https://github.com/HMotaA/hugo-mota-portfolio";
 const N = new Intl.NumberFormat("en");
 const P2 = new Intl.NumberFormat("en", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
 
+// The observer reports a step again each time another twentieth of it comes into view or leaves it.
+const RATIOS = Array.from({ length: 20 }, (_, i) => (i + 1) / 20);
+type InView = { isIntersecting: boolean; intersectionRatio: number; step: number };
+
 /** The step of the entry most in view among those intersecting, or null when none is. */
-export function pickStep(entries: { isIntersecting: boolean; intersectionRatio: number; step: number }[]): number | null {
+export function pickStep(entries: InView[]): number | null {
   const seen = entries.filter((e) => e.isIntersecting);
   if (seen.length === 0) return null;
   return seen.reduce((a, b) => (b.intersectionRatio > a.intersectionRatio ? b : a)).step;
@@ -94,18 +98,18 @@ export function ScrollMap({ base }: { base: string }) {
   useEffect(() => {
     const list = steps.current;
     if (!ready || !list || typeof IntersectionObserver === "undefined") return;
+    // A callback lists only the steps that changed, so the last report of every step is kept and compared.
+    const last = new Map<number, InView>();
     const io = new IntersectionObserver(
       (entries) => {
-        const s = pickStep(
-          entries.map((e) => ({
-            isIntersecting: e.isIntersecting,
-            intersectionRatio: e.intersectionRatio,
-            step: Number((e.target as HTMLElement).dataset.step),
-          })),
-        );
+        for (const { isIntersecting, intersectionRatio, target } of entries) {
+          const n = Number((target as HTMLElement).dataset.step);
+          last.set(n, { isIntersecting, intersectionRatio, step: n });
+        }
+        const s = pickStep([...last.values()]);
         if (s !== null) setStep(s);
       },
-      { threshold: [0.25, 0.5, 0.75] },
+      { threshold: RATIOS },
     );
     for (const el of list.querySelectorAll("li[data-step]")) io.observe(el);
     return () => io.disconnect();
```

## How to work
- Small, targeted edits with the edit tool; never rewrite a whole file. Copy the lines exactly, spaces included.
- Run commands from the current folder; don't `cd`.
- In the diff, a leading `+`, `-` or space is the diff's own mark, not part of the line.

## Rules
- Only edit `site/src/map/ScrollMap.tsx`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/scroll-map.test.tsx`

Reference ran: `npm --prefix site run check` (207 of 207) and `npm --prefix site run e2e` (32 of 32 run, 1 skipped by design), 2026-12-24.
