// What map steps 3 and 4 add to the stage (M9, docs/ui-plan.md "Scroll map"): the names of the departments with the
// highest shares, then one bar per year of leaving. Every number is read from the site data.
import type { GeoProjection } from "d3-geo";
import { boardRows, formatRate } from "../board/DepartureBoard";
import type { Board, Years } from "../data/types";
import { centres, heights, type MapShapes, RAIL_X, railY, VIEW_WIDTH } from "./geometry";

export const NAMES_STEP = 3;
export const BARS_STEP = 4;
// The step's text names three departments; the map names the same three.
export const NAMED = 3;
// The longest bar, in stage units; it ends where the lines do, on the rail.
export const MAX_BAR = 150;
export const BAR_HEIGHT = 26;

const N = new Intl.NumberFormat("en");
const LINE = 20;
const TWO_LINES = 2.4 * LINE;
// Half the width of one letter at the names' largest size (22.5 units), so a name's box is never taken as too small.
const HALF_LETTER = 6.8;
// A shape lower than this would be hidden by its own name, which then stands in the sea, tied to it by a line.
const ROOM = 5 * LINE;
// Free water off the Pacific coast, west first, in stage units: the middle of a name's first line.
const SEA: readonly [number, number][] = [
  [52, 590],
  [440, 590],
  [540, 590],
];

export interface Nameplate {
  id: number;
  name: string;
  rate: string;
  x: number;
  y: number;
  /** Where the line to a name in the sea ends: its department's centre; null for a name on its department. */
  leader: [number, number] | null;
}

/** Moves a name sideways until its box covers no other department's centre. */
function clearOf(x: number, y: number, half: number, others: [number, number][]): number {
  const level = others.filter(([, cy]) => cy > y - LINE && cy < y + 2 * LINE);
  return level.reduce((at, [cx]) => {
    if (Math.abs(cx - at) >= half + 4) return at;
    return cx > at ? cx - half - 4 : cx + half + 4;
  }, x);
}

/** The named departments on their own land, or in the sea with a line when the department is smaller than its name. */
export function nameplates(board: Board, shapes: MapShapes, projection: GeoProjection): Nameplate[] {
  const centre = centres(shapes, projection);
  const extent = heights(shapes, projection);
  const placed: Nameplate[] = [];
  let berth = 0;
  for (const d of boardRows(board).slice(0, NAMED)) {
    const at = centre.get(d.id);
    const height = extent.get(d.id);
    if (!at || height === undefined) continue;
    const plate = { id: d.id, name: d.nombre, rate: formatRate(d.porcentaje) };
    const sea = height < ROOM ? SEA[berth] : undefined;
    if (sea) {
      berth += 1;
      placed.push({ ...plate, x: sea[0], y: sea[1], leader: at });
      continue;
    }
    const others = [...centre].filter(([id]) => id !== d.id).map(([, c]) => c);
    const half = HALF_LETTER * d.nombre.length;
    // Down past any name already there whose box this one would meet.
    const above = placed.filter((q) => Math.abs(q.x - at[0]) < half + HALF_LETTER * q.name.length && Math.abs(q.y - at[1]) < TWO_LINES);
    const y = Math.max(at[1], ...above.map((q) => q.y + TWO_LINES));
    placed.push({ ...plate, x: clearOf(at[0], y, half, others), y, leader: null });
  }
  return placed;
}

/** The names and shares of the leading departments, over the lines; on phones the step's text carries them. */
export function Names({ plates }: { plates: Nameplate[] }) {
  return (
    <g className="map-names" aria-hidden="true">
      {plates.map(({ id, name, rate, x, y, leader }) => (
        <g key={id}>
          {leader
            ? ["map-leader-edge", "map-leader"].map((c) => (
                <path key={c} className={c} d={`M${x},${y - LINE}L${leader[0].toFixed(1)},${leader[1].toFixed(1)}`} />
              ))
            : null}
          <text className={leader ? "map-name map-name-sea" : "map-name"} data-name={id} x={x} y={y} textAnchor="middle">
            <tspan x={x}>{name}</tspan>
            <tspan x={x} dy="1.15em">
              {rate}
            </tspan>
          </text>
        </g>
      ))}
    </g>
  );
}

/** A bar's length for a count: linear from zero, so twice the people is twice the bar; none for a hidden count. */
export function barLength(count: number | null | undefined, max: number): number {
  return count === null || count === undefined || max <= 0 ? 0 : (MAX_BAR * count) / max;
}

/** One bar per year on the rail, with its count; the undeclared year is an outline, since it is not a year. */
export function YearBars({ years }: { years: Years }) {
  const max = Math.max(0, ...years.nacional.map((v) => v ?? 0));
  const n = years.anios.length;
  return (
    <g className="map-bars" aria-hidden="true">
      {years.anios.map((a, i) => {
        const count = years.nacional[i];
        const length = barLength(count, max);
        const y = railY(i, n);
        return (
          <g key={a}>
            {length > 0 ? (
              <rect
                className={a === "no_declarado" ? "map-bar map-bar-undeclared" : "map-bar"}
                data-anio={a}
                x={RAIL_X - length}
                y={y - BAR_HEIGHT / 2}
                width={length}
                height={BAR_HEIGHT}
              />
            ) : null}
            <text className="map-bar-count" x={VIEW_WIDTH} y={y} textAnchor="end" dominantBaseline="middle">
              {count === null || count === undefined ? "Hidden" : N.format(count)}
            </text>
          </g>
        );
      })}
    </g>
  );
}
