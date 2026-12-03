# Brief B-045: rivers yes-segment edge (exact-code brief; from the ui-audit)

## Goal
The ui-audit found the rivers' yes segment (type colour) too close to the opened fill behind it for four types
(2.57–2.90:1; a data mark needs 3:1). End each yes segment with a 2 px night edge. All tests keep passing.
**Do not edit any test.**

## Files to read (only these)
- `site/src/styles.css`. **Do not open any other file.** Don't `cd`.

## Change
Right after the line that starts `.track .yes-call {`, add exactly this line:
```css
.track .yes-open, .track .yes-call { box-shadow: 2px 0 0 var(--night) }
```
Change nothing else.

## Rules
- Only this file; one small edit.
- **After your edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
