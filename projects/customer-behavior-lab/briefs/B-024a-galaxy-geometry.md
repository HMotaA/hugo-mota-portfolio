# Brief B-024a: galaxy maths, part 1 (spec brief, TypeScript)

## Goal
Create `site/src/galaxy/geometry.ts` with the seven functions below. The tests in `site/tests/galaxy-geometry.test.ts`
must pass, and all other tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/tests/galaxy-geometry.test.ts`
- **Do not open any other file.** What you need from other files:
  - `../data/load` exports `type Galaxy = { n: number; positions: Int16Array (n*3, values 0..q_max);
    typeId: Uint8Array (n, values 1..10); saidYes: Uint8Array (n, 0 or 1); scale: { min: number[] (3), span: number,
    q_max: 9999 }; layout: { height: { lo, hi, y0, y1 }, ... } }`.
  - `../tokens` exports `color`, an object from token name to `"#rrggbb"`, with keys `"type-1"` … `"type-10"` and
    `"type-1-dim"` … `"type-10-dim"`.
- Don't `cd`. Don't run `npm install`.

## Context
Chapter 1 shows 31,294 customers as points in 3D. These pure functions turn the decoded data into the arrays the
three.js scene uploads: world positions, fly-in start positions and delays (from a seeded generator, so every visit
and every test is the same), colours, and the height of a yes-rate on the galaxy's log scale.

## The file (write exactly these exports and steps, with no extra conditions or helpers)
```ts
/** Galaxy maths, part 1: where each point sits, where it starts its fly-in, and its colour. Pure functions on the
 * decoded galaxy (data/load.ts); the three.js scene only uploads these arrays. Ported from the story preview. */
import type { Galaxy } from "../data/load";
import { color } from "../tokens";

/** A seeded random generator in [0, 1) (mulberry32): the fly-in is the same on every visit and in every test. */
export function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
```
(copy `mulberry32` exactly as above.)

```ts
/** World coordinates, n x 3: q / q_max * span + min[axis]. */
export function worldPositions(g: Galaxy): Float32Array
//   out = new Float32Array(g.n * 3); const { min, span, q_max } = g.scale
//   for i in 0 .. g.n*3 - 1:  out[i] = ((g.positions[i] ?? 0) / q_max) * span + (min[i % 3] ?? 0)

/** Fly-in start positions, n x 3, on a flattened shell around the galaxy. Draws three numbers per point, in order:
 * radius 2.2 + u * 1.2, angle th = u * 2pi, polar ph = acos(2u - 1); start = (r sin ph cos th, 0.6 r cos ph, r sin ph sin th). */
export function startPositions(n: number, random: () => number): Float32Array
//   for each point i in order: r = 2.2 + random() * 1.2; th = random() * Math.PI * 2; ph = Math.acos(2 * random() - 1)
//   out[i*3] = r * Math.sin(ph) * Math.cos(th); out[i*3+1] = r * Math.cos(ph) * 0.6; out[i*3+2] = r * Math.sin(ph) * Math.sin(th)

/** One fly-in delay in [0, 1) per point, drawn after the start positions. */
export function delays(n: number, random: () => number): Float32Array
//   out[i] = random() for each i in order

/** sRGB channels in [0, 1] of a "#rrggbb" colour (what the point shader writes to the screen as is). */
export function hexToRgb(hex: string): [number, number, number]
//   v = Number.parseInt(hex.slice(1, 7), 16)   (an 8-digit "#rrggbbaa" ignores its alpha this way)
//   return [((v >> 16) & 255) / 255, ((v >> 8) & 255) / 255, (v & 255) / 255]

/** Colour per point, n x 3 sRGB: the type's pastel if the customer said yes, its dim step if not (DESIGN.md). */
export function pointColours(g: Galaxy): Float32Array
//   yes = for t in 0..9: hexToRgb(color[`type-${t + 1}` as keyof typeof color])
//   no  = for t in 0..9: hexToRgb(color[`type-${t + 1}-dim` as keyof typeof color])
//   for each point i: t = (g.typeId[i] ?? 1) - 1; out.set((g.saidYes[i] === 1 ? yes : no)[t] ?? [0, 0, 0], i * 3)

/** Height of a yes-rate on the galaxy's log scale: y0 at lo, y1 at hi. */
export function heightOf(rate: number, height: Galaxy["layout"]["height"]): number
//   height.y0 + ((Math.log(rate) - Math.log(height.lo)) / (Math.log(height.hi) - Math.log(height.lo))) * (height.y1 - height.y0)
```

## Known pitfalls
- The order of random draws matters: per point radius, angle, polar, then the next point. Never draw ahead.
- The project uses `noUncheckedIndexedAccess`: indexing an array gives `T | undefined`, hence the `?? 0` above.
- The hex numbers inside `mulberry32` are not colours; keep them as written (8 digits).

## How to work
- Create the file with the write tool; run commands from the current folder; don't `cd`.
- If a check fails, fix your own file with small targeted edits; never rewrite it whole.

## Rules
- Only create `site/src/galaxy/geometry.ts`. No new dependencies. No colour literals, no `console` calls,
  no `Math.random`.
- These must pass: `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
