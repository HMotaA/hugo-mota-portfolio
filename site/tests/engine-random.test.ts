import { describe, expect, test } from "vitest";
import { betaDraw, gamma, mulberry32, normal, uniformOpen } from "../src/engine/random";
import { mulberry32 as fromGeometry } from "../src/galaxy/geometry";

const N = 100_000;

function moments(draw: () => number, n = N): { mean: number; variance: number; min: number; max: number } {
  let sum = 0, sq = 0, min = Infinity, max = -Infinity;
  for (let i = 0; i < n; i++) {
    const x = draw();
    sum += x;
    sq += x * x;
    if (x < min) min = x;
    if (x > max) max = x;
  }
  const mean = sum / n;
  return { mean, variance: sq / n - mean * mean, min, max };
}

describe("mulberry32 and uniformOpen", () => {
  test("one generator, shared with the galaxy, same stream for the same seed", () => {
    expect(fromGeometry).toBe(mulberry32);
    const a = mulberry32(1);
    expect([a(), a(), a()].map((x) => x.toFixed(10))).toEqual(["0.6270739406", "0.0027357212", "0.5274470400"]);
  });
  test("uniformOpen never returns 0", () => {
    expect(uniformOpen(() => 0)).toBe(2 ** -33);
    expect(uniformOpen(() => 0.25)).toBe(0.25);
  });
});

describe("normal", () => {
  test("mean 0, variance 1, and two uniforms per draw", () => {
    const m = moments(() => normal(mulberry32(5)), 1);
    expect(Number.isFinite(m.mean)).toBe(true);
    const r = mulberry32(5);
    const s = moments(() => normal(r));
    expect(Math.abs(s.mean)).toBeLessThan(4 / Math.sqrt(N));
    expect(Math.abs(s.variance - 1)).toBeLessThan(0.02);
    let calls = 0;
    const counting = () => { calls++; return 0.5; };
    normal(counting);
    expect(calls).toBe(2);
  });
  test("finite even when the first uniform is 0", () => {
    expect(Number.isFinite(normal(() => 0))).toBe(true);
  });
});

describe("gamma", () => {
  test.each([0.05, 0.3, 1, 2.5, 40, 1e6])("shape %f has mean and variance equal to the shape", (shape) => {
    const r = mulberry32(17);
    const m = moments(() => gamma(shape, r));
    expect(Math.abs(m.mean - shape)).toBeLessThanOrEqual(4 * Math.sqrt(shape / N));
    expect(Math.abs(m.variance / shape - 1)).toBeLessThan(shape < 0.1 ? 0.1 : 0.05);
    expect(m.min).toBeGreaterThanOrEqual(0);
  });
});

describe("betaDraw", () => {
  const cases: [number, number][] = [[0.05, 2], [0.3, 2], [1, 1], [6.5, 43], [3000, 2000], [1e9, 1e9]];
  test.each(cases)("Beta(%f, %f) has the exact mean and variance", (a, b) => {
    const r = mulberry32(23);
    const m = moments(() => betaDraw(a, b, r));
    const mean = a / (a + b);
    const variance = (a * b) / ((a + b) ** 2 * (a + b + 1));
    expect(Math.abs(m.mean - mean)).toBeLessThanOrEqual(4 * Math.sqrt(variance / N));
    expect(Math.abs(m.variance / variance - 1)).toBeLessThan(a < 0.1 ? 0.1 : 0.05);
    expect(m.min).toBeGreaterThanOrEqual(0);
    expect(m.max).toBeLessThanOrEqual(1);
  });
  test("never NaN, even when both Gamma draws underflow", () => {
    const r = mulberry32(3);
    for (let i = 0; i < 20_000; i++) expect(Number.isNaN(betaDraw(1e-3, 1e-3, r))).toBe(false);
  });
  test("deterministic for a seed", () => {
    const a = mulberry32(99), b = mulberry32(99);
    expect(Array.from({ length: 50 }, () => betaDraw(2, 5, a))).toEqual(Array.from({ length: 50 }, () => betaDraw(2, 5, b)));
  });
});
