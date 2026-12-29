// The scroll map's SVG stage (M8, B-081): departments filled by band from step 1, lines to the year rail from step 2,
// the leading departments named at step 3 and a bar per year at step 4 (M9).
import { useMemo } from "react";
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

export function MapStage({ shapes, board, years, step, gap = null, picked = null }: Props) {
  const projection = useMemo(() => projectionFor(shapes), [shapes]);
  const centre = useMemo(() => centres(shapes, projection), [shapes, projection]);
  const rows = new Map(board.departamentos.map((d) => [d.id, d]));
  const max = Math.max(0, ...years.departamentos.flatMap((d) => d.conteos.map((c) => c ?? 0)));
  const n = years.anios.length;
  const plates = step === NAMES_STEP ? nameplates(board, shapes, projection) : [];
  const named = new Set(plates.map((p) => p.id));
  const pickedShape = shapes.departamentos.features.find((f) => f.properties.id === picked);
  const showGap = step >= GAP_STEP && gap !== null;
  const gapClass = new Map(gap?.municipios.map((m) => [m.id, m.clase]) ?? []);
  const last = years.anios.filter((a) => a !== "no_declarado").at(-1) ?? "";
  // One line per shown, non-zero cell, thin first so the thick lines draw on top.
  const flights = years.departamentos
    .flatMap((d) => {
      const from = centre.get(d.id);
      return from ? d.conteos.flatMap((c, i) => (c ? [{ dept: d.id, i, count: c, from }] : [])) : [];
    })
    .sort((a, b) => a.count - b.count);
  return (
    <svg className="map-stage" viewBox={`0 0 ${VIEW_WIDTH} ${VIEW_HEIGHT}`} role="img" aria-labelledby="map-title">
      <title id="map-title">{stageTitle(step)}</title>
      <defs>
        <pattern id="map-hatch" width={6} height={6} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width={6} height={6} fill="var(--surface)" />
          <line x1={0} y1={0} x2={0} y2={6} stroke="var(--ink-muted)" strokeWidth={2} />
        </pattern>
        <pattern id="map-dots" width={9} height={9} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width={9} height={9} fill="var(--data-div-1)" />
          <circle cx={4.5} cy={4.5} r={2} fill="var(--surface)" />
        </pattern>
      </defs>
      {showGap ? (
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
      ) : null}
      <g className="map-departments">
        {shapes.departamentos.features.map((f) => {
          const row = rows.get(f.properties.id);
          return (
            <path
              key={f.properties.id}
              className="map-department"
              data-dept={f.properties.id}
              d={pathOf(f, projection)}
              fill={showGap ? "none" : step >= 1 && row ? bandFill(row.banda) : "var(--surface-3)"}
              stroke={showGap ? "var(--ink)" : "var(--surface)"}
              strokeWidth={showGap ? 1.5 : 1}
            />
          );
        })}
      </g>
      <g className="map-lakes">
        {shapes.lagos.features.map((f, i) => (
          <path key={i} d={pathOf(f, projection)} fill="var(--surface)" />
        ))}
      </g>
      {step >= 2 && !showGap ? (
        <g className="map-flights" aria-hidden="true" fill="none" stroke="var(--ink)" strokeOpacity={0.15} strokeLinecap="round">
          {flights.map((f) => (
            <path
              key={`${f.dept}-${f.i}`}
              className="map-flight"
              data-dept={f.dept}
              data-anio={years.anios[f.i]}
              d={flightPath(f.from, railY(f.i, n))}
              strokeWidth={lineWidth(f.count, max)}
            />
          ))}
        </g>
      ) : null}
      {plates.length > 0 ? (
        <g className="map-named" aria-hidden="true" fill="none" stroke="var(--surface)" strokeWidth={4}>
          {shapes.departamentos.features
            .filter((f) => named.has(f.properties.id))
            .map((f) => (
              <path key={f.properties.id} d={pathOf(f, projection)} />
            ))}
        </g>
      ) : null}
      {step === BARS_STEP ? <YearBars years={years} /> : null}
      {step >= 2 && !showGap ? (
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
        <path className="map-picked" d={pathOf(pickedShape, projection)} fill="none" stroke="var(--accent)" strokeWidth={4} />
      ) : null}
    </svg>
  );
}
