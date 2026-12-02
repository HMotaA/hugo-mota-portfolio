# Brief B-036: how sure is a choice (spec brief: rules only)

## Goal
Create `site/src/engine/summary.ts` with the types and two functions below. The tests in
`site/tests/engine-summary.test.ts` must pass, and all other tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/tests/engine-summary.test.ts`
- **Do not open any other file**, and not the fixtures (1.2 MB). From `./noise` you need `type Constants` (it has the
  numbers `robust` 0.8, `leaning` 0.5, `delta` 0.01 and `tie_eps` 1e-12). Import it with `import type`.
  Don't `cd`. Don't run `npm install`.

## Context
For a set of possible futures and options (for example 200 futures x 4 channels), the engine asks: which option is
best on average, and how often is it within 1 percentage point (`delta`) of the best option in each future? That
share is `p_within`; it gives the label. This is Python's `engine.regret_summary`; the tests compare with Python.

## Exports (write exactly these rules, with no extra conditions)
Start with this comment:
```ts
/** Engine step 3: how sure is a choice? (engine.regret_summary in Python.) For a futures x options matrix: each
 * option's mean, the best option (highest mean, first on ties), each option's p_within (share of futures within
 * delta of that future's best), the label and the equivalent options. */
```
```ts
export type Label = "Robust" | "Leaning" | "Depends on assumptions";

export interface Summary {
  mean: number[];            // per option: average over the n futures
  best: number;              // index of the highest mean; on a tie, the lowest index
  p_within: number;          // p_within_all[best]
  label: Label;              // labelFor(p_within)
  equivalent: number[];      // every other option o (o !== best) with p_within_all[o] >= robust, in index order
  p_within_all: number[];    // per option: (number of futures where top - v <= delta + tie_eps) / n
  expected_regret: number;   // average over futures of (top - v[best])
}

/** Robust if p >= robust, Leaning if p >= leaning, Depends on assumptions otherwise. */
export function labelFor(p: number, c: Constants): Label

/** Summarise v, n futures x m options, row-major (future s, option o at s * m + o). */
export function summarize(v: ArrayLike<number>, n: number, m: number, c: Constants): Summary
```
Rules for `summarize`: `top` is the largest value in that future (row). Use `>` (strictly greater) when picking the best
mean, so the first index wins a tie. Read values as `v[i] ?? 0`.

## How to work
- Create the file with the write tool; run commands from the current folder; don't `cd`.
- If a check fails, fix your own file with small targeted edits; never rewrite it whole.

## Rules
- Only create `site/src/engine/summary.ts`. No new dependencies. No `console`, no non-null assertions (`!`).
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
