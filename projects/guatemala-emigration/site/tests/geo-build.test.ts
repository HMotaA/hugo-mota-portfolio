import { geoArea } from "d3-geo";
import { feature } from "topojson-client";
import type { GeometryCollection } from "topojson-specification";
import { describe, expect, it } from "vitest";
import { KEEP_QUANTILE, QUANTIZATION, buildTopology, mergeBy, readMatches, rewind } from "../geo/build-geo";

// T-802b. Synthetic shapes only: four unit squares in a row, wound anticlockwise as RFC 7946 files are.
// A and B belong to municipality 101, C to 102 (both department 1), D to 1001 (department 10), and L is a lake.
const square = (x: number): GeoJSON.Polygon => ({
  type: "Polygon",
  coordinates: [[[x, 0], [x + 1, 0], [x + 1, 1], [x, 1], [x, 0]]],
});
const shape = (id: string, x: number): GeoJSON.Feature => ({
  type: "Feature",
  properties: { shapeID: id, shapeName: id },
  geometry: square(x),
});
const FC: GeoJSON.FeatureCollection = {
  type: "FeatureCollection",
  // Out of code order on purpose: the output must still come sorted by code.
  features: [shape("D", 3), shape("C", 2), shape("A", 0), shape("L", 4), shape("B", 1)],
};
const CSV = [
  "shape_id,shape_name,tipo,muni_2002,departamento,dist_km",
  "A,Alfa,2002,101,1,0.5",
  "B,Beta,nuevo_2018,101,1,1.2",
  "C,Gama,2002,102,1,0.1",
  "D,Delta,2002,1001,10,0.3",
  "L,Lago,lago,,,",
].join("\n");

const collection = (topo: ReturnType<typeof buildTopology>, name: string): GeometryCollection => {
  const o = topo.objects[name];
  if (o?.type !== "GeometryCollection") throw new Error(`no collection ${name}`);
  return o;
};

describe("readMatches", () => {
  it("reads codes as numbers and blank codes as null", () => {
    const m = readMatches(CSV);
    expect(m.size).toBe(5);
    expect(m.get("B")).toEqual({ muni: 101, dept: 1, tipo: "nuevo_2018" });
    expect(m.get("L")).toEqual({ muni: null, dept: null, tipo: "lago" });
  });

  it("finds columns by name, not position", () => {
    const swapped = "departamento,muni_2002,tipo,shape_id\n3,301,2002,X";
    expect(readMatches(swapped).get("X")).toEqual({ muni: 301, dept: 3, tipo: "2002" });
  });

  it("throws on a missing column and on a repeated shape id", () => {
    expect(() => readMatches("shape_id,tipo,muni_2002\nA,2002,101")).toThrow("missing column departamento");
    expect(() => readMatches(`${CSV}\nA,Alfa,2002,101,1,0.5`)).toThrow("shape_id A twice");
  });
});

describe("rewind", () => {
  it("reverses every ring of a Polygon and a MultiPolygon", () => {
    const p = rewind(square(0));
    expect(p).toEqual({ type: "Polygon", coordinates: [[[0, 0], [0, 1], [1, 1], [1, 0], [0, 0]]] });
    const mp = rewind({ type: "MultiPolygon", coordinates: [square(0).coordinates, square(5).coordinates] });
    expect(mp.type).toBe("MultiPolygon");
    expect(mp.coordinates[1]).toEqual([[[5, 0], [5, 1], [6, 1], [6, 0], [5, 0]]]);
  });

  it("turns an anticlockwise square into a small area for d3, not the rest of the globe", () => {
    expect(geoArea(square(0))).toBeGreaterThan(2 * Math.PI);
    expect(geoArea(rewind(square(0)))).toBeLessThan(0.001);
  });

  it("throws on anything that is not an area", () => {
    expect(() => rewind({ type: "Point", coordinates: [0, 0] })).toThrow("unexpected geometry type Point");
  });

  it("does not change its input", () => {
    const s = square(0);
    rewind(s);
    expect(s).toEqual(square(0));
  });
});

describe("buildTopology", () => {
  const topo = buildTopology(FC, readMatches(CSV));

  it("keeps the pinned settings", () => {
    expect(QUANTIZATION).toBe(1e5);
    expect(KEEP_QUANTILE).toBe(0.15);
  });

  it("writes exactly municipios, departamentos and lagos", () => {
    expect(Object.keys(topo.objects)).toEqual(["municipios", "departamentos", "lagos"]);
    expect(topo.transform).toBeDefined();
  });

  it("merges shapes into 2002 municipalities in code order, each with its department", () => {
    const munis = collection(topo, "municipios").geometries;
    expect(munis.map((g) => g.properties)).toEqual([
      { id: 101, dept: 1 },
      { id: 102, dept: 1 },
      { id: 1001, dept: 10 },
    ]);
    const areas = feature(topo, collection(topo, "municipios")).features.map((f) => geoArea(f));
    expect(areas[0]).toBeCloseTo(2 * (areas[1] ?? 0), 6);
    for (const a of areas) expect(a).toBeLessThan(0.001);
  });

  it("merges departments with only an id, and keeps the lake on its own", () => {
    expect(collection(topo, "departamentos").geometries.map((g) => g.properties)).toEqual([{ id: 1 }, { id: 10 }]);
    const lakes = collection(topo, "lagos").geometries;
    expect(lakes).toHaveLength(1);
    expect(lakes[0]?.properties).toEqual({});
    const dep1 = feature(topo, collection(topo, "departamentos")).features[0];
    expect(dep1 ? geoArea(dep1) : 0).toBeCloseTo(3 * geoArea(rewind(square(0))), 6);
  });

  it("throws when a shape has no match or a match has no shape", () => {
    const extra = { ...FC, features: [...FC.features, shape("Z", 9)] };
    expect(() => buildTopology(extra, readMatches(CSV))).toThrow("shape Z has no match");
    const fewer = { ...FC, features: FC.features.filter((f) => f.properties?.["shapeID"] !== "L") };
    expect(() => buildTopology(fewer, readMatches(CSV))).toThrow("match L has no shape");
  });
});

describe("mergeBy", () => {
  it("skips shapes without the key", () => {
    const topo = buildTopology(FC, readMatches(CSV));
    expect(mergeBy(topo, [], "dept")).toEqual([]);
  });
});
