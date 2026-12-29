// Types for the two build-time topojson packages, which ship none (T-802b). Only the calls the map build uses.
declare module "topojson-server" {
  import type { Objects, Topology } from "topojson-specification";
  export function topology(objects: Record<string, GeoJSON.GeoJSON>, quantization?: number): Topology<Objects>;
}

declare module "topojson-simplify" {
  import type { Objects, Topology } from "topojson-specification";
  export function presimplify(topology: Topology<Objects>): Topology<Objects>;
  export function quantile(topology: Topology<Objects>, p: number): number;
  export function simplify(topology: Topology<Objects>, minWeight?: number): Topology<Objects>;
}
