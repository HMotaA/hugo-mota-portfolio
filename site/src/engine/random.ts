
/** Seeded random draws for the browser engine: uniform, normal, Gamma and Beta from mulberry32. The browser can't
 * reproduce numpy's stream, so parity with Python is statistical (M4 plan, section 5); these samplers are standard:
 * Box-Muller for the normal, Marsaglia-Tsang for the Gamma (with the boost for shape < 1), Beta = X / (X + Y). */

export type Random = () => number;

/** A seeded generator in [0, 1) (mulberry32): the same seed gives the same stream everywhere. */
export function mulberry32(seed: number): Random {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** A uniform in (0, 1): never 0, so a logarithm is always finite. */
export function uniformOpen(random: Random): number {
  const u = random();
  return u > 0 ? u : 2 ** -33;
}

/** A standard normal by Box-Muller from two uniforms (the second value is not cached). */
export function normal(random: Random): number {
  const u1 = uniformOpen(random);
  const u2 = random();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}

/** A Gamma(shape, 1) draw (Marsaglia and Tsang 2000). For shape < 1: Gamma(shape + 1) times u^(1 / shape), with u
 * drawn after the main draw. */
export function gamma(shape: number, random: Random): number {
  if (shape < 1) {
    const g = gamma(shape + 1, random);
    return g * Math.pow(uniformOpen(random), 1 / shape);
  }
  const d = shape - 1 / 3;
  const c = 1 / Math.sqrt(9 * d);
  for (;;) {
    const x = normal(random);
    const v0 = 1 + c * x;
    if (v0 <= 0) continue;
    const v = v0 * v0 * v0;
    const u = uniformOpen(random);
    if (u < 1 - 0.0331 * x ** 4) return d * v;
    if (Math.log(u) < 0.5 * x * x + d * (1 - v + Math.log(v))) return d * v;
  }
}

/** A Beta(alpha, beta) draw as X / (X + Y), X ~ Gamma(alpha), Y ~ Gamma(beta). If both underflow to 0 (tiny shapes),
 * returns the mean alpha / (alpha + beta) instead of 0 / 0. */
export function betaDraw(alpha: number, beta: number, random: Random): number {
  const x = gamma(alpha, random);
  const y = gamma(beta, random);
  const s = x + y;
  return s > 0 ? x / s : alpha / (alpha + beta);
}
