# Brief B-060: chapter 3 is built and wired in (exact-code brief; M5 plan, section 3)

## Goal
Chapter 3 becomes a built chapter: `chapters.ts` marks it built, `App.tsx` loads it lazily like chapters 4, 5 and 7, `main.tsx` starts its data with its code when opened directly, chapter 4's note now points to it, and the type picker's comment names it.

Apply exactly the diff below. The tests in `site/tests/app-state.test.tsx`, `app.test.tsx`, `preload.test.tsx`, `chapters45.test.tsx` and `story.test.tsx`, and the end-to-end tests in `site/e2e/site.spec.ts`, must pass, and all other tests keep passing. **Do not edit any test.**

## Files to read (only these)
`site/src/app/chapters.ts`, `site/src/App.tsx`, `site/src/main.tsx`, `site/src/chapters/Why.tsx`, `site/src/chapters/TypePicker.tsx`, only to apply the edits. **Do not open any other file.** Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/App.tsx b/site/src/App.tsx
index db18b37..5a5dfa1 100644
--- a/site/src/App.tsx
+++ b/site/src/App.tsx
@@ -1,5 +1,5 @@
 /** The app root: the seven chapter routes inside the shell, and a not-found page for every other path.
- * Chapters 4, 5 and 7 load lazily, so their code (and the engine) stays out of the first load. */
+ * Chapters 3, 4, 5 and 7 load lazily, so their code (and the engine) stays out of the first load. */
 import { BrowserRouter, Route, Routes } from "react-router";
 import { Suspense, lazy, type ComponentType } from "react";
 import { ChapterPlaceholder, NotFound } from "./app/ChapterPlaceholder";
@@ -12,6 +12,7 @@ type ChapterModule = { default: ComponentType };
 
 /** The lazy chapters' code, by path. */
 export const CHAPTER_CODE: Record<string, () => Promise<ChapterModule>> = {
+  "/persona": () => import("./chapters/Persona"),
   "/why": () => import("./chapters/Why"),
   "/try": () => import("./chapters/Try"),
   "/built": () => import("./chapters/Built"),
diff --git a/site/src/app/chapters.ts b/site/src/app/chapters.ts
index 297094a..aa25b1a 100644
--- a/site/src/app/chapters.ts
+++ b/site/src/app/chapters.ts
@@ -13,7 +13,7 @@ export interface Chapter {
 export const CHAPTERS: readonly Chapter[] = [
   { n: 1, path: "/", title: "Meet them", question: "Who are the bank's customers?", arrives: null },
   { n: 2, path: "/types", title: "Ten kinds of people", question: "Who says yes?", arrives: null },
-  { n: 3, path: "/persona", title: "What the numbers can't see", question: "Why does a 30% customer still say no?", arrives: "M5" },
+  { n: 3, path: "/persona", title: "What the numbers can't see", question: "Why does a 30% customer still say no?", arrives: null },
   { n: 4, path: "/why", title: "Why they say yes or no", question: "Where does the offer lose people?", arrives: null },
   { n: 5, path: "/try", title: "Try it", question: "What would my offer do?", arrives: null },
   { n: 6, path: "/trust", title: "Can we trust it?", question: "Does it hold up?", arrives: "M6" },
diff --git a/site/src/chapters/TypePicker.tsx b/site/src/chapters/TypePicker.tsx
index a8ff52a..5a76ed7 100644
--- a/site/src/chapters/TypePicker.tsx
+++ b/site/src/chapters/TypePicker.tsx
@@ -1,4 +1,4 @@
-/** Chooses the persona type for chapters 4 and 5. The choice is the same ?type= every chapter uses; without one, the
+/** Chooses the customer type for chapters 3, 4 and 5. The choice is the same ?type= every chapter uses; without one, the
  * page shows the type with the highest real yes-rate. */
 import type { TypesDoc } from "../data/schema-types";
 
diff --git a/site/src/chapters/Why.tsx b/site/src/chapters/Why.tsx
index 80fcb29..3008a74 100644
--- a/site/src/chapters/Why.tsx
+++ b/site/src/chapters/Why.tsx
@@ -48,7 +48,7 @@ export default function Why() {
             never opened the message but said yes when the bank called. These rates come from a simulated history of a
             different offer, and how each channel does follows the simulator's stated rules (chapter 7), not real
             campaigns, so they don't match the real yes-rates in chapter 2: compare the channels with each other. What
-            the AI personas say about this offer, and why some refuse, comes with chapter 3.
+            AI personas said to this offer, and why some refused, is in chapter 3.
           </p>
         ) : null}
         {rows ? <NextChapter from={4} /> : null}
diff --git a/site/src/main.tsx b/site/src/main.tsx
index 23b649b..77d25fb 100644
--- a/site/src/main.tsx
+++ b/site/src/main.tsx
@@ -21,6 +21,10 @@ if (path === "/why" || path === "/try") {
   import("./data/engineData").then((m) => m.engineData()).catch(() => undefined);
   import("./data/typesData").then((m) => m.typesData()).catch(() => undefined);
 }
+if (path === "/persona") {
+  import("./data/personaData").then((m) => m.personaData()).catch(() => undefined);
+  import("./data/typesData").then((m) => m.typesData()).catch(() => undefined);
+}
 if (CHAPTER_CODE[path]) {
   await Promise.all([preloadChapter(path), fontsLoaded()]);
 }
```

## Rules
- Only these five files.
- **After your edits, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
