# Brief B-088: every show-more toggle meets the 24 px tap minimum (exact-code brief; M7 part B, on the site)

## Goal
On phones, the "Show the numbers" / "Show as a table" toggles (`.astable summary`) and chapter 3's "Three moments" /
"Show the persona's card" toggles (`.more summary`) are 17 px tall, under WCAG 2.5.8's 24 px minimum. Add 4 px of
padding above and below each, so every toggle is at least 24 px tall.

Apply exactly the diff below. The end-to-end tests named "tap minimum" in `site/e2e/site.spec.ts` must pass.
**Do not edit any test.**

## Files to read (only these)
- Every path in this brief is relative to the project folder, `projects/customer-behavior-lab/`, which is your
  working directory. Never read or write at the repository root or anywhere outside the project folder.
- `site/src/styles.css`, only to apply the edit. **Do not open any other file.** Don't `cd`.
- Do not read `docs/`, `briefs/`, `reports/` or `site/e2e/`: everything you need is in this brief.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/styles.css b/site/src/styles.css
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -90,7 +90,7 @@
 .tcard[data-type="7"] { --c: var(--type-7); --d: var(--type-7-dim) } .tcard[data-type="8"] { --c: var(--type-8); --d: var(--type-8-dim) }
 .tcard[data-type="9"] { --c: var(--type-9); --d: var(--type-9-dim) } .tcard[data-type="10"] { --c: var(--type-10); --d: var(--type-10-dim) }
 .tcard .num { width: 18px; height: 18px; font-size: 11px; vertical-align: 1px }
-.astable { margin-bottom: 16px } .astable summary { cursor: pointer; color: var(--dust); font: 500 13px var(--font-data) }
+.astable { margin-bottom: 16px } .astable summary { cursor: pointer; padding: 4px 0; color: var(--dust); font: 500 13px var(--font-data) }
 .astable table { border-collapse: collapse; margin-top: 10px; font-variant-numeric: tabular-nums }
 .astable caption { text-align: left; color: var(--dust); padding-bottom: 6px }
 .astable th, .astable td { text-align: left; padding: 4px 16px 4px 0; border-bottom: 1px solid var(--rule) }
@@ -186,7 +186,7 @@
 .answer .said { font: 500 12px var(--font-data); text-transform: uppercase; letter-spacing: 0.04em; color: var(--dust) }
 .answer footer .chip { white-space: normal }
 .answer.left { color: var(--dust); font-style: italic; border-style: dashed }
-.more summary { cursor: pointer; color: var(--dust); font: 500 13px var(--font-data) }
+.more summary { cursor: pointer; padding: 4px 0; color: var(--dust); font: 500 13px var(--font-data) }
 .more[open] summary { margin-bottom: 8px }
 .more .note { margin-bottom: 8px; font-size: 0.9rem }
 .moments { margin: 0; padding-left: 18px; display: grid; gap: 12px }
```

## Rules
- Only this file; exactly the two lines in the diff, with small targeted edits (never rewrite the whole file).
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run build && npm --prefix site run e2e -- -g "tap minimum" --reporter=line`
