# Brief B-034: the engine's noise step (spec brief)

## Goal
Create `site/src/engine/noise.ts` with the type and three functions below. The tests in
`site/tests/engine-noise.test.ts` must pass, and all other tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/tests/engine-noise.test.ts`
- **Do not open any other file**, and not the fixtures (`site/fixtures/engine-parity.json` is 1.2 MB). From
  `../data/schema-types` you need `EngineDoc`; `EngineDoc["constants"]` has the numbers `thin_n`, `thin_floor_sd`,
  `sigma_model`, `clip` (and others). Import it with `import type`. Don't `cd`. Don't run `npm install`.

## Context
After the engine draws a probability p for every cell from its Beta posterior, it adds noise on the logit scale:
model error (`sigma_model`) for every cell, and more for a **thin** cell (fewer than `thin_n` weighted messages behind
it), at least `thin_floor_sd`. This is Python's `engine.draw_cells` after its two random draws; the test compares
your numbers with Python's to 1e-9.

## The file (write exactly these exports and steps, with no extra conditions)
Start with this comment:
```ts
/** Engine step 1 after the draws: model and thin-cell noise on the logit scale (engine.draw_cells in Python).
 * A cell's Beta draw p is clipped, moved by sd * z on the logit scale, and mapped back to a probability. */
```
```ts
export type Constants = EngineDoc["constants"];

/** The noise sd for a cell with n_w weighted messages: sigma_model, at least thin_floor_sd when the cell is thin. */
export function cellSd(nW: number, c: Constants): number
//   nW < c.thin_n ? Math.max(c.sigma_model, c.thin_floor_sd) : c.sigma_model

/** One noised cell: clip p to [clip, 1 - clip], add sd * z on the logit scale, back to a probability. */
export function noiseCell(p: number, z: number, nW: number, c: Constants): number
//   q = Math.min(Math.max(p, c.clip), 1 - c.clip)
//   return 1 / (1 + Math.exp(-(Math.log(q / (1 - q)) + cellSd(nW, c) * z)))    <- this exact order of operations

/** A whole table for n futures: p and z hold n x cells values (future-major: future s, cell i at s * cells + i). */
export function noiseTable(p: ArrayLike<number>, z: ArrayLike<number>, nW: readonly number[], c: Constants): Float64Array
//   cells = nW.length; out = new Float64Array(p.length)
//   for j in 0 .. p.length - 1:  out[j] = noiseCell(p[j] ?? 0, z[j] ?? 0, nW[j % cells] ?? 0, c)
```

## How to work
- Create the file with the write tool; run commands from the current folder; don't `cd`.
- If a check fails, fix your own file with small targeted edits; never rewrite it whole.

## Rules
- Only create `site/src/engine/noise.ts`. No new dependencies. No `console`, no non-null assertions (`!`).
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
