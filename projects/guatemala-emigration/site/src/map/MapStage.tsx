// The scroll map's SVG stage (M8, B-081): departments filled by band from step 1, lines to the year rail from step 2,
// the leading departments named at step 3 and a bar per year at step 4 (M9).
import { memo, useMemo } from "react";
import type { GeoProjection } from "d3-geo";
import type { Board, Gap, GapClass, Years } from "../data/types";
import {
  bandFill,
  centres,
  flightPath,
  lineWidth,
  type MapShapes,
  pathOf,
  projectionFor,
  RAIL_X,
  railY,
  VIEW_HEIGHT,
  VIEW_WIDTH,
} from "./geometry";
import { BARS_STEP, Names, nameplates, NAMES_STEP, YearBars } from "./StepMarks";

export const GAP_STEP = 5;
// Teal carries dots of the page colour: without colour the two marked classes would look alike (DESIGN.md).
export const GAP_FILL: Record<GapClass, string> = {
  more: "var(--data-div-3)",
  less: "url(#map-dots)",
  none: "var(--surface-3)",
};
export const HATCH = "url(#map-hatch)";
// The ink of a line. Over the sea, lines that cross add up. Over the land they are one layer of this ink however many
// cross, because more than 0.15 of it would move the palest fill to the next band of the key; only over the department
// they leave do its own lines add up again, so that its start shows (tests/map-ink.test.tsx).
export const LINE_INK = 0.15;

/** The rail label for a year key: the partial last year gets a star, the undeclared bin "No year" (legend explains). */
export function railLabel(anio: string, last: string): string {
  if (anio === "no_declarado") return "No year";
  return anio === last ? `${anio}*` : anio;
}

/** The stage's accessible title for a step. */
export function stageTitle(step: number): string {
  const fill = "Share of households with someone who left in 2008 to 2018 and was still abroad, by department";
  if (step >= GAP_STEP) return "Municipalities with more or less emigration than their 2002 conditions predicted";
  const lines = step >= 2 ? `${fill}, and emigrants by year of leaving` : fill;
  if (step === NAMES_STEP) return `${lines}; the three highest shares are named`;
  return step === BARS_STEP ? `${lines}, with a bar for each year's total` : lines;
}

interface Props {
  shapes: MapShapes;
  board: Board;
  years: Years;
  step: number;
  gap?: Gap | null;
  /** The department the reader points at, outlined; see MapExplorer. */
  picked?: number | null;
}

/** The gap map's municipalities; drawn again only when the data changes, not when the reader points at a department. */
const Municipalities = memo(function Municipalities({ shapes, projection, gap }: { shapes: MapShapes; projection: GeoProjection; gap: Gap }) {
  const gapClass = new Map(gap.municipios.map((m) => [m.id, m.clase]));
  return (
    <g className="map-municipalities">
      {shapes.municipios.features.map((f) => {
        const c = gapClass.get(f.properties.id);
        return (
          <path
            key={f.properties.id}
            className="map-municipality"
            data-muni={f.properties.id}
            data-clase={c ?? "hidden"}
            d={pathOf(f, projection)}
            fill={c ? GAP_FILL[c] : HATCH}
            stroke="var(--surface)"
            strokeWidth={0.5}
          />
        );
      })}
    </g>
  );
});

/** One line per shown, non-zero cell, grouped by department; all have one ink, so their order does not show. */
const Flights = memo(function Flights({ years, centre }: { years: Years; centre: Map<number, [number, number]> }) {
  const max = Math.max(0, ...years.departamentos.flatMap((d) => d.conteos.map((c) => c ?? 0)));
  return (
    <g id="map-lines">
      {years.departamentos.map((d) => {
        const from = centre.get(d.id);
        return (
          <g key={d.id} id={`map-lines-${d.id}`}>
            {d.conteos.map((count, i) =>
              from && count ? (
                <path
                  key={i}
                  className="map-flight"
                  data-dept={d.id}
                  data-anio={years.anios[i]}
                  d={flightPath(from, railY(i, years.anios.length))}
                  strokeWidth={lineWidth(count, max)}
                />
              ) : null,
            )}
          </g>
        );
      })}
    </g>
  );
});

/** The same lines over the fills: one layer for all, then each department's own lines on its own land. */
const FlightsOverLand = memo(function FlightsOverLand({ land }: { land: { id: number; d: string }[] }) {
  return (
    <g className="map-flights-land" aria-hidden="true" fill="none" stroke="var(--ink)" strokeLinecap="round">
      <clipPath id="map-land">
        {land.map((f) => (
          <path key={f.id} d={f.d} />
        ))}
      </clipPath>
      <g opacity={LINE_INK} clipPath="url(#map-land)">
        <use href="#map-lines" />
      </g>
      {land.map((f) => (
        <g key={f.id} strokeOpacity={LINE_INK} clipPath={`url(#map-land-${f.id})`}>
          <clipPath id={`map-land-${f.id}`}>
            <path d={f.d} />
          </clipPath>
          <use href={`#map-lines-${f.id}`} />
        </g>
      ))}
    </g>
  );
});

export function MapStage({ shapes, board, years, step, gap = null, picked = null }: Props) {
  const projection = useMemo(() => projectionFor(shapes), [shapes]);
  const centre = useMemo(() => centres(shapes, projection), [shapes, projection]);
  const land = useMemo(
    () => shapes.departamentos.features.map((f) => ({ id: f.properties.id, d: pathOf(f, projection) })),
    [shapes, projection],
  );
  const lakes = useMemo(() => shapes.lagos.features.map((f) => pathOf(f, projection)), [shapes, projection]);
  const rows = new Map(board.departamentos.map((d) => [d.id, d]));
  const n = years.anios.length;
  const plates = useMemo(
    () => (step === NAMES_STEP ? nameplates(board, shapes, projection) : []),
    [step, board, shapes, projection],
  );
  const named = new Set(plates.map((p) => p.id));
  const pickedShape = land.find((f) => f.id === picked);
  const showGap = step >= GAP_STEP && gap !== null;
  const showLines = step >= 2 && !showGap;
  const last = years.anios.filter((a) => a !== "no_declarado").at(-1) ?? "";
  // The lakes: first where there are lines, which cross them, and over the fills elsewhere.
  const water = (
    <g className="map-lakes">
      {lakes.map((d, i) => (
        <path key={i} d={d} fill="var(--surface)" />
      ))}
    </g>
  );
  return (
    <svg className="map-stage" viewBox={`0 0 ${VIEW_WIDTH} ${VIEW_HEIGHT}`} role="img" aria-labelledby="map-title">
      <title id="map-title">{stageTitle(step)}</title>
      <defs>
        {/* Coarse enough to read as lines on a phone, where eight units are about 3 px. */}
        <pattern id="map-hatch" width={8} height={8} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width={8} height={8} fill="var(--surface)" />
          <line x1={4} y1={0} x2={4} y2={8} stroke="var(--ink)" strokeWidth={2.5} />
        </pattern>
        <pattern id="map-dots" width={9} height={9} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width={9} height={9} fill="var(--data-div-1)" />
          <circle cx={4.5} cy={4.5} r={2} fill="var(--surface)" />
        </pattern>
      </defs>
      {showGap ? <Municipalities shapes={shapes} projection={projection} gap={gap} /> : null}
      {showLines ? water : null}
      {showLines ? (
        <g className="map-flights" aria-hidden="true" fill="none" stroke="var(--ink)" strokeOpacity={LINE_INK} strokeLinecap="round">
          <Flights years={years} centre={centre} />
        </g>
      ) : null}
      <g className="map-departments">
        {land.map((f) => {
          const row = rows.get(f.id);
          return (
            <path
              key={f.id}
              className="map-department"
              data-dept={f.id}
              d={f.d}
              fill={showGap ? "none" : step >= 1 && row ? bandFill(row.banda) : "var(--surface-3)"}
              stroke={showGap ? "var(--ink)" : "var(--surface)"}
              strokeWidth={showGap ? 1.5 : 1}
            />
          );
        })}
      </g>
      {showLines ? null : water}
      {showLines ? <FlightsOverLand land={land} /> : null}
      {plates.length > 0 ? (
        <g className="map-named" aria-hidden="true" fill="none" stroke="var(--surface)" strokeWidth={4}>
          {land
            .filter((f) => named.has(f.id))
            .map((f) => (
              <path key={f.id} d={f.d} />
            ))}
        </g>
      ) : null}
      {step === BARS_STEP ? <YearBars years={years} /> : null}
      {showLines ? (
        <g className="map-rail" fill="var(--ink)" fontSize={20} fontFamily="var(--font-data-family)">
          {years.anios.map((a, i) => (
            <text key={a} className="map-rail-label" x={RAIL_X + 8} y={railY(i, n)} dominantBaseline="middle">
              {railLabel(a, last)}
            </text>
          ))}
        </g>
      ) : null}
      {plates.length > 0 ? <Names plates={plates} /> : null}
      {pickedShape ? (
        <path className="map-picked" d={pickedShape.d} fill="none" stroke="var(--accent)" strokeWidth={4} />
      ) : null}
    </svg>
  );
}
