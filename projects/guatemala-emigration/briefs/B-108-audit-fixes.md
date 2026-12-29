# Brief B-108: skip link, section row, plain buttons and link targets from the UI audit (exact-code brief, three edits)

## Goal
Edit `site/src/App.tsx`, `site/src/styles.css` and `site/src/findings/findings.css` exactly as below. The tests in
`site/tests/app.test.tsx` and `site/tests/styles-css.test.ts` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/App.tsx`
- `site/src/styles.css`
- `site/src/findings/findings.css`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`** or any other file. Never install anything.

## Context
M8, fixes from the UI audit of 2026-12-20: the first Tab stop is now a skip link to the main content; the six
section links become one row of labels instead of a numbered list; buttons with no style of their own (Retry, the
figures table) get a 44 px target from the tokens; section and source links are padded past the 24 px WCAG 2.2
target.

## The edits (new files: every line after `+`; edits: the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/site/src/App.tsx b/site/src/App.tsx
index 056068d..8c086e4 100644
--- a/site/src/App.tsx
+++ b/site/src/App.tsx
@@ -24,11 +24,14 @@ export const STORYLINE =
 export function App() {
   return (
     <>
+      <a className="skip-link" href="#content">
+        Skip to the content
+      </a>
       <header>
         <h1>Guatemala emigration, 2008 to 2018</h1>
         <p className="lede">{STORYLINE}</p>
       </header>
-      <main>
+      <main id="content">
         <nav aria-label="Sections">
           <ol>
             {SECTIONS.map((s) => (
diff --git a/site/src/findings/findings.css b/site/src/findings/findings.css
index b6fde32..e1cb0ca 100644
--- a/site/src/findings/findings.css
+++ b/site/src/findings/findings.css
@@ -32,6 +32,11 @@
   color: var(--ink-muted);
 }
 
+.finding-source a {
+  display: inline-block;
+  padding-block: var(--space-xs);
+}
+
 .findings-table {
   width: 100%;
   border-collapse: collapse;
diff --git a/site/src/styles.css b/site/src/styles.css
index 5da4338..1a002e8 100644
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -45,3 +45,51 @@ a {
   font-weight: var(--font-lede-weight);
   max-width: var(--space-measure);
 }
+
+/* The first Tab stop: hidden above the page until it takes focus. */
+.skip-link {
+  position: absolute;
+  left: var(--space-gutter);
+  top: var(--space-sm);
+  padding: var(--space-xs) var(--space-sm);
+  background: var(--surface);
+  transform: translateY(-200%);
+}
+
+.skip-link:focus {
+  transform: none;
+}
+
+/* The sections as one row of labels, like the stops on a ticket; each link is a 28 px target. */
+nav ol {
+  display: flex;
+  flex-wrap: wrap;
+  gap: 0 var(--space-md);
+  margin: 0;
+  padding: 0;
+  list-style: none;
+  font-family: var(--font-label-family);
+  font-size: var(--font-label-size);
+  letter-spacing: var(--font-label-letter-spacing);
+}
+
+nav a {
+  display: inline-block;
+  padding-block: var(--space-xs);
+}
+
+/* Plain buttons (Retry, the figures table). :where keeps this rule below every component's own button rule. */
+:where(button) {
+  min-height: var(--space-target-min);
+  padding: var(--space-xs) var(--space-md);
+  font: inherit;
+  color: var(--ink);
+  background: var(--surface-2);
+  border: 1px solid var(--outline);
+  border-radius: var(--radius-control);
+  cursor: pointer;
+}
+
+:where(button):hover {
+  background: var(--state-hover);
+}
```

Reference ran: `npm --prefix site run check` (192 of 192 tests, build) and `npm --prefix site run e2e` (29 of 29, 1 skipped by
design: the phone-only desk test at 1440 px), 2026-12-20.

## Known pitfalls
- The button rule uses `:where(button)`, not `button`: the desk's own button rule must keep winning.
- The new `styles.css` rules go at the end of the file, after `.lede`.
- The `.finding-source a` rule goes right before `.findings-table {` in `findings.css`.
- Copy every line exactly, comments included; keep each file's final newline.

## How to work
- Edit with small targeted edits, never rewriting a file. Run commands from the current folder; don't `cd`.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only edit `site/src/App.tsx`, `site/src/styles.css` and `site/src/findings/findings.css`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/app.test.tsx tests/styles-css.test.ts tests/findings-css.test.ts`
