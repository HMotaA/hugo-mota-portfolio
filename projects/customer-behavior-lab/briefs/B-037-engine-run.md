# Brief B-037: the engine run (spec brief, draw order as pseudocode)

## Goal
Create `site/src/engine/run.ts` with the exports below. The tests in `site/tests/engine-run.test.ts` (including the
statistical parity check against Python's 50-seed reference) and `site/tests/engine-timing.test.ts` must pass, and all
other tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/tests/engine-run.test.ts` and `site/tests/engine-timing.test.ts`
- **Do not open any other file**, and not the fixtures (large). What you use (all already written):
  - `../data/schema-types`: `EngineDoc` (`doc.cells.R|B|S` each with `alpha`, `beta`, `n_w` arrays; `doc.levels` with
    `channel`, `timing`, `clarity`, `lock_in_months`, `rate_pct` arrays; `doc.n_types`; `doc.constants.n_scenarios`).
  - `./acceptance`: `acceptance(R, S, B, dims): Float64Array` and `type Dims` (`{ n, T, C, tau, k, l, r }`).
  - `./noise`: `noiseTable(p, z, nW, constants): Float64Array` (p and z future-major: n x cells).
  - `./random`: `mulberry32(seed)`, `betaDraw(alpha, beta, random)`, `normal(random)`, `type Random`.
  - Don't `cd`. Don't run `npm install`.

## Context
A run draws n possible futures of every cell from its Beta posterior, adds the noise, and computes acceptance for every
type, channel and offer. Same seed, same futures. The page keeps the last run, so choosing another type re-slices the
same futures instead of drawing again.

## The file (write exactly these exports and steps, with no extra conditions)
Start with this comment:
```ts
/** Engine run: draw n futures of every cell from its Beta posterior with a seeded generator, add the noise and compute
 * acceptance for every offer. The order of draws is fixed: all Beta draws of R, then of B, then of S (future by
 * future, cell by cell), then all normals in the same order. A run is kept per seed, so picking another type or
 * offer re-slices the same futures. */
```
```ts
export interface Run { seed: number; dims: Dims; A: Float64Array }

/** The axis sizes of a run from the document's levels. */
export function dimsOf(doc: EngineDoc, n: number): Dims
//   { n, T: doc.n_types, C: levels.channel.length, tau: levels.timing.length, k: levels.clarity.length,
//     l: levels.lock_in_months.length, r: levels.rate_pct.length }

/** n futures for every type, channel and offer, from one seed. */
export function runEngine(doc: EngineDoc, seed: number, n: number = doc.constants.n_scenarios): Run
//   random = mulberry32(seed)
//   1. For name in ["R", "B", "S"], in this order: p[name] = Float64Array of n * cells, where for s in 0..n-1, for i in
//      0..cells-1: p[name][s * cells + i] = betaDraw(alpha[i] ?? 1, beta[i] ?? 1, random)
//   2. Then for name in ["R", "B", "S"], in this order: z = Float64Array of n * cells filled with normal(random) in
//      index order; noised[name] = noiseTable(p[name], z, doc.cells[name].n_w, doc.constants)
//   3. dims = dimsOf(doc, n); return { seed, dims, A: acceptance(noised.R, noised.S, noised.B, dims) }
//   (All Betas of all three tables come before any normal. Note acceptance takes R, S, B in that order.)

/** runEngine, kept for the last seed: the same seed returns the same run without drawing again. */
export function runCached(doc: EngineDoc, seed: number): Run
//   module-level `let last: Run | null = null`; if last?.seed !== seed: last = runEngine(doc, seed); return last
```
Keep two small private helpers if you like (one for a Beta table, one for a normal table); export nothing else.

## How to work
- Create the file with the write tool; run commands from the current folder; don't `cd`.
- If a check fails, fix your own file with small targeted edits; never rewrite it whole. The parity test takes about
  10 s; that is expected.

## Rules
- Only create `site/src/engine/run.ts`. No new dependencies. No `Math.random`, no `console`, no non-null assertions.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
