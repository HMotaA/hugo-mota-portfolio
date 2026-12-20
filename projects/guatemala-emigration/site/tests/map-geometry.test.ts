// @vitest-environment node
// Tests for site/src/map/geometry.ts (M8, B-080), on the committed topology and on hand-made shapes.
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import {
  bandFill,
  centres,
  flightPath,
  lineWidth,
  MAP_WIDTH,
  MAX_LINE,
  MIN_LINE,
  PAD,
  parseTopology,
  pathOf,
  projectionFor,
  RAIL_X,
  railY,
  VIEW_HEIGHT,
  VIEW_WIDTH,
} from "../src/map/geometry";

const TOPO = JSON.parse(readFileSync(new URL("../public/geo/muni2002.topo.json", import.meta.url), "utf8")) as unknown;

describe("constants", () => {
  it("are the layout the plan draws", () => {
    expect([VIEW_WIDTH, VIEW_HEIGHT, MAP_WIDTH, RAIL_X, PAD, MIN_LINE, MAX_LINE]).toEqual([
      1000, 640, 620, 880, 16, 0.5, 14,
    ]);
  });
});

describe("parseTopology", () => {
  it("returns 22 departments, 331 municipalities and 2 lakes from the committed file", () => {
    const s = parseTopology(TOPO);
    expect(s.departamentos.features).toHaveLength(22);
    expect(s.municipios.features).toHaveLength(331);
    expect(s.lagos.features).toHaveLength(2);
    expect(s.departamentos.features.map((f) => f.properties.id).sort((a, b) => a - b)).toEqual(
      Array.from({ length: 22 }, (_, i) => i + 1),
    );
  });

  it("throws on data that is not a topology, and on a missing collection", () => {
    expect(() => parseTopology(null)).toThrow("map data is not a topology");
    expect(() => parseTopology({ type: "FeatureCollection" })).toThrow("map data is not a topology");
    const t = JSON.parse(JSON.stringify(TOPO)) as { objects: Record<string, unknown> };
    delete t.objects.lagos;
    expect(() => parseTopology(t)).toThrow("map data has no lagos collection");
  });
});

describe("projectionFor and centres", () => {
  const s = parseTopology(TOPO);
  const p = projectionFor(s);
  const c = centres(s, p);

  it("fits every department inside the map area, left of the rail", () => {
    for (const [, [x, y]] of c) {
      expect(x).toBeGreaterThan(PAD);
      expect(x).toBeLessThan(MAP_WIDTH - PAD);
      expect(y).toBeGreaterThan(PAD);
      expect(y).toBeLessThan(VIEW_HEIGHT - PAD);
    }
    expect(c.size).toBe(22);
  });

  it("puts Huehuetenango (13) north-west of Jutiapa (22) and Petén (17) north of both", () => {
    const [hx, hy] = c.get(13) ?? [0, 0];
    const [jx, jy] = c.get(22) ?? [0, 0];
    const [, py] = c.get(17) ?? [0, 0];
    expect(hx).toBeLessThan(jx);
    expect(hy).toBeLessThan(jy);
    expect(py).toBeLessThan(hy);
  });

  it("draws a non-empty path for every department", () => {
    for (const f of s.departamentos.features) expect(pathOf(f, p)).toMatch(/^M[\d.-]+,[\d.-]+L/);
  });
});

describe("railY", () => {
  it("spaces 12 slots evenly from PAD to VIEW_HEIGHT - PAD", () => {
    expect(railY(0, 12)).toBe(16);
    expect(railY(11, 12)).toBe(624);
    expect(railY(1, 12) - railY(0, 12)).toBeCloseTo(608 / 11, 10);
  });

  it("centres a single slot", () => {
    expect(railY(0, 1)).toBe(320);
  });
});

describe("flightPath", () => {
  it("is a sideways cubic whose control points share the midpoint x", () => {
    expect(flightPath([100, 200], 50)).toBe("M100.0,200.0C490.0,200.0 490.0,50.0 880,50.0");
  });

  it("rounds to one decimal", () => {
    expect(flightPath([100.04, 199.96], 50.06)).toBe("M100.0,200.0C490.0,200.0 490.0,50.1 880,50.1");
  });
});

describe("lineWidth", () => {
  it("is 0 for a hidden count or no maximum", () => {
    expect(lineWidth(null, 100)).toBe(0);
    expect(lineWidth(5, 0)).toBe(0);
  });

  it("is linear from MIN_LINE to MAX_LINE", () => {
    expect(lineWidth(0, 100)).toBe(0.5);
    expect(lineWidth(100, 100)).toBe(14);
    expect(lineWidth(50, 100)).toBe(7.25);
  });
});

describe("bandFill", () => {
  it("names the sequential token of bands 1 to 5", () => {
    expect([1, 2, 3, 4, 5].map(bandFill)).toEqual([
      "var(--data-seq-1)",
      "var(--data-seq-2)",
      "var(--data-seq-3)",
      "var(--data-seq-4)",
      "var(--data-seq-5)",
    ]);
  });

  it("throws outside 1 to 5", () => {
    for (const b of [0, 6, 2.5]) expect(() => bandFill(b)).toThrow(`band ${b} is not 1 to 5`);
  });
});
