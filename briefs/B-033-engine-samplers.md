# Brief B-033: random samplers for the browser engine (spec brief with pseudocode)

## Goal
1. Create `site/src/engine/random.ts` with the six exports below.
2. Apply the diff to `site/src/galaxy/geometry.ts`, exactly: `mulberry32` moves to the engine and the galaxy
   re-exports it.

The tests in `site/tests/engine-random.test.ts` and all other tests must pass. **Do not edit any test.**

## Files to read (only these)
- `site/tests/engine-random.test.ts`
- `site/src/galaxy/geometry.ts` (you edit it; copy its `mulberry32` body into the new file unchanged)
- **Do not open any other file.** Don't `cd`. Don't run `npm install`.

## Context
The browser engine draws 200 possible futures by sampling every cell from a Beta distribution. The browser can't
reproduce numpy's random stream, so these are standard textbook samplers, checked by their means and variances.

## `site/src/engine/random.ts` (write exactly these exports and steps, with no extra conditions)
Start with this comment:
```ts
/** Seeded random draws for the browser engine: uniform, normal, Gamma and Beta from mulberry32. The browser can't
 * reproduce numpy's stream, so parity with Python is statistical (M4 plan, section 5); these samplers are standard:
 * Box-Muller for the normal, Marsaglia-Tsang for the Gamma (with the boost for shape < 1), Beta = X / (X + Y). */
```
```ts
export type Random = () => number;

/** A seeded generator in [0, 1) (mulberry32): the same seed gives the same stream everywhere. */
export function mulberry32(seed: number): Random            // body copied unchanged from geometry.ts

/** A uniform in (0, 1): never 0, so a logarithm is always finite. */
export function uniformOpen(random: Random): number
//   u = random(); return u > 0 ? u : 2 ** -33

/** A standard normal by Box-Muller from two uniforms (the second value is not cached). */
export function normal(random: Random): number
//   u1 = uniformOpen(random); u2 = random()            <- exactly two calls, in this order
//   return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2)

/** A Gamma(shape, 1) draw (Marsaglia and Tsang 2000). For shape < 1: Gamma(shape + 1) times u^(1 / shape), with u
 * drawn after the main draw. */
export function gamma(shape: number, random: Random): number
//   if shape < 1: g = gamma(shape + 1, random); return g * Math.pow(uniformOpen(random), 1 / shape)
//   d = shape - 1/3; c = 1 / Math.sqrt(9 * d)
//   loop forever:
//     x = normal(random); v0 = 1 + c * x; if v0 <= 0: continue
//     v = v0 * v0 * v0; u = uniformOpen(random)
//     if u < 1 - 0.0331 * x^4: return d * v
//     if Math.log(u) < 0.5 * x * x + d * (1 - v + Math.log(v)): return d * v

/** A Beta(alpha, beta) draw as X / (X + Y), X ~ Gamma(alpha), Y ~ Gamma(beta). If both underflow to 0 (tiny shapes),
 * returns the mean alpha / (alpha + beta) instead of 0 / 0. */
export function betaDraw(alpha: number, beta: number, random: Random): number
//   x = gamma(alpha, random); y = gamma(beta, random); s = x + y
//   return s > 0 ? x / s : alpha / (alpha + beta)
```
Write the "loop forever" as `for (;;) { ... }`.

## Diff for `site/src/galaxy/geometry.ts` (apply exactly)
```diff
diff --git a/site/src/galaxy/geometry.ts b/site/src/galaxy/geometry.ts
index c8f1450..c086911 100644
--- a/site/src/galaxy/geometry.ts
+++ b/site/src/galaxy/geometry.ts
@@ -3,17 +3,8 @@
 import type { Galaxy } from "../data/load";
 import { color } from "../tokens";
 
-/** A seeded random generator in [0, 1) (mulberry32): the fly-in is the same on every visit and in every test. */
-export function mulberry32(seed: number): () => number {
-  let a = seed >>> 0;
-  return () => {
-    a = (a + 0x6d2b79f5) >>> 0;
-    let t = a;
-    t = Math.imul(t ^ (t >>> 15), t | 1);
-    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
-    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
-  };
-}
+/** The seeded generator now lives with the engine's samplers; re-exported so the galaxy keeps its import. */
+export { mulberry32 } from "../engine/random";
 
 /** World coordinates, n x 3: q / q_max * span + min[axis]. */
 export function worldPositions(g: Galaxy): Float32Array {
```

## How to work
- Create the file with the write tool; apply the diff with small targeted edits. Run commands from the current
  folder; don't `cd`. If a check fails, fix `random.ts` with small targeted edits.

## Rules
- Only these two files. No new dependencies. No `Math.random`, no `console`, no non-null assertions (`!`).
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
