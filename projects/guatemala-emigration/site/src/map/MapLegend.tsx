// The scroll map's legend (M8, B-082; gap map B-090): the fill bands with their unit and base, the lines from step 2,
// and from step 5 the gap classes with their counts.
import type { Board, Gap } from "../data/types";
import { bandFill } from "./geometry";
import { GAP_FILL, GAP_STEP, HATCH } from "./MapStage";
import { BARS_STEP } from "./StepMarks";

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
  gap?: Gap | null;
}

/** The gap legend's four items: label, fill and count, in reading order. */
export function gapItems(gap: Gap): { label: string; fill: string; count: number }[] {
  return [
    { label: "More than predicted", fill: GAP_FILL.more, count: gap.conteos.more },
    { label: "Less than predicted", fill: GAP_FILL.less, count: gap.conteos.less },
    { label: "No clear gap", fill: GAP_FILL.none, count: gap.conteos.none },
    { label: "Too few to publish", fill: HATCH, count: gap.conteos.hidden },
  ];
}

export function MapLegend({ board, step, gap = null }: Props) {
  if (step >= GAP_STEP && gap !== null) {
    return (
      <div className="map-legend">
        <p className="map-legend-title">
          Municipalities, 2008–2018 emigration against the 2002 prediction ({gap.nivel}% level)
        </p>
        <ul className="map-legend-gap">
          {gapItems(gap).map((it) => (
            <li key={it.label}>
              <svg className="map-legend-swatch" viewBox="0 0 12 12" aria-hidden="true">
                <rect width={12} height={12} fill={it.fill} stroke="var(--ink-muted)" strokeWidth={0.5} />
              </svg>
              {it.label}: {it.count}
            </li>
          ))}
        </ul>
      </div>
    );
  }
  return (
    <div className="map-legend">
      <p className="map-legend-title">Households with someone who left, 2008 to 2018 (%), published municipalities</p>
      <ol className="map-legend-bands">
        {bandLabels(board.cortes).map((label, i) => (
          <li key={label}>
            <span className="map-legend-swatch" style={{ background: bandFill(i + 1) }} aria-hidden="true" />
            {label}
          </li>
        ))}
      </ol>
      <p className="map-legend-national">All published municipalities: {P2.format(board.nacional.porcentaje)}%</p>
      {step >= 2 ? (
        <p className="map-legend-lines">
          Lines: people whom households listed as having left in 2008 to 2018 and still being abroad, by year of leaving; width by count. 2018* covers
          part of the year. No year: the year was not declared.
          {step === BARS_STEP ? " Bars: each year's total." : ""}
        </p>
      ) : null}
    </div>
  );
}
