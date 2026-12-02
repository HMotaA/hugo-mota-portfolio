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

/** World coordinates, n x 3: q / q_max * span + min[axis]. */
export function worldPositions(g: Galaxy): Float32Array {
  const out = new Float32Array(g.n * 3);
  const { min, span, q_max } = g.scale;
  for (let i = 0; i < g.n * 3; i++) {
    out[i] = ((g.positions[i] ?? 0) / q_max) * span + (min[i % 3] ?? 0);
  }
  return out;
}

/** Fly-in start positions, n x 3, on a flattened shell around the galaxy. Draws three numbers per point, in order:
 * radius 2.2 + u * 1.2, angle th = u * 2pi, polar ph = acos(2u - 1); start = (r sin ph cos th, 0.6 r cos ph, r sin ph sin th). */
export function startPositions(n: number, random: () => number): Float32Array {
  const out = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) {
    const r = 2.2 + random() * 1.2;
    const th = random() * Math.PI * 2;
    const ph = Math.acos(2 * random() - 1);
    out[i * 3] = r * Math.sin(ph) * Math.cos(th);
    out[i * 3 + 1] = r * Math.cos(ph) * 0.6;
    out[i * 3 + 2] = r * Math.sin(ph) * Math.sin(th);
  }
  return out;
}

/** One fly-in delay in [0, 1) per point, drawn after the start positions. */
export function delays(n: number, random: () => number): Float32Array {
  const out = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    out[i] = random();
  }
  return out;
}

/** sRGB channels in [0, 1] of a "#rrggbb" colour (what the point shader writes to the screen as is). */
export function hexToRgb(hex: string): [number, number, number] {
  const v = Number.parseInt(hex.slice(1, 7), 16);
  return [((v >> 16) & 255) / 255, ((v >> 8) & 255) / 255, (v & 255) / 255];
}

/** Colour per point, n x 3 sRGB: the type's pastel if the customer said yes, its dim step if not (DESIGN.md). */
export function pointColours(g: Galaxy): Float32Array {
  const yes = Array.from(
    { length: 10 },
    (_, t) => hexToRgb(color[`type-${t + 1}` as keyof typeof color])
  );
  const no = Array.from(
    { length: 10 },
    (_, t) => hexToRgb(color[`type-${t + 1}-dim` as keyof typeof color])
  );
  const out = new Float32Array(g.n * 3);
  for (let i = 0; i < g.n; i++) {
    const t = (g.typeId[i] ?? 1) - 1;
    const c = (g.saidYes[i] === 1 ? yes : no)[t] ?? [0, 0, 0];
    out.set(c, i * 3);
  }
  return out;
}

/** Height of a yes-rate on the galaxy's log scale: y0 at lo, y1 at hi. */
export function heightOf(rate: number, height: Galaxy["layout"]["height"]): number {
  return (
    height.y0 +
    ((Math.log(rate) - Math.log(height.lo)) /
      (Math.log(height.hi) - Math.log(height.lo))) *
      (height.y1 - height.y0)
  );
}
