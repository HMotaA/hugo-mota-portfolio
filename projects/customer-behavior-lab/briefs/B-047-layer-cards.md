# Brief B-047: chapter 7 layer cards in one row on tablets (exact-code brief; from the ui-audit)

## Goal
At 768 px the three layer cards on chapter 7 wrap two and one, leaving the AI card alone. A smaller minimum width keeps
them in one row on tablets and stacked on phones. All tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/src/styles.css`. **Do not open any other file.** Don't `cd`.

## Change
In the line that starts `.layers {`, change `minmax(240px, 1fr)` to `minmax(200px, 1fr)`. Change nothing else.

## Rules
- Only this file; one small edit.
- **After your edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
