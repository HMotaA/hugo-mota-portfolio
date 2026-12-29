# Brief B-112: the departures board fits a 320 px screen (exact-code brief, one edit)

## Goal
Edit `site/src/board/board.css` exactly as below. The tests in `site/tests/board-css.test.ts` must pass. Do not edit
any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/board/board.css`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`** or any other file. Never install anything.

## Context
M8 finishing work, from the UI audit of 2026-12-20: at a 320 px screen (the WCAG 2.2 reflow width) the board needs
310 px but the page leaves 288 px, so the page scrolls sideways by 6 px. On screens up to 360 px wide the board's
cells take the smallest inline padding and its text the small type token, so it fits inside the page margins.

## The edits (the lines after each `+` are added; context lines stay as they are)
```diff
diff --git a/site/src/board/board.css b/site/src/board/board.css
index 964a2bc..f519880 100644
--- a/site/src/board/board.css
+++ b/site/src/board/board.css
@@ -105,3 +105,17 @@
     font-size: var(--font-body-size);
   }
 }
+
+/* On the narrowest phones (320 px, WCAG reflow) the board tightens its cells and type so it fits without
+   sideways scroll. */
+@media (max-width: 360px) {
+  .board th,
+  .board td {
+    padding-inline: var(--space-xs);
+  }
+
+  .board,
+  .board-blank {
+    font-size: var(--font-small-size);
+  }
+}
```

Reference ran: `npm --prefix site run check` (202 of 202 tests, build) and `npm --prefix site run e2e` (32 passed, 1
skipped by design: the phone-only desk test at 1440 px), 2026-12-20.

## Known pitfalls
- The new block goes at the very end of the file, after the `@media (max-width: 600px)` block, with one blank line
  before it: it must come after that block so it wins on the narrowest screens.
- The comment is two lines; the second starts with three spaces.
- Copy every line exactly, comments included; keep the file's final newline.

## How to work
- Edit with small targeted edits, never rewriting a file. Run commands from the current folder; don't `cd`.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only edit `site/src/board/board.css`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/board-css.test.ts`
