// The scroll map's legend (M8, B-082): the five fill bands with their unit and base, and the lines from step 2.
import type { Board } from "../data/types";
import { bandFill } from "./geometry";

const P2 = new Intl.NumberFormat("en", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const P0 = new Intl.NumberFormat("en", { maximumFractionDigits: 1 });

/** Labels for the bands cut at `cortes`: under the first, each "x% to under y%", then "z% or more". */
export function bandLabels(cortes: number[]): string[] {
  const f = (v: number) => `${P0.format(v)}%`;
  const first = cortes[0];
  const last = cortes.at(-1);
  if (first === undefined || last === undefined) return [];
  return [
    `Under ${f(first)}`,
    ...cortes.slice(1).map((c, i) => `${f(cortes[i] ?? 0)} to under ${f(c)}`),
    `${f(last)} or more`,
  ];
}

interface Props {
  board: Board;
  step: number;
}

export function MapLegend({ board, step }: Props) {
  return (
    <div className="map-legend">
      <p className="map-legend-title">Households with someone abroad in 2018 (%), published municipalities</p>
      <ol className="map-legend-bands">
        {bandLabels(board.cortes).map((label, i) => (
          <li key={label}>
            <span className="map-legend-swatch" style={{ background: bandFill(i + 1) }} aria-hidden="true" />
            {label}
          </li>
        ))}
      </ol>
      <p className="map-legend-national">National: {P2.format(board.nacional.porcentaje)}%</p>
      {step >= 2 ? (
        <p className="map-legend-lines">
          Lines: people still abroad in 2018, by year of leaving; width by count. 2018* covers part of the year. No
          year: the year was not declared.
        </p>
      ) : null}
    </div>
  );
}
