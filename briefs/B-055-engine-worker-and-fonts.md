# Brief B-055: the engine runs in a Web Worker, and a chapter opened directly waits (capped) for its fonts (exact-code brief; from CI's Lighthouse gate)

## Goal
After B-054, CI still failed `/why` on a simulated phone (85; main-thread blocking 400 ms). CI's machines are slower
than this Mac, and chapters 4 and 5 drew their 200 futures on the main thread in one long task. Two changes, measured
on the judge's reference at 4× and 12× CPU slowdown:

1. **The engine runs in a Web Worker.** New `site/src/engine/worker.ts` draws a run and transfers its tables back; new
   `site/src/engine/useRun.ts` gives chapters 4 and 5 a `useRun(doc, seed)` hook (one shared module worker, answers
   matched by id, the last run kept). Where there is no worker, or it fails, it draws on the main thread in a later
   task. Main-thread blocking: 480–700 ms → 0–150 ms at 12×.
2. **A chapter opened directly waits for its fonts, capped at 600 ms.** With the text drawn earlier (B-054), it moved
   when the web fonts swapped in (layout shift 0.06–0.15). New `site/src/app/fonts.ts`; `main.tsx` awaits it with the
   chapter's code. Layout shift → 0–0.02.

Result on the reference: every route 96–100 on a simulated phone (`/why` and `/try` 100). Apply exactly the diff below.
The tests in `site/tests/useRun.test.tsx`, `site/tests/fonts.test.ts` and `site/e2e/site.spec.ts` must pass, and all
other tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/src/main.tsx`, `site/src/chapters/Try.tsx`, `site/src/chapters/Why.tsx`, only to apply the edits; the three new
  files are created whole from the diff. **Do not open any other file.** Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/app/fonts.ts b/site/src/app/fonts.ts
new file mode 100644
index 0000000..fea3542
--- /dev/null
+++ b/site/src/app/fonts.ts
@@ -0,0 +1,26 @@
+/** The faces a chapter's first paint uses. Loading them with the chapter's code means its text draws once, in the
+ * right font, instead of jumping when the fonts swap in (B-055: layout shift 0.06–0.15 on /try once the text drew
+ * early). Capped, so a slow network never holds the page back for long. */
+export const FIRST_PAINT_FACES = [
+  '800 1em "Epilogue"',
+  '400 1em "Inter"',
+  '500 1em "Inter"',
+  '600 1em "Inter"',
+  '500 1em "IBM Plex Mono"',
+] as const;
+
+export const FONT_WAIT_CAP_MS = 600;
+
+/** Resolves when the faces have loaded, or after capMs, whichever comes first. Never rejects. */
+export function fontsLoaded(
+  fonts: Pick<FontFaceSet, "load"> | undefined = typeof document === "undefined" ? undefined : document.fonts,
+  capMs: number = FONT_WAIT_CAP_MS,
+): Promise<void> {
+  if (!fonts) return Promise.resolve();
+  const loads = Promise.all(FIRST_PAINT_FACES.map((face) => fonts.load(face))).then(
+    () => undefined,
+    () => undefined,
+  );
+  const cap = new Promise<void>((resolve) => setTimeout(resolve, capMs));
+  return Promise.race([loads, cap]);
+}
diff --git a/site/src/chapters/Try.tsx b/site/src/chapters/Try.tsx
index 9ec6913..b02110a 100644
--- a/site/src/chapters/Try.tsx
+++ b/site/src/chapters/Try.tsx
@@ -7,7 +7,7 @@ import { NextChapter } from "../app/NextChapter";
 import { useSelectedType } from "../app/selectedType";
 import { useEngineData } from "../data/engineData";
 import { useTypesData } from "../data/typesData";
-import { runCached } from "../engine/run";
+import { useRun } from "../engine/useRun";
 import { labelFor } from "../engine/summary";
 import { fanData, verdictText } from "./fan";
 import { FanChart } from "./FanChart";
@@ -24,7 +24,8 @@ export default function Try() {
   const types = site.data?.types ?? [];
   const type = shownType(selected, types);
   const name = types.find((t) => t.type_id === type)?.name ?? `Type ${type}`;
-  const fan = useMemo(() => (doc ? fanData(runCached(doc, seed), doc, type - 1) : null), [doc, seed, type]);
+  const run = useRun(doc, seed);
+  const fan = useMemo(() => (doc && run ? fanData(run, doc, type - 1) : null), [doc, run, type]);
   const error = site.error ?? engine.error;
 
   return (
diff --git a/site/src/chapters/Why.tsx b/site/src/chapters/Why.tsx
index 53fec86..80fcb29 100644
--- a/site/src/chapters/Why.tsx
+++ b/site/src/chapters/Why.tsx
@@ -6,7 +6,7 @@ import { NextChapter } from "../app/NextChapter";
 import { useSelectedType } from "../app/selectedType";
 import { useEngineData } from "../data/engineData";
 import { useTypesData } from "../data/typesData";
-import { runCached } from "../engine/run";
+import { useRun } from "../engine/useRun";
 import { riverRows } from "./rivers";
 import { RiversChart } from "./RiversChart";
 import { shownType, TypePicker } from "./TypePicker";
@@ -19,7 +19,8 @@ export default function Why() {
   const type = shownType(selected, types);
   const name = types.find((t) => t.type_id === type)?.name ?? `Type ${type}`;
   const doc = engine.data;
-  const rows = useMemo(() => (doc ? riverRows(runCached(doc, doc.constants.seed), doc, type - 1) : null), [doc, type]);
+  const run = useRun(doc, doc?.constants.seed ?? 0);
+  const rows = useMemo(() => (doc && run ? riverRows(run, doc, type - 1) : null), [doc, run, type]);
   const error = site.error ?? engine.error;
 
   return (
diff --git a/site/src/engine/useRun.ts b/site/src/engine/useRun.ts
new file mode 100644
index 0000000..16451cb
--- /dev/null
+++ b/site/src/engine/useRun.ts
@@ -0,0 +1,84 @@
+/** useRun: the engine's futures for a seed, drawn in a Web Worker so the main thread stays free (B-055, from CI's
+ * Lighthouse gate: on a slow phone the 200 futures blocked the page for 400 ms). Where workers are missing (tests,
+ * old browsers) or fail, it draws on the main thread after the first paint. The last run is kept, so chapters 4 and 5
+ * share it. */
+import { useEffect, useState } from "react";
+import type { EngineDoc } from "../data/schema-types";
+import { runEngine, type Run } from "./run";
+import type { RunRequest } from "./worker";
+
+let last: Run | null = null;
+let worker: Worker | null | undefined;
+let nextId = 0;
+const waiting = new Map<number, (run: Run | null) => void>();
+
+function engineWorker(): Worker | null {
+  if (worker !== undefined) return worker;
+  if (typeof Worker === "undefined") {
+    worker = null;
+    return worker;
+  }
+  try {
+    worker = new Worker(new URL("./worker.ts", import.meta.url), { type: "module" });
+    worker.onmessage = (event: MessageEvent<{ id: number; run: Run }>) => {
+      waiting.get(event.data.id)?.(event.data.run);
+      waiting.delete(event.data.id);
+    };
+    worker.onerror = () => {
+      // A broken worker: every waiting request falls back to the main thread, and so do later ones.
+      worker?.terminate();
+      worker = null;
+      for (const resolve of waiting.values()) resolve(null);
+      waiting.clear();
+    };
+  } catch {
+    worker = null;
+  }
+  return worker;
+}
+
+/** Draws the run for seed: in the worker when there is one, else on the main thread in a later task. */
+export function drawRun(doc: EngineDoc, seed: number): Promise<Run> {
+  if (last?.seed === seed) return Promise.resolve(last);
+  const onMain = () =>
+    new Promise<Run>((resolve) => {
+      setTimeout(() => resolve(runEngine(doc, seed)), 0);
+    });
+  const target = engineWorker();
+  const drawn = target
+    ? new Promise<Run | null>((resolve) => {
+        const id = nextId++;
+        waiting.set(id, resolve);
+        const request: RunRequest = { id, doc, seed };
+        target.postMessage(request);
+      }).then((run) => run ?? onMain())
+    : onMain();
+  return drawn.then((run) => {
+    last = run;
+    return run;
+  });
+}
+
+/** The run for doc and seed, or null while it is drawn (and while doc is null). */
+export function useRun(doc: EngineDoc | null, seed: number): Run | null {
+  const [run, setRun] = useState<Run | null>(() => (last?.seed === seed ? last : null));
+  useEffect(() => {
+    if (!doc) return;
+    let live = true;
+    drawRun(doc, seed).then((drawn) => {
+      if (live) setRun(drawn);
+    });
+    return () => {
+      live = false;
+    };
+  }, [doc, seed]);
+  return run?.seed === seed ? run : null;
+}
+
+/** For tests: forget the kept run and the worker. */
+export function resetRuns(): void {
+  last = null;
+  worker?.terminate();
+  worker = undefined;
+  waiting.clear();
+}
diff --git a/site/src/engine/worker.ts b/site/src/engine/worker.ts
new file mode 100644
index 0000000..16cf18f
--- /dev/null
+++ b/site/src/engine/worker.ts
@@ -0,0 +1,16 @@
+/** The engine off the main thread: draws one run of futures for a seed and sends the tables back (transferred, not
+ * copied). Chapters 4 and 5 use it through useRun, so the page stays responsive on a slow phone. */
+import type { EngineDoc } from "../data/schema-types";
+import { runEngine } from "./run";
+
+export interface RunRequest {
+  id: number;
+  doc: EngineDoc;
+  seed: number;
+}
+
+self.onmessage = (event: MessageEvent<RunRequest>) => {
+  const { id, doc, seed } = event.data;
+  const run = runEngine(doc, seed);
+  self.postMessage({ id, run }, { transfer: [run.A.buffer, run.R.buffer, run.B.buffer, run.S.buffer] });
+};
diff --git a/site/src/main.tsx b/site/src/main.tsx
index 0b22bb2..23b649b 100644
--- a/site/src/main.tsx
+++ b/site/src/main.tsx
@@ -7,7 +7,8 @@ import "@fontsource/ibm-plex-mono/latin-600.css";
 import "./styles.css";
 import { StrictMode } from "react";
 import { createRoot } from "react-dom/client";
-import { App, preloadChapter, routePath } from "./App";
+import { App, CHAPTER_CODE, preloadChapter, routePath } from "./App";
+import { fontsLoaded } from "./app/fonts";
 import { applyTheme } from "./theme";
 
 applyTheme(document);
@@ -20,7 +21,9 @@ if (path === "/why" || path === "/try") {
   import("./data/engineData").then((m) => m.engineData()).catch(() => undefined);
   import("./data/typesData").then((m) => m.typesData()).catch(() => undefined);
 }
-await preloadChapter(path);
+if (CHAPTER_CODE[path]) {
+  await Promise.all([preloadChapter(path), fontsLoaded()]);
+}
 createRoot(root).render(
   <StrictMode>
     <App />
```

## Rules
- Only these six files: three edited, three created.
- **After your edits, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`,
  `npm --prefix site run build`, and then `node site/scripts/check-budgets.mjs` (its exit code must be 0).
