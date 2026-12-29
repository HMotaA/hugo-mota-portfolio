# Brief B-110: heading sizes from the type tokens and a footer trail that marks this page (exact-code brief, two edits)

## Goal
Edit `site/src/App.tsx` and `site/src/styles.css` exactly as below. The tests in `site/tests/app.test.tsx` and
`site/tests/styles-css.test.ts` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/App.tsx`
- `site/src/styles.css`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`** or any other file. Never install anything.

## Context
M8 finishing work, from the UI audit of 2026-12-20: `h3` used the browser's default size (18.7 px) instead of a type
token, and no link marked the page the reader is on. `h2` and `h3` now take their type from the tokens (h3 at the
lede size, one step under h2), and the footer becomes a trail, Portfolio then this study, with the study's link
marked `aria-current="page"`.

## The edits (the lines after each `+` replace the lines after each `-`; context lines stay as they are)
```diff
diff --git a/site/src/App.tsx b/site/src/App.tsx
index 8c086e4..c550593 100644
--- a/site/src/App.tsx
+++ b/site/src/App.tsx
@@ -49,9 +49,19 @@ export function App() {
         <Limits />
       </main>
       <footer>
-        <p>
-          By Hugo Mota, Senior Product Manager. <a href="https://github.com/HMotaA/hugo-mota-portfolio">Portfolio</a>
-        </p>
+        <p>By Hugo Mota, Senior Product Manager.</p>
+        <nav aria-label="Breadcrumb">
+          <ol>
+            <li>
+              <a href="https://github.com/HMotaA/hugo-mota-portfolio">Portfolio</a>
+            </li>
+            <li>
+              <a href={import.meta.env.BASE_URL} aria-current="page">
+                Guatemala emigration
+              </a>
+            </li>
+          </ol>
+        </nav>
       </footer>
     </>
   );
diff --git a/site/src/styles.css b/site/src/styles.css
index 1a002e8..582a1ac 100644
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -33,6 +33,22 @@ a {
   color: var(--ink);
 }
 
+/* Section and sub-section headings from the type tokens; h3 takes the lede size, one step under h2. */
+h2 {
+  font-family: var(--font-heading-family);
+  font-size: var(--font-heading-size);
+  font-weight: var(--font-heading-weight);
+  line-height: var(--font-heading-line-height);
+  letter-spacing: var(--font-heading-letter-spacing);
+}
+
+h3 {
+  font-family: var(--font-heading-family);
+  font-size: var(--font-lede-size);
+  font-weight: var(--font-heading-weight);
+  line-height: var(--font-heading-line-height);
+}
+
 :focus-visible {
   outline: var(--space-focus-ring-width) solid var(--focus);
   outline-offset: var(--space-focus-ring-offset);
@@ -93,3 +109,14 @@ nav a {
 :where(button):hover {
   background: var(--state-hover);
 }
+
+/* The footer trail: portfolio, then this study, marked as the page the reader is on. */
+footer nav li + li::before {
+  content: "/" / "";
+  margin-inline-end: var(--space-md);
+  color: var(--ink-muted);
+}
+
+nav a[aria-current="page"] {
+  text-decoration-thickness: var(--space-focus-ring-width);
+}
```

Reference ran: `npm --prefix site run check` (195 of 195 tests, build) and `npm --prefix site run e2e` (29 of 29, 1 skipped by
design: the phone-only desk test at 1440 px), three runs, 2026-12-20.

## Known pitfalls
- The `h2` and `h3` rules go right after the `a {` rule in `styles.css`; the footer trail rules go at the end of the file.
- `content: "/" / "";` is one value: the slash is shown and the empty string after `/` is what screen readers say.
- The current-page link's `href` is `{import.meta.env.BASE_URL}`, an expression, not a string.
- Copy every line exactly, comments included; keep each file's final newline.

## How to work
- Edit with small targeted edits, never rewriting a file. Run commands from the current folder; don't `cd`.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only edit `site/src/App.tsx` and `site/src/styles.css`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/app.test.tsx tests/styles-css.test.ts`
