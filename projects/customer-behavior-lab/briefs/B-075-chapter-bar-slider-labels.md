# Brief B-075: the chapter bar always shows where you are; the slider and the galaxy labels (exact-code brief; M7 A1)

## Goal
Four fixes from M7 part A1 (plan `docs/plans/M7-release-candidate.md`, approved):
1. **F8:** on the live site, chapters 2–7 marked no current chapter, because Pages serves `/types/` and the bar matched
   paths exactly. The bar now uses the same slash-tolerant lookup as the page title.
2. **F1:** the bar scrolls the current chapter fully into view, on load, on every chapter change, and once the fonts are
   in.
3. **F5:** the slider gets a transparent background (the accent draws its fill and thumb).
4. **F6:** a galaxy label stays hidden until its cluster has gathered, then fades in over 200 ms.

Apply exactly the diff below. The tests in `site/tests/galaxy-view.test.ts` must pass, and all other tests keep
passing. **Do not edit any test.**

## Files to read (only these)
- `site/src/app/Shell.tsx`, `site/src/chapters/GalaxyCanvas.tsx`, `site/src/galaxy/scene.ts`,
  `site/src/galaxy/view.ts` and `site/src/styles.css`, only to apply the edits. **Do not open any other file.** Don't
  `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/app/Shell.tsx b/site/src/app/Shell.tsx
index 5e67da5..7af0ea1 100644
--- a/site/src/app/Shell.tsx
+++ b/site/src/app/Shell.tsx
@@ -1,6 +1,6 @@
 /** The frame around every chapter: skip link, chapter bar (the chosen type travels with every link), main landmark. */
-import { useEffect } from "react";
-import { NavLink, Outlet, useLocation } from "react-router";
+import { useEffect, useRef } from "react";
+import { Link, Outlet, useLocation } from "react-router";
 import { CHAPTERS, chapterByPath } from "./chapters";
 import { FpsMeter } from "./FpsMeter";
 import { useSelectedType, withType } from "./selectedType";
@@ -15,22 +15,50 @@ export function pageTitle(pathname: string): string {
 export function Shell() {
   const { pathname } = useLocation();
   const [selected] = useSelectedType();
+  const current = chapterByPath(pathname)?.n;
 
   useEffect(() => {
     document.title = pageTitle(pathname);
   }, [pathname]);
 
+  // The current chapter is always fully visible in the bar (M7 A1, F1): the bar scrolls itself, never the page. Again
+  // once the web fonts are in, since they change the labels' widths.
+  const bar = useRef<HTMLDivElement>(null);
+  useEffect(() => {
+    const reveal = () => {
+      const el = bar.current;
+      const link = el?.querySelector<HTMLElement>("a[aria-current='page']");
+      if (!el || !link) return;
+      const b = el.getBoundingClientRect();
+      const l = link.getBoundingClientRect();
+      if (l.right > b.right) el.scrollLeft += l.right - b.right + 8;
+      else if (l.left < b.left) el.scrollLeft -= b.left - l.left + 8;
+    };
+    reveal();
+    void document.fonts?.ready.then(reveal);
+  }, [pathname]);
+
   return (
     <>
       <a className="skip" href="#main">Skip to content</a>
       <nav className="chapters" aria-label="Chapters">
-        <div className="wrap">
+        <div className="wrap" ref={bar}>
           <span className="brand">{SITE_NAME}</span>
-          {CHAPTERS.map((chapter) => (
-            <NavLink key={chapter.n} to={{ pathname: chapter.path, search: withType("", selected) }} end>
-              <b>{chapter.n}</b>{chapter.title}
-            </NavLink>
-          ))}
+          {CHAPTERS.map((chapter) => {
+            // The current chapter by the same slash-tolerant lookup as the page title: Pages serves /types/, and an
+            // exact path match marked no chapter there (M7 A1).
+            const here = chapter.n === current;
+            return (
+              <Link
+                key={chapter.n}
+                to={{ pathname: chapter.path, search: withType("", selected) }}
+                aria-current={here ? "page" : undefined}
+                className={here ? "active" : undefined}
+              >
+                <b>{chapter.n}</b>{chapter.title}
+              </Link>
+            );
+          })}
         </div>
       </nav>
       <main id="main" tabIndex={-1}>
diff --git a/site/src/chapters/GalaxyCanvas.tsx b/site/src/chapters/GalaxyCanvas.tsx
index 713a515..05944b4 100644
--- a/site/src/chapters/GalaxyCanvas.tsx
+++ b/site/src/chapters/GalaxyCanvas.tsx
@@ -19,6 +19,7 @@ export function GalaxyCanvas({ galaxy, names, selected, onSelect, reducedMotion
   const canvas = useRef<HTMLCanvasElement>(null);
   const typeLabels = useRef<(HTMLButtonElement | null)[]>([]);
   const tickLabels = useRef<(HTMLSpanElement | null)[]>([]);
+  const labelBox = useRef<HTMLDivElement>(null);
   const scene = useRef<GalaxyScene | null>(null);
   const selectedNow = useRef(selected);
 
@@ -48,7 +49,8 @@ export function GalaxyCanvas({ galaxy, names, selected, onSelect, reducedMotion
       if (!live) return;
       const s = createGalaxyScene(el, galaxy, {
         reducedMotion,
-        onLabels: (types, ticks) => {
+        onLabels: (types, ticks, opacity) => {
+          if (labelBox.current) labelBox.current.style.opacity = String(opacity);
           const spots = layoutLabels(
             types,
             typeLabels.current.map(size),
@@ -89,7 +91,7 @@ export function GalaxyCanvas({ galaxy, names, selected, onSelect, reducedMotion
         role="img"
         aria-label="31,294 bank customers as points, gathered into ten customer types. Height shows how likely each type is to say yes."
       />
-      <div className="labels">
+      <div className="labels" ref={labelBox}>
         {names.map((name, i) => (
           <button
             key={name}
diff --git a/site/src/galaxy/scene.ts b/site/src/galaxy/scene.ts
index 38e2bfb..021f3e1 100644
--- a/site/src/galaxy/scene.ts
+++ b/site/src/galaxy/scene.ts
@@ -9,7 +9,7 @@ import type { Galaxy } from "../data/load";
 import { color } from "../tokens";
 import { delays, heightOf, mulberry32, pointColours, startPositions, worldPositions } from "./geometry";
 import {
-  cameraPosition, clearType, dragBy, flyInProgress, initialView, LOOK_AT, RING_RADIUS, RING_RATES, ringPoints,
+  cameraPosition, clearType, dragBy, flyInProgress, initialView, labelOpacity, LOOK_AT, RING_RADIUS, RING_RATES, ringPoints,
   labelAnchor, selectType, stepView, tickAnchorAngle, viewDistance, type View,
 } from "./view";
 
@@ -32,8 +32,9 @@ export interface GalaxyScene {
 
 export interface SceneOptions {
   reducedMotion: boolean;
-  /** Called every frame: ten type label places (type 1 first), then the ring tick places (5%, 10%, 20%, 40%). */
-  onLabels: (types: LabelPlace[], ticks: LabelPlace[]) => void;
+  /** Called every frame: ten type label places (type 1 first), the ring tick places (5%, 10%, 20%, 40%), and the labels'
+   * opacity (0 until the clusters have gathered). */
+  onLabels: (types: LabelPlace[], ticks: LabelPlace[], opacity: number) => void;
 }
 
 const VERTEX = `attribute vec3 aStart; attribute vec3 color; attribute float aType; attribute float aYes; attribute float aDelay;
@@ -120,6 +121,7 @@ export function createGalaxyScene(canvas: HTMLCanvasElement, galaxy: Galaxy, opt
     options.onLabels(
       galaxy.layout.anchors.map((a) => place(...labelAnchor(a))),
       RING_RATES.map((rate) => place(Math.cos(angle) * RING_RADIUS, heightOf(rate, galaxy.layout.height), Math.sin(angle) * RING_RADIUS)),
+      labelOpacity(uniforms.uProg.value),
     );
     frameId = requestAnimationFrame(frame);
   };
diff --git a/site/src/galaxy/view.ts b/site/src/galaxy/view.ts
index 751c27a..ec89198 100644
--- a/site/src/galaxy/view.ts
+++ b/site/src/galaxy/view.ts
@@ -93,6 +93,15 @@ export function clearType(v: View, reducedMotion: boolean): View {
   return { ...v, fadeTo: 0 };
 }
 
+/** How long a type label takes to fade in once its cluster has gathered (M7 A1, F6). */
+export const LABEL_FADE_MS = 200;
+
+/** A label's opacity for a fly-in progress: 0 until the fly-in is 90% done, then a LABEL_FADE_MS fade to 1, so a label
+ * never floats over a cluster that hasn't gathered yet. With reduced motion the progress is already 1. */
+export function labelOpacity(progress: number): number {
+  return Math.min(1, Math.max(0, (progress - 0.9) / (LABEL_FADE_MS / FLY_IN_MS)));
+}
+
 /** Fly-in progress 0..1 after elapsedMs; always 1 with reduced motion. */
 export function flyInProgress(elapsedMs: number, reducedMotion: boolean): number {
   if (reducedMotion) return 1;
diff --git a/site/src/styles.css b/site/src/styles.css
index 3a89a19..d368f65 100644
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -249,7 +249,7 @@ h1 .chip { vertical-align: middle; margin-left: 6px; letter-spacing: 0 }
 .lever label:has(input:focus-visible) { outline: 2px solid var(--accent); outline-offset: 2px }
 .contact { margin: 28px 0 8px; max-width: 760px }
 .ratio { display: grid; gap: 6px; margin: 12px 0 }
-.ratio input { width: 100%; max-width: 420px; accent-color: var(--accent) }
+.ratio input { width: 100%; max-width: 420px; accent-color: var(--accent); background: transparent }
 .decisions { list-style: none; margin: 0 0 12px; padding: 0; display: grid; gap: 6px }
 .decisions li { display: grid; grid-template-columns: 26px minmax(0, 1fr) auto; gap: 2px 10px; align-items: center; padding: 6px 0; border-bottom: 1px solid var(--rule) }
 .decisions .meta { grid-column: 2 / 4; color: var(--dust); font: 500 12px var(--font-data) }
```

## Rules
- Only these five files; exactly the lines in the diff, with small targeted edits (never rewrite a whole file).
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
