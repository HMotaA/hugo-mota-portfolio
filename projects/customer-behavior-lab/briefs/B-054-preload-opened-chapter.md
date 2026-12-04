# Brief B-054: a chapter opened directly shows its text without React's fallback delay (exact-code brief; from CI's Lighthouse gate)

## Goal
CI's Lighthouse gate scored `/try` 86–96 on a simulated phone for the same code, so it fails now and then (89 on
main's merge). The page's largest text (the lede) painted about 300 ms after chapter 5's code had arrived: React holds
a Suspense boundary's content back for about 300 ms after its fallback shows, and the chapter's data requests only
started after that. With the change below, the entry point loads the opened chapter's code before the first render
(so no fallback shows) and starts chapters 4 and 5's data at the same time. Measured on the judge's reference: `/try`
on a simulated phone 87 → 97–99, largest paint 3.9 s → 0.8 s.

Apply exactly the diff below. The tests in `site/tests/preload.test.tsx` must pass, and all other tests keep passing.
**Do not edit any test.**

## Files to read (only these)
- `site/src/App.tsx` and `site/src/main.tsx`, only to apply the edits. **Do not open any other file.** Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/App.tsx b/site/src/App.tsx
index da45d41..db18b37 100644
--- a/site/src/App.tsx
+++ b/site/src/App.tsx
@@ -8,12 +8,41 @@ import { Shell } from "./app/Shell";
 import { MeetThem } from "./chapters/MeetThem";
 import { TenKinds } from "./chapters/TenKinds";
 
-const LAZY: Record<string, ComponentType> = {
-  "/why": lazy(() => import("./chapters/Why")),
-  "/try": lazy(() => import("./chapters/Try")),
-  "/built": lazy(() => import("./chapters/Built")),
+type ChapterModule = { default: ComponentType };
+
+/** The lazy chapters' code, by path. */
+export const CHAPTER_CODE: Record<string, () => Promise<ChapterModule>> = {
+  "/why": () => import("./chapters/Why"),
+  "/try": () => import("./chapters/Try"),
+  "/built": () => import("./chapters/Built"),
 };
 
+const LAZY: Record<string, ComponentType> = Object.fromEntries(
+  Object.entries(CHAPTER_CODE).map(([path, load]) => [path, lazy(load)]),
+);
+
+/** Chapters whose code was loaded before the first render: shown without Suspense, so React's fallback throttle
+ * (about 300 ms) never delays the page a reader opened directly. */
+const READY: Record<string, ComponentType> = {};
+
+/** The path without a trailing slash ("/try/" is "/try"; "/" stays "/"). */
+export function routePath(pathname: string): string {
+  return pathname.length > 1 ? pathname.replace(/\/+$/, "") : pathname;
+}
+
+/** Loads the chapter code for pathname, if it is a lazy chapter, so the first render can show it directly. Never
+ * throws: on failure the chapter falls back to loading lazily. */
+export async function preloadChapter(pathname: string): Promise<void> {
+  const path = routePath(pathname);
+  const load = CHAPTER_CODE[path];
+  if (!load) return;
+  try {
+    READY[path] = (await load()).default;
+  } catch {
+    // The lazy route retries and shows its own error.
+  }
+}
+
 /** Shown while a lazy chapter's code loads. */
 export function ChapterLoading() {
   return (
@@ -34,13 +63,16 @@ export function AppRoutes() {
         <Route path="/" element={<MeetThem />} />
         <Route path="/types" element={<TenKinds />} />
         {CHAPTERS.filter((chapter) => chapter.n > 2).map((chapter) => {
+          const Ready = READY[chapter.path];
           const Page = LAZY[chapter.path];
           return (
             <Route
               key={chapter.n}
               path={chapter.path}
               element={
-                Page ? (
+                Ready ? (
+                  <Ready />
+                ) : Page ? (
                   <Suspense fallback={<ChapterLoading />}>
                     <Page />
                   </Suspense>
diff --git a/site/src/main.tsx b/site/src/main.tsx
index c896ea2..16146a9 100644
--- a/site/src/main.tsx
+++ b/site/src/main.tsx
@@ -7,12 +7,21 @@ import "@fontsource/ibm-plex-mono/latin-600.css";
 import "./styles.css";
 import { StrictMode } from "react";
 import { createRoot } from "react-dom/client";
-import { App } from "./App";
+import { App, preloadChapter, routePath } from "./App";
+import { engineData } from "./data/engineData";
+import { typesData } from "./data/typesData";
 import { applyTheme } from "./theme";
 
 applyTheme(document);
 const root = document.getElementById("root");
 if (!root) throw new Error("index.html has no #root element");
+const path = routePath(window.location.pathname);
+if (path === "/why" || path === "/try") {
+  // Start the chapter's data with its code, not after it renders. Errors surface where the chapter reads the data.
+  engineData().catch(() => undefined);
+  typesData().catch(() => undefined);
+}
+await preloadChapter(path);
 createRoot(root).render(
   <StrictMode>
     <App />
```

## Rules
- Only these two files.
- **After your edits, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
