# Brief B-054a: the entry point imports the data loaders lazily (exact-code brief; from CI's size-budget gate)

## Goal
B-054 imported `engineData` and `typesData` statically in `site/src/main.tsx`, which put the engine's loader (and the
name `engine.json`) in the first load. CI's size-budget gate forbids that: the home page must never carry the engine.
Import both loaders lazily instead, as below. `node site/scripts/check-budgets.mjs` must exit 0 after a build, and all
tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/src/main.tsx`, only to apply the edit. **Do not open any other file.** Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/main.tsx b/site/src/main.tsx
index 16146a9..0b22bb2 100644
--- a/site/src/main.tsx
+++ b/site/src/main.tsx
@@ -8,8 +8,6 @@ import "./styles.css";
 import { StrictMode } from "react";
 import { createRoot } from "react-dom/client";
 import { App, preloadChapter, routePath } from "./App";
-import { engineData } from "./data/engineData";
-import { typesData } from "./data/typesData";
 import { applyTheme } from "./theme";
 
 applyTheme(document);
@@ -17,9 +15,10 @@ const root = document.getElementById("root");
 if (!root) throw new Error("index.html has no #root element");
 const path = routePath(window.location.pathname);
 if (path === "/why" || path === "/try") {
-  // Start the chapter's data with its code, not after it renders. Errors surface where the chapter reads the data.
-  engineData().catch(() => undefined);
-  typesData().catch(() => undefined);
+  // Start the chapter's data with its code, not after it renders. Imported lazily, so the engine's loader stays out of
+  // the first load. Errors surface where the chapter reads the data.
+  import("./data/engineData").then((m) => m.engineData()).catch(() => undefined);
+  import("./data/typesData").then((m) => m.typesData()).catch(() => undefined);
 }
 await preloadChapter(path);
 createRoot(root).render(
```

## Rules
- Only this file; one edit.
- **After your edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`,
  `npm --prefix site run build`, and then `node site/scripts/check-budgets.mjs` (its exit code must be 0).
