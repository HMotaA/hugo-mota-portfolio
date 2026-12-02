import { describe, expect, test } from "vitest";
import galaxyJson from "../public/data/v1/galaxy.json";
import { decodeGalaxy } from "../src/data/load";
import type { GalaxyDoc } from "../src/data/schema-types";
import { delays, heightOf, hexToRgb, mulberry32, pointColours, startPositions, worldPositions } from "../src/galaxy/geometry";
import { color } from "../src/tokens";

const g = decodeGalaxy(galaxyJson as GalaxyDoc);
const { min, span } = g.scale;

describe("mulberry32", () => {
  test("is deterministic, in [0, 1), and differs by seed", () => {
    const a = mulberry32(42), b = mulberry32(42), c = mulberry32(43);
    const xs = Array.from({ length: 1000 }, a);
    expect(Array.from({ length: 1000 }, b)).toEqual(xs);
    expect(xs.every((x) => x >= 0 && x < 1)).toBe(true);
    expect(c()).not.toBe(xs[0]);
    expect(Math.abs(xs.reduce((s, x) => s + x, 0) / 1000 - 0.5)).toBeLessThan(0.05);
  });

  test("is the standard mulberry32 (bryc), first values for seed 1", () => {
    const r = mulberry32(1);
    expect([r(), r(), r()].map((x) => x.toFixed(10))).toEqual(["0.6270739406", "0.0027357212", "0.5274470400"]);
  });
});

describe("worldPositions", () => {
  const w = worldPositions(g);
  test("one Float32 triple per point, dequantised per axis", () => {
    expect(w).toBeInstanceOf(Float32Array);
    expect(w).toHaveLength(g.n * 3);
    const expected = [9375, 1091, 3700].map((q, axis) => (q / 9999) * span + (min[axis] ?? 0));
    expect(Array.from(w.slice(0, 3))).toEqual(expected.map(Math.fround));
    const last = [5968, 5447, 372].map((q, axis) => Math.fround((q / 9999) * span + (min[axis] ?? 0)));
    expect(Array.from(w.slice(-3))).toEqual(last);
  });
  test("every coordinate lies inside the scale's box", () => {
    for (let i = 0; i < w.length; i++) {
      const lo = min[i % 3] ?? 0;
      expect(w[i]).toBeGreaterThanOrEqual(Math.fround(lo) - 1e-6);
      expect(w[i]).toBeLessThanOrEqual(lo + span + 1e-6);
    }
  });
});

describe("startPositions and delays", () => {
  test("three draws per point in order: radius, angle, polar", () => {
    const s = startPositions(2, mulberry32(7));
    const r = mulberry32(7);
    for (let i = 0; i < 2; i++) {
      const rad = 2.2 + r() * 1.2, th = r() * Math.PI * 2, ph = Math.acos(2 * r() - 1);
      expect(s[i * 3]).toBeCloseTo(rad * Math.sin(ph) * Math.cos(th), 6);
      expect(s[i * 3 + 1]).toBeCloseTo(rad * Math.cos(ph) * 0.6, 6);
      expect(s[i * 3 + 2]).toBeCloseTo(rad * Math.sin(ph) * Math.sin(th), 6);
    }
  });
  test("starts lie on a flattened shell between radius 2.2 and 3.4", () => {
    const s = startPositions(5000, mulberry32(3));
    for (let i = 0; i < 5000; i++) {
      const x = s[i * 3] ?? 0, y = (s[i * 3 + 1] ?? 0) / 0.6, z = s[i * 3 + 2] ?? 0;
      const r = Math.hypot(x, y, z);
      expect(r).toBeGreaterThanOrEqual(2.2 - 1e-5);
      expect(r).toBeLessThan(3.4 + 1e-5);
    }
  });
  test("delays are the next draws, one per point", () => {
    const r = mulberry32(9);
    startPositions(4, r);
    const d = delays(3, r);
    const check = mulberry32(9);
    for (let i = 0; i < 12; i++) check();
    expect(Array.from(d)).toEqual([check(), check(), check()].map(Math.fround));
  });
});

describe("colours", () => {
  test("hexToRgb reads sRGB channels", () => {
    expect(hexToRgb("#000000")).toEqual([0, 0, 0]);
    expect(hexToRgb("#ff8000")).toEqual([1, 128 / 255, 0]);
    expect(hexToRgb("#090d18eb")).toEqual([9 / 255, 13 / 255, 24 / 255]);
  });
  test("a yes point takes its type's pastel, a no point its dim step", () => {
    const c = pointColours(g);
    expect(c).toHaveLength(g.n * 3);
    let checkedYes = 0, checkedNo = 0;
    for (let i = 0; i < g.n; i += 97) {
      const t = g.typeId[i] ?? 0;
      const key = (g.saidYes[i] === 1 ? `type-${t}` : `type-${t}-dim`) as keyof typeof color;
      expect(Array.from(c.slice(i * 3, i * 3 + 3))).toEqual(hexToRgb(color[key]).map(Math.fround));
      if (g.saidYes[i] === 1) checkedYes++; else checkedNo++;
    }
    expect(checkedYes).toBeGreaterThan(0);
    expect(checkedNo).toBeGreaterThan(0);
  });
});

describe("heightOf", () => {
  const h = g.layout.height;
  test("maps lo to y0 and hi to y1 on a log scale", () => {
    expect(heightOf(h.lo, h)).toBeCloseTo(h.y0, 12);
    expect(heightOf(h.hi, h)).toBeCloseTo(h.y1, 12);
    expect(heightOf(Math.sqrt(h.lo * h.hi), h)).toBeCloseTo((h.y0 + h.y1) / 2, 12);
  });
});
