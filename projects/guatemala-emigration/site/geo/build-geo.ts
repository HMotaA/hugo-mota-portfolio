/// <reference types="node" />
// Build the site's map geometry (T-802b): geoBoundaries' 342 municipal polygons, matched to 2002 municipalities in
// data/geo/poligonos_a_muni2002.csv, become one TopoJSON with municipios (331, 2002 boundaries), departamentos (22)
// and lagos (2). Run: node geo/build-geo.ts <boundaries.geojson> <matches.csv> <out.topo.json>
import { readFileSync, writeFileSync } from "node:fs";
import { mergeArcs, quantize } from "topojson-client";
import { topology } from "topojson-server";
import { presimplify, quantile, simplify } from "topojson-simplify";
import type { GeometryObject, MultiPolygon, Objects, Polygon, Topology } from "topojson-specification";

export const QUANTIZATION = 1e5;
export const KEEP_QUANTILE = 0.15;
export const N_ARGS = 3;

export interface Match {
  muni: number | null;
  dept: number | null;
  tipo: string;
}

type Ring = GeoJSON.Position[];
type Area = GeoJSON.Polygon | GeoJSON.MultiPolygon;
type Shape = Polygon<Match> | MultiPolygon<Match>;
const NO_MATCH: Match = { muni: null, dept: null, tipo: "" };

/** Return a shape's match properties (the empty match when it carries none). */
function propsOf(g: Shape): Match {
  return g.properties ?? NO_MATCH;
}

/** Return shape_id -> match from the match table; a blank code is null; a missing column or a repeated id throws. */
export function readMatches(csv: string): Map<string, Match> {
  const lines = csv.trim().split("\n");
  const head = (lines[0] ?? "").split(",");
  const col = (name: string): number => {
    const i = head.indexOf(name);
    if (i < 0) throw new Error(`missing column ${name}`);
    return i;
  };
  const [cId, cTipo, cMuni, cDept] = [col("shape_id"), col("tipo"), col("muni_2002"), col("departamento")];
  const num = (s: string | undefined): number | null => (s === undefined || s === "" ? null : Number(s));
  const out = new Map<string, Match>();
  for (const line of lines.slice(1)) {
    const f = line.split(",");
    const id = f[cId] ?? "";
    if (out.has(id)) throw new Error(`shape_id ${id} twice`);
    out.set(id, { muni: num(f[cMuni]), dept: num(f[cDept]), tipo: f[cTipo] ?? "" });
  }
  return out;
}

/** Reverse every ring: RFC 7946 winds exteriors anticlockwise, d3-geo draws them clockwise. */
export function rewind(geometry: GeoJSON.Geometry): Area {
  const flip = (r: Ring): Ring => [...r].reverse();
  if (geometry.type === "Polygon") return { type: "Polygon", coordinates: geometry.coordinates.map(flip) };
  if (geometry.type === "MultiPolygon") {
    return { type: "MultiPolygon", coordinates: geometry.coordinates.map((p) => p.map(flip)) };
  }
  throw new Error(`unexpected geometry type ${geometry.type}`);
}

/** Merge the shapes that share `key` into one MultiPolygon each, in ascending key order. */
export function mergeBy(topo: Topology<Objects>, shapes: Shape[], key: "muni" | "dept"): GeometryObject[] {
  const groups = new Map<number, Shape[]>();
  for (const g of shapes) {
    const k = propsOf(g)[key];
    if (typeof k !== "number") continue;
    groups.set(k, [...(groups.get(k) ?? []), g]);
  }
  return [...groups.keys()]
    .sort((a, b) => a - b)
    .map((k) => {
      const members = groups.get(k) ?? [];
      const merged = mergeArcs(topo, members);
      const props = key === "muni" ? { id: k, dept: members[0] ? propsOf(members[0]).dept : null } : { id: k };
      return { ...merged, properties: props };
    });
}

/** Return the site topology: municipios, departamentos and lagos, simplified and quantized. */
export function buildTopology(fc: GeoJSON.FeatureCollection, matches: Map<string, Match>): Topology<Objects> {
  const seen = new Set<string>();
  const features: GeoJSON.Feature[] = fc.features.map((f) => {
    const id = String(f.properties?.["shapeID"]);
    const m = matches.get(id);
    if (!m || f.geometry === null) throw new Error(`shape ${id} has no match`);
    seen.add(id);
    return { type: "Feature", geometry: rewind(f.geometry), properties: { ...m } };
  });
  for (const id of matches.keys()) if (!seen.has(id)) throw new Error(`match ${id} has no shape`);
  const raw = presimplify(topology({ shapes: { type: "FeatureCollection", features } }, QUANTIZATION));
  const topo = simplify(raw, quantile(raw, KEEP_QUANTILE));
  const shapesObj = topo.objects["shapes"];
  const shapes = (shapesObj?.type === "GeometryCollection" ? shapesObj.geometries : []) as Shape[];
  const land = shapes.filter((g) => propsOf(g).tipo !== "lago");
  const lakes = shapes.filter((g) => propsOf(g).tipo === "lago").map((g) => ({ ...g, properties: {} }));
  topo.objects = {
    municipios: { type: "GeometryCollection", geometries: mergeBy(topo, land, "muni") },
    departamentos: { type: "GeometryCollection", geometries: mergeBy(topo, land, "dept") },
    lagos: { type: "GeometryCollection", geometries: lakes },
  };
  return quantize(topo, QUANTIZATION);
}

/** Read the two inputs, write the topology and print one summary line; return the exit code. */
export function main(argv: string[]): number {
  if (argv.length !== N_ARGS) throw new Error("usage: build-geo.ts <boundaries.geojson> <matches.csv> <out.topo.json>");
  const [geoPath, csvPath, outPath] = argv as [string, string, string];
  const fc = JSON.parse(readFileSync(geoPath, "utf8")) as GeoJSON.FeatureCollection;
  const topo = buildTopology(fc, readMatches(readFileSync(csvPath, "utf8")));
  const text = JSON.stringify(topo);
  writeFileSync(outPath, text);
  const count = (k: string): number => {
    const o = topo.objects[k];
    return o?.type === "GeometryCollection" ? o.geometries.length : 0;
  };
  const summary = { municipios: count("municipios"), departamentos: count("departamentos"), lagos: count("lagos") };
  console.log(JSON.stringify({ ...summary, bytes: text.length }));
  return 0;
}

if (import.meta.main) process.exit(main(process.argv.slice(2)));
