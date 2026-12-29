# Brief B-076: chapter 2's type numerals at 11 px (exact-code brief; M7 A1, F9)

## Goal
The interaction sweep (ui-audit, minimum text 11 px since 2026-12-14) found the numeral on each of chapter 2's ten
type cards at 10 px, on phones and laptops. Plan `docs/plans/M7-release-candidate.md`, amendment 3. The numeral is
hidden from screen readers but read by sight, so it follows the same 11 px floor as all visible text.

Apply exactly the diff below. The test "chapter 2's type numerals are at least 11 px" in `site/e2e/site.spec.ts` must
pass. **Do not edit any test.**

## Files to read (only these)
- `site/src/styles.css`, only to apply the edit. **Do not open any other file.** Don't `cd`.
- Do not read `docs/`, `briefs/`, `site/tests/` or `site/e2e/`: everything you need is in this brief.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/styles.css b/site/src/styles.css
index 7953560..d8eae8f 100644
--- a/site/src/styles.css
+++ b/site/src/styles.css
@@ -89,7 +89,7 @@ h2 { font-size: clamp(1.7rem, 4vw, 2.8rem); line-height: 1.02; max-width: 20ch }
 .tcard[data-type="5"] { --c: var(--type-5); --d: var(--type-5-dim) } .tcard[data-type="6"] { --c: var(--type-6); --d: var(--type-6-dim) }
 .tcard[data-type="7"] { --c: var(--type-7); --d: var(--type-7-dim) } .tcard[data-type="8"] { --c: var(--type-8); --d: var(--type-8-dim) }
 .tcard[data-type="9"] { --c: var(--type-9); --d: var(--type-9-dim) } .tcard[data-type="10"] { --c: var(--type-10); --d: var(--type-10-dim) }
-.tcard .num { width: 18px; height: 18px; font-size: 10px; vertical-align: 1px }
+.tcard .num { width: 18px; height: 18px; font-size: 11px; vertical-align: 1px }
 .astable { margin-bottom: 16px } .astable summary { cursor: pointer; color: var(--dust); font: 500 13px var(--font-data) }
 .astable table { border-collapse: collapse; margin-top: 10px; font-variant-numeric: tabular-nums }
 .astable caption { text-align: left; color: var(--dust); padding-bottom: 6px }
```

## Rules
- Only this one line of this one file; a small targeted edit (never rewrite the file).
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run build && npm --prefix site run e2e -- e2e/site.spec.ts -g "F9"`
