# Brief B-039a: rivers legend and offer count fix (exact-code brief; retry of B-039)

## Goal
Two exact fixes to your B-039 code. The new test "each legend entry keeps its key and its words together in one span"
in `site/tests/rivers.test.tsx` must pass, and all other tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/src/chapters/RiversChart.tsx` and `site/src/chapters/rivers.ts`. **Do not open any other file.** Don't `cd`.

## Change 1: `site/src/chapters/RiversChart.tsx`
Replace the six lines inside `<p className="legend" aria-hidden="true">` (three `<i>` and three `<span>` siblings)
with exactly these three lines, so each key and its words stay together:
```tsx
        <span><i className="key open" />Opened</span>
        <span><i className="key yes-open" />Said yes after opening</span>
        <span><i className="key yes-call" />Said yes on a call-back</span>
```

## Change 2: `site/src/chapters/rivers.ts`
- Change the import from `"../engine/acceptance"` to `import { offerCount, offerIndex } from "../engine/acceptance";`
- Replace `const O = d.tau * d.k * d.l * d.r;` with `const O = offerCount(d);`

Change nothing else.

## Rules
- Only these two files. Small edits; never rewrite a file whole.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
