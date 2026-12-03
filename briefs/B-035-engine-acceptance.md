# Brief B-035: acceptance for every offer, and its slices (spec brief, strides as pseudocode)

## Goal
Create `site/src/engine/acceptance.ts` with the interface and five exports below. The tests in
`site/tests/engine-acceptance.test.ts` must pass, and all other tests keep passing. **Do not edit any test.**
(`decisionValues` is tested in a later brief, but write it now as specified.)

## Files to read (only these)
- `site/tests/engine-acceptance.test.ts`
- **Do not open any other file**, and not the fixtures (1.2 MB). Don't `cd`. Don't run `npm install`.

## Context
For every possible future, type, channel and offer, the engine computes acceptance `A = R * S + (1 - R) * B`: the open
rate R times the yes-rate once opened S, plus the call-back route B for those who didn't open. All arrays are flat
and **row-major**: future first, then type, channel, timing, clarity, lock-in, rate. R has no clarity / lock-in /
rate axes (it depends on future, type, channel, timing); B depends only on future, type, channel.

## The file (write exactly these exports and steps, with no extra conditions)
Start with this comment:
```ts
/** Engine step 2: acceptance A = R * S + (1 - R) * B for every offer (engine.acceptance in Python), its slices, and
 * M1's decision values. All arrays are flat and row-major: future first, then type, channel, timing, clarity,
 * lock-in, rate, as in engine.json. */
```
```ts
/** The sizes of the axes: n futures, T types, C channels, then timing, clarity, lock-in, rate. */
export interface Dims { n: number; T: number; C: number; tau: number; k: number; l: number; r: number }

/** Offers per channel: timing x clarity x lock-in x rate (16). */
export const offerCount = (d: Dims): number => d.tau * d.k * d.l * d.r;

/** A for every future, type, channel and offer: n x T x C x tau x k x l x r. */
export function acceptance(R: ArrayLike<number>, S: ArrayLike<number>, B: ArrayLike<number>, d: Dims): Float64Array
//   O = offerCount(d); A = new Float64Array(d.n * d.T * d.C * O)
//   for sc in 0 .. d.n * d.T * d.C - 1:          (sc is the flattened (future, type, channel) index)
//     b = B[sc] ?? 0
//     for o in 0 .. O - 1:
//       tau = Math.floor(o / (d.k * d.l * d.r))   (the timing index of offer o)
//       r = R[sc * d.tau + tau] ?? 0
//       i = sc * O + o
//       A[i] = r * (S[i] ?? 0) + (1 - r) * b
//   return A

/** Futures x channels for type t and offer o (o in engine order: timing, clarity, lock-in, rate). */
export function fanSlice(A: ArrayLike<number>, d: Dims, t: number, o: number): Float64Array
//   O = offerCount(d); out = new Float64Array(d.n * d.C)
//   for s in 0 .. d.n - 1, for c in 0 .. d.C - 1:  out[s * d.C + c] = A[((s * d.T + t) * d.C + c) * O + o] ?? 0

/** M1's decision values: for each future and type, the best A over every other lever, per option of one lever.
 * axis: 0 channel, 1 timing, 2 clarity, 3 lock-in. Returns n x T x options. */
export function decisionValues(A: ArrayLike<number>, d: Dims, axis: 0 | 1 | 2 | 3): { values: Float64Array; options: number }
//   sizes = [d.C, d.tau, d.k, d.l, d.r]; options = sizes[axis] ?? 1; per = d.C * offerCount(d)
//   values = new Float64Array(d.n * d.T * options).fill(-Infinity)
//   for st in 0 .. d.n * d.T - 1:                 (flattened (future, type))
//     for j in 0 .. per - 1:                       (flattened (channel, timing, clarity, lock-in, rate))
//       split j into idx[0..4] by mixed radix, last axis fastest:
//         rest = j; for a from 4 down to 0: idx[a] = rest % sizes[a]; rest = Math.floor(rest / sizes[a])
//       v = A[st * per + j] ?? -Infinity
//       at = st * options + idx[axis]
//       if v > values[at]: values[at] = v
//   return { values, options }
```

## How to work
- Create the file with the write tool; run commands from the current folder; don't `cd`.
- If a check fails, fix your own file with small targeted edits; never rewrite it whole.

## Rules
- Only create `site/src/engine/acceptance.ts`. No new dependencies. No `console`, no non-null assertions (`!`).
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
