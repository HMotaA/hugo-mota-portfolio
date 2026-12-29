# Brief B-111: load the three web fonts from files in the site (exact-code brief, one new file and two edits)

## Goal
Create `site/src/fonts.css` and edit `site/src/main.tsx` and `site/index.html` exactly as below. The tests in
`site/tests/fonts.test.ts` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/main.tsx`
- `site/index.html`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`, `site/src/fonts/`** or any other file. Never install anything.

## Context
M8 finishing work, from the UI audit of 2026-12-20: the tokens name Epilogue, Inter and IBM Plex Mono, but the site
never loaded them, so every reader saw system fonts. The font files are already committed in `site/src/fonts/`
(the judge added them, with their licences). This brief declares them with `@font-face`, imports that CSS before the
tokens, and preloads the display face so the first heading does not wait for it.

## The edits (the lines after each `+` replace the lines after each `-`; context lines stay as they are; `site/src/fonts.css` is a new file)
```diff
diff --git a/site/index.html b/site/index.html
index 3b87e94..10a5809 100644
--- a/site/index.html
+++ b/site/index.html
@@ -5,6 +5,7 @@
     <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
     <meta name="color-scheme" content="light" />
     <meta name="robots" content="noindex" />
+    <link rel="preload" href="/src/fonts/epilogue-latin.woff2" as="font" type="font/woff2" crossorigin />
     <title>Guatemala emigration</title>
   </head>
   <body>
diff --git a/site/src/fonts.css b/site/src/fonts.css
new file mode 100644
index 0000000..4a3658a
--- /dev/null
+++ b/site/src/fonts.css
@@ -0,0 +1,28 @@
+/* Self-hosted web fonts (SIL Open Font License 1.1; licences in public/licences/). Latin subsets from Google Fonts,
+   unchanged; Epilogue and Inter are variable in weight, so one file each covers every weight the tokens use. */
+@font-face {
+  font-family: "Epilogue";
+  font-style: normal;
+  font-weight: 100 900;
+  font-display: swap;
+  src: url("./fonts/epilogue-latin.woff2") format("woff2");
+  unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD;
+}
+
+@font-face {
+  font-family: "Inter";
+  font-style: normal;
+  font-weight: 100 900;
+  font-display: swap;
+  src: url("./fonts/inter-latin.woff2") format("woff2");
+  unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD;
+}
+
+@font-face {
+  font-family: "IBM Plex Mono";
+  font-style: normal;
+  font-weight: 500;
+  font-display: swap;
+  src: url("./fonts/ibm-plex-mono-500-latin.woff2") format("woff2");
+  unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD;
+}
diff --git a/site/src/main.tsx b/site/src/main.tsx
index 8cfe064..90ab29c 100644
--- a/site/src/main.tsx
+++ b/site/src/main.tsx
@@ -1,6 +1,7 @@
 import { StrictMode } from "react";
 import { createRoot } from "react-dom/client";
 import { App } from "./App";
+import "./fonts.css";
 import "./tokens.css";
 import "./styles.css";
 
```

Reference ran: `npm --prefix site run check` (201 of 201 tests, build) and `npm --prefix site run e2e` (31 passed, 1
skipped by design: the phone-only desk test at 1440 px), 2026-12-20.

## Known pitfalls
- `site/src/fonts.css` is a new file: create it with the write tool, with exactly the 28 lines above.
- Each `unicode-range` is one long line; do not wrap it.
- The `href` of the preload link is `/src/fonts/epilogue-latin.woff2`: Vite rewrites it to the built file at build
  time. Do not change it to a `public/` path.
- In `main.tsx` the new import goes on its own line directly above `import "./tokens.css";`.
- Copy every line exactly, comments included; keep each file's final newline.

## How to work
- Edit with small targeted edits, never rewriting a file. Run commands from the current folder; don't `cd`.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only create `site/src/fonts.css` and edit `site/src/main.tsx` and `site/index.html`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/fonts.test.ts`
