# Brief B-065: chapter 6 is built and wired in (exact-code brief; M6 plan v3)

## Goal
Chapter 6 becomes a built chapter: `chapters.ts` marks it built, `App.tsx` loads it lazily like chapters 3 to 5 and 7, `main.tsx` starts its data with its code when opened directly, and chapter 7's link to it loses "(coming next)".

Apply exactly the diff below. All tests in `site/tests` must pass. **Do not edit any test.**

## Files to read (only these)
`site/src/app/chapters.ts`, `site/src/App.tsx`, `site/src/main.tsx`, `site/src/chapters/Built.tsx`, only to apply the edits. **Do not open any other file.** Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/App.tsx b/site/src/App.tsx
index 5a5dfa1..e22f122 100644
--- a/site/src/App.tsx
+++ b/site/src/App.tsx
@@ -1,5 +1,5 @@
 /** The app root: the seven chapter routes inside the shell, and a not-found page for every other path.
- * Chapters 3, 4, 5 and 7 load lazily, so their code (and the engine) stays out of the first load. */
+ * Chapters 3 to 7 load lazily, so their code (and the engine) stays out of the first load. */
 import { BrowserRouter, Route, Routes } from "react-router";
 import { Suspense, lazy, type ComponentType } from "react";
 import { ChapterPlaceholder, NotFound } from "./app/ChapterPlaceholder";
@@ -15,6 +15,7 @@ export const CHAPTER_CODE: Record<string, () => Promise<ChapterModule>> = {
   "/persona": () => import("./chapters/Persona"),
   "/why": () => import("./chapters/Why"),
   "/try": () => import("./chapters/Try"),
+  "/trust": () => import("./chapters/Trust"),
   "/built": () => import("./chapters/Built"),
 };
 
diff --git a/site/src/app/chapters.ts b/site/src/app/chapters.ts
index 310c460..8db219b 100644
--- a/site/src/app/chapters.ts
+++ b/site/src/app/chapters.ts
@@ -16,7 +16,7 @@ export const CHAPTERS: readonly Chapter[] = [
   { n: 3, path: "/persona", title: "What the numbers can't see", question: "Why would someone still say no?", arrives: null },
   { n: 4, path: "/why", title: "Why they say yes or no", question: "Where does the offer lose people?", arrives: null },
   { n: 5, path: "/try", title: "Try it", question: "What would my offer do?", arrives: null },
-  { n: 6, path: "/trust", title: "Can we trust it?", question: "Does it hold up?", arrives: "M6" },
+  { n: 6, path: "/trust", title: "Can we trust it?", question: "Does it hold up?", arrives: null },
   { n: 7, path: "/built", title: "How it's built", question: "What's real, what's synthetic?", arrives: null },
 ];
 
diff --git a/site/src/chapters/Built.tsx b/site/src/chapters/Built.tsx
index 09fea03..34bccf5 100644
--- a/site/src/chapters/Built.tsx
+++ b/site/src/chapters/Built.tsx
@@ -67,7 +67,7 @@ export default function Built() {
           ))}
         </ul>
         <p className="next">
-          {card.next} <Link to="/trust">Chapter 6: Can we trust it? (coming next)</Link>.
+          {card.next} <Link to="/trust">Chapter 6: Can we trust it?</Link>
         </p>
       </div>
     </section>
diff --git a/site/src/main.tsx b/site/src/main.tsx
index 77d25fb..75d96f2 100644
--- a/site/src/main.tsx
+++ b/site/src/main.tsx
@@ -21,6 +21,9 @@ if (path === "/why" || path === "/try") {
   import("./data/engineData").then((m) => m.engineData()).catch(() => undefined);
   import("./data/typesData").then((m) => m.typesData()).catch(() => undefined);
 }
+if (path === "/trust") {
+  import("./data/evidenceData").then((m) => m.evidenceData()).catch(() => undefined);
+}
 if (path === "/persona") {
   import("./data/personaData").then((m) => m.personaData()).catch(() => undefined);
   import("./data/typesData").then((m) => m.typesData()).catch(() => undefined);
```

## Rules
- Only these four files.
- **After your edits, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test` (the whole suite).
