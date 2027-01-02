// The scroll map's step text (M8, B-082; step 5 B-090), built from the site data so no number is typed.
import { boardRows } from "../board/DepartureBoard";
import type { Board, Gap, Years } from "../data/types";

export interface MapStep {
  n: number;
  heading: string;
  text: string;
  /** A second, short paragraph: a limit that needs a full sentence. */
  note?: string;
}

const P2 = new Intl.NumberFormat("en", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const P1 = new Intl.NumberFormat("en", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const N = new Intl.NumberFormat("en");
const LATE_FROM = 2013;
// What the README says of the gap map (finding 3); the step and the table both carry it.
export const GAP_CAVEAT =
  "Chance alone would mark about as many, and the model is not exact enough to tell if any are real. " +
  "The places with less in Alta Verapaz count as one department-wide difference, not several.";

/** Year label and count for each shown national year, the undeclared bin left out. */
function declared(years: Years): [string, number][] {
  return years.anios.flatMap((a, i) => {
    const v = years.nacional[i];
    return a !== "no_declarado" && v !== null && v !== undefined ? [[a, v] as [string, number]] : [];
  });
}

/** The scroll map's steps, each a heading and one paragraph from the data; the fifth only with gap data. */
export function mapSteps(board: Board, years: Years, gap: Gap | null = null): MapStep[] {
  const [a, b, c] = boardRows(board);
  const pct = (p: number) => `${P2.format(p)}%`;
  const dec = declared(years);
  const total = dec.reduce((s, [, v]) => s + v, 0);
  const late = dec.filter(([y]) => Number(y) >= LATE_FROM).reduce((s, [, v]) => s + v, 0);
  const peak = dec.reduce((m, x) => (x[1] > m[1] ? x : m), ["", -1] as [string, number]);
  const nd = years.nacional[years.anios.indexOf("no_declarado")] ?? null;
  const ndText = nd === null ? "" : ` Another ${N.format(nd)} have no declared year; some may have left before 2008.`;
  const steps: MapStep[] = [
    {
      n: 1,
      heading: "Where",
      text: `${a?.nombre ?? ""} is highest: ${pct(a?.porcentaje ?? 0)} of its households listed someone who left in 2008 to 2018 and was still abroad in 2018, against ${pct(board.nacional.porcentaje)} in all published municipalities. The shade is each department's share of households, from published municipalities only.`,
    },
    {
      n: 2,
      heading: "When they left",
      text: `Lines join departments to the years people left, weighted by people. Households listed ${N.format(total)} people who left in ${dec[0]?.[0] ?? ""} to 2018; ${P1.format((100 * late) / (total || 1))}% of them left in ${LATE_FROM} to 2018. People who came back are not counted. Destinations were not recorded.`,
    },
    {
      n: 3,
      heading: "The highest shares",
      text: `${a?.nombre ?? ""} ${pct(a?.porcentaje ?? 0)}, ${b?.nombre ?? ""} ${pct(b?.porcentaje ?? 0)} and ${c?.nombre ?? ""} ${pct(c?.porcentaje ?? 0)} of households listed someone who left in 2008 to 2018 and was still abroad in 2018.`,
    },
    {
      n: 4,
      heading: "Year by year",
      text: `The largest year of leaving is ${peak[0]}: ${N.format(peak[1])} people who were still abroad in 2018. Dates pile up on 2008, perhaps from answers of “ten years ago”; 2018 covers part of the year.${ndText}`,
    },
  ];
  if (gap === null) return steps;
  const k = gap.conteos;
  const test = gap.municipios.filter((m) => m.prueba).length;
  return [
    ...steps,
    {
      n: 5,
      heading: "More or less than predicted",
      text: `These are places to look at, not findings. The model marks places with more or less emigration than their 2002 conditions suggest: ${N.format(k.more)} municipalities more, ${N.format(k.less)} less and ${N.format(k.none)} no clear gap (${gap.nivel}% level). ${GAP_CAVEAT} ${N.format(k.hidden)} are hatched: too few to publish.`,
      note: `${N.format(test)} of the ${N.format(gap.municipios.length)} municipalities of 2002 are in the 4 departments set aside to check the models. The study had already looked at them once, so on this map they are not a fresh test of the model.`,
    },
  ];
}
