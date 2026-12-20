// @vitest-environment node
import { readFileSync, statSync } from "node:fs";
import { geoArea, geoContains } from "d3-geo";
import { feature } from "topojson-client";
import type { GeometryCollection, Objects, Topology } from "topojson-specification";
import { describe, expect, it } from "vitest";

// Contract on the committed map geometry (T-802b), built by `npm --prefix site run geo` from the boundary file,
// which is not committed. Codes come from the committed match table and the 2002 municipal centres.
const TOPO = new URL("../public/geo/muni2002.topo.json", import.meta.url);
const MATCH = new URL("../../data/geo/poligonos_a_muni2002.csv", import.meta.url);
const CENTRES = new URL("../../data/derived/geo_2002.csv", import.meta.url);
const MAX_BYTES = 400_000;
const MIN_CENTRES_INSIDE = 312; // the unsimplified boundaries hold 312 of 331 centres (T-802a)

const topo = JSON.parse(readFileSync(TOPO, "utf8")) as Topology<Objects>;
const rows = (url: URL): string[][] =>
  readFileSync(url, "utf8").trim().split("\n").slice(1).map((l) => l.split(","));
const collection = (name: string): GeometryCollection => {
  const o = topo.objects[name];
  if (o?.type !== "GeometryCollection") throw new Error(`no collection ${name}`);
  return o;
};
const expectedDept = new Map(
  rows(MATCH)
    .filter((r) => r[2] !== "lago")
    .map((r) => [Number(r[3]), Number(r[4])]),
);

describe("site/public/geo/muni2002.topo.json", () => {
  it("is under the size budget and quantized", () => {
    expect(statSync(TOPO).size).toBeLessThan(MAX_BYTES);
    expect(topo.transform).toBeDefined();
  });

  it("holds the 331 municipalities of the match table, each in its department", () => {
    const props = collection("municipios").geometries.map((g) => g.properties as { id: number; dept: number });
    expect(props).toHaveLength(331);
    expect(expectedDept.size).toBe(331);
    for (const p of props) expect(p.dept).toBe(expectedDept.get(p.id));
  });

  it("holds 22 departments and 2 lakes", () => {
    const ids = collection("departamentos").geometries.map((g) => (g.properties as { id: number }).id);
    expect(ids).toEqual(Array.from({ length: 22 }, (_, i) => i + 1));
    expect(collection("lagos").geometries).toHaveLength(2);
  });

  it("draws every shape the right way round", () => {
    for (const name of ["municipios", "departamentos", "lagos"]) {
      for (const f of feature(topo, collection(name)).features) expect(geoArea(f)).toBeLessThan(0.01);
    }
  });

  it("keeps each municipality's 2002 centre inside its shape as often as the full boundaries do", () => {
    const centre = new Map(rows(CENTRES).map((r) => [Number(r[0]), [Number(r[4]), Number(r[5])] as [number, number]]));
    const inside = feature(topo, collection("municipios")).features.filter((f) => {
      const c = centre.get((f.properties as { id: number }).id);
      return c !== undefined && geoContains(f, c);
    });
    expect(inside.length).toBeGreaterThanOrEqual(MIN_CENTRES_INSIDE);
  });
});
