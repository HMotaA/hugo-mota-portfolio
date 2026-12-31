// The lines must not change what the key says of a fill (2026-12-30): with every line's ink added up, 7 of the 22
// departments looked for 36% to 70% of their area like a darker band. This reads the drawn stage, works out how much ink
// lies on each point of land, and names the band of the key whose colour (OKLab) is nearest to the result.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cleanup, render } from "@testing-library/react";
import { geoContains, geoPath } from "d3-geo";
import { afterEach, expect, it } from "vitest";
import type { Board, Years } from "../src/data/types";
import { parseTopology, projectionFor } from "../src/map/geometry";
import { MapStage } from "../src/map/MapStage";
import { tokens } from "../src/tokens";

afterEach(cleanup);

const GRID = 4;
const read = (p: string): unknown => JSON.parse(readFileSync(resolve(process.cwd(), p), "utf8"));
const shapes = parseTopology(read("public/geo/muni2002.topo.json"));
const board = read("public/data/tablero.json") as Board;
const years = read("public/data/anios.json") as Years;

const rgb = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const INK = rgb(tokens.light.ink);
const BANDS = ([1, 2, 3, 4, 5] as const).map((b) => rgb(tokens.light[`data-seq-${b}`]));

function oklab(c: number[]): number[] {
  const [r = 0, g = 0, b = 0] = c.map((v) => (v / 255 <= 0.04045 ? v / 255 / 12.92 : ((v / 255 + 0.055) / 1.055) ** 2.4));
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  return [
    0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s,
    1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s,
    0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s,
  ];
}
const apart = (a: number[], b: number[]) => Math.hypot(...oklab(a).map((v, i) => v - (oklab(b)[i] ?? 0)));

/** The band whose key colour is nearest to `band`'s fill under a share of ink. */
function looksLike(band: number, ink: number): number {
  const seen = (BANDS[band - 1] ?? []).map((v, i) => v * (1 - ink) + (INK[i] ?? 0) * ink);
  const far = BANDS.map((b) => apart(b, seen));
  return far.indexOf(Math.min(...far)) + 1;
}

/** Whether a drawn line covers a point: its x only grows along it, so the place on it over x is found by halving. */
function covers(line: Element): (x: number, y: number) => boolean {
  const p = (line.getAttribute("d") ?? "").match(/[\d.-]+/g)?.map(Number) ?? [];
  const [x0 = 0, y0 = 0, xm = 0, , , , x1 = 0, y1 = 0] = p;
  const half = Math.max(Number(line.getAttribute("stroke-width")) / 2, 0.3);
  const xAt = (u: number) => (1 - u) ** 3 * x0 + 3 * (1 - u) * u * xm + u ** 3 * x1;
  return (x, y) => {
    if (x < x0) return Math.hypot(x - x0, y - y0) <= half;
    let [lo, hi] = [0, 1];
    for (let k = 0; k < 20; k++) {
      const u = (lo + hi) / 2;
      if (xAt(u) < x) lo = u;
      else hi = u;
    }
    const yAt = (1 - lo) ** 2 * (1 + 2 * lo) * y0 + lo ** 2 * (3 - 2 * lo) * y1;
    const slope = (6 * lo * (1 - lo) * (y1 - y0)) / (3 * ((1 - lo) ** 2 + lo ** 2) * (xm - x0) || 1);
    return Math.abs(y - yAt) <= half * Math.hypot(1, slope);
  };
}

interface Layer {
  lines: ((x: number, y: number) => boolean)[];
  ink: number;
  /** True when lines that cross count once: the opacity is the group's, not each stroke's. */
  once: boolean;
  /** The one department it is cut to, or null for all. */
  only: number | null;
}

/** Every group of lines painted after the fills, as drawn. */
function layersOverFills(svg: Element): Layer[] {
  const fills = svg.querySelector(".map-departments");
  if (!fills) throw new Error("no fills");
  return [...svg.querySelectorAll("g[opacity], g[stroke-opacity]")]
    .filter((g) => fills.compareDocumentPosition(g) & Node.DOCUMENT_POSITION_FOLLOWING)
    .map((g) => {
      const href = g.querySelector("use")?.getAttribute("href");
      const from = href ? svg.querySelector(href) : g;
      return {
        lines: [...(from?.querySelectorAll("path.map-flight") ?? [])].map(covers),
        ink: Number(g.getAttribute("opacity") ?? g.getAttribute("stroke-opacity")),
        once: g.hasAttribute("opacity"),
        only: Number(/map-land-(\d+)/.exec(g.getAttribute("clip-path") ?? "")?.[1] ?? 0) || null,
      };
    });
}

it("leaves each department looking like its own band of the key, but for the start of its own lines", () => {
  const { container } = render(<MapStage shapes={shapes} board={board} years={years} step={2} />);
  const layers = layersOverFills(container);
  expect(layers.flatMap((l) => l.lines).length).toBeGreaterThan(200);
  const projection = projectionFor(shapes);
  const bands = new Map(board.departamentos.map((d) => [d.id, d.banda]));
  const wrong: number[] = [];
  let [points, off] = [0, 0];
  for (const f of shapes.departamentos.features) {
    const id = f.properties.id;
    const band = bands.get(id) ?? 0;
    const [[left, top], [right, bottom]] = geoPath(projection).bounds(f);
    let [here, bad] = [0, 0];
    for (let x = left; x < right; x += GRID) {
      for (let y = top; y < bottom; y += GRID) {
        const place = projection.invert?.([x, y]);
        if (!place || !geoContains(f, place)) continue;
        let clear = 1;
        for (const l of layers) {
          if (l.only !== null && l.only !== id) continue;
          const n = l.lines.filter((on) => on(x, y)).length;
          clear *= (1 - l.ink) ** (l.once ? Math.min(n, 1) : n);
        }
        here += 1;
        if (looksLike(band, 1 - clear) !== band) bad += 1;
      }
    }
    wrong.push(bad / here);
    points += here;
    off += bad;
  }
  expect(wrong).toHaveLength(22);
  expect(Math.max(...wrong)).toBeLessThan(0.1);
  expect(off / points).toBeLessThan(0.03);
  // Not empty: the lines still leave each department in dark ink.
  expect(off).toBeGreaterThan(0);
}, 30_000);
