// The scroll map's figures as tables (M8, B-084; the year lines and the gap map's municipalities M9): everything the map
// draws, in text.
import { ScrollCaption, TableScroll } from "../data/TableScroll";
import type { Board, Gap, GapClass, Years } from "../data/types";
import { PROJECT } from "../limits/Limits";
import { gapItems } from "./MapLegend";
import { GAP_CAVEAT } from "./steps";

const N = new Intl.NumberFormat("en");
const P2 = new Intl.NumberFormat("en", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const MARKED: readonly { clase: GapClass; words: string }[] = [
  { clase: "more", words: "More than predicted" },
  { clase: "less", words: "Less than predicted" },
];

/** A year key as a heading: the undeclared bin in words. */
function yearWords(anio: string): string {
  return anio === "no_declarado" ? "Not declared" : anio;
}

/** A count as shown: a hidden one says so, and is never 0. */
function countWords(count: number | null | undefined): string {
  return count === null || count === undefined ? "Hidden" : N.format(count);
}

/** Department id to name. */
function departmentNames(board: Board): Map<number, string> {
  return new Map(board.departamentos.map((d) => [d.id, d.nombre]));
}

/** The map's lines: one row per department, one column per year of leaving. */
function YearsByDepartment({ board, years }: { board: Board; years: Years }) {
  const counts = new Map(years.departamentos.map((d) => [d.id, d.conteos]));
  return (
    <TableScroll labelledBy="map-table-lines">
      <table className="map-table-wide">
        <ScrollCaption id="map-table-lines">
          The lines on the map: people listed as having left in 2008 to 2018 and still abroad, by department and
          year, then those with no declared year; 2018 covers part of the year
        </ScrollCaption>
        <thead>
          <tr>
            <th scope="col">Department</th>
            {years.anios.map((a) => (
              <th scope="col" key={a}>
                {yearWords(a)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {board.departamentos.map((d) => (
            <tr key={d.id}>
              <th scope="row">{d.nombre}</th>
              {years.anios.map((a, i) => (
                <td key={a}>{countWords(counts.get(d.id)?.[i])}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </TableScroll>
  );
}

/** The municipalities the gap map colours, by name: only those it shows as more or less, never a hidden one. */
function GapMunicipalities({ board, gap }: { board: Board; gap: Gap }) {
  const departments = departmentNames(board);
  const rows = MARKED.flatMap(({ clase, words }) =>
    gap.municipios.filter((m) => m.clase === clase).map((m) => ({ ...m, words })),
  );
  return (
    <TableScroll labelledBy="map-table-municipalities">
      <table className="map-table-words">
        <ScrollCaption id="map-table-municipalities">
          Municipalities with more or less emigration than their 2002 conditions predicted ({gap.nivel}% level)
        </ScrollCaption>
        <thead>
          <tr>
            <th scope="col">Municipality</th>
            <th scope="col">Department</th>
            <th scope="col">Gap</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((m) => (
            <tr key={m.id}>
              <th scope="row">{m.nombre}</th>
              <td>
                {departments.get(Math.floor(m.id / 100))}
                {m.prueba ? " (test department)" : ""}
              </td>
              <td>{m.words}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </TableScroll>
  );
}

/** The map's figures as text, one table per thing it draws. */
export function FigureTables({ board, years, gap }: { board: Board; years: Years; gap: Gap }) {
  const tested = gap.municipios.filter((m) => m.prueba).length;
  return (
    <div className="map-tables">
      <TableScroll labelledBy="map-table-departments">
        <table>
          <ScrollCaption id="map-table-departments">
            Households with someone who left in 2008 to 2018 and was still abroad, by department (published
            municipalities)
          </ScrollCaption>
          <thead>
            <tr>
              <th scope="col">Department</th>
              <th scope="col">Share of households (%)</th>
              <th scope="col">Households with someone who left</th>
            </tr>
          </thead>
          <tbody>
            {board.departamentos.map((d) => (
              <tr key={d.id}>
                <th scope="row">{d.nombre}</th>
                <td>{P2.format(d.porcentaje)}</td>
                <td>{N.format(d.hogares_emigrante)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </TableScroll>
      <TableScroll labelledBy="map-table-years">
        <table>
          <ScrollCaption id="map-table-years">
            People listed as having left in 2008 to 2018 and still abroad, by year of leaving (all departments), then those whose
            year was not declared
          </ScrollCaption>
          <thead>
            <tr>
              <th scope="col">Year of leaving</th>
              <th scope="col">People</th>
            </tr>
          </thead>
          <tbody>
            {years.anios.map((a, i) => (
              <tr key={a}>
                <th scope="row">{yearWords(a)}</th>
                <td>{countWords(years.nacional[i])}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </TableScroll>
      <YearsByDepartment board={board} years={years} />
      <TableScroll labelledBy="map-table-gap">
        <table>
          <ScrollCaption id="map-table-gap">
            Municipalities by 2008–2018 emigration against the 2002 prediction ({gap.nivel}% level)
          </ScrollCaption>
          <thead>
            <tr>
              <th scope="col">Gap</th>
              <th scope="col">Municipalities</th>
            </tr>
          </thead>
          <tbody>
            {gapItems(gap).map((it) => (
              <tr key={it.label}>
                <th scope="row">{it.label}</th>
                <td>{N.format(it.count)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </TableScroll>
      <GapMunicipalities board={board} gap={gap} />
      <p className="map-table-note">
        {`At the ${gap.nivel}% level, a gap's ${gap.nivel}% interval leaves out zero. The marked places are places to look at, not findings. ${GAP_CAVEAT} The ${N.format(tested)} municipalities of the four test departments were opened earlier in the study, so they are not a fresh test. Computed after the comparison of models. The model missed its calibration limits: a slope of 1 matches what was observed, and its slope is 0.70 (limits 0.8 to 1.2). That stays the answer; with the map's neighbours drawn again (computed after) the model is within the limits in 4 of 4 runs and still beats the baseline in none (0.20 points, −0.13 to 0.52). The runs share most of their data, so this is close to one result. The redrawn version's whole gain over the published one comes from one of the 18 rounds, each with one department left out; over the other 17 together it is slightly worse. A decision written down before any prediction counts neighbours as the published map does, though the rule itself does not say which way to count. The published model's 90% intervals covered 88.3% of the municipalities used to build it and 100% of the 63 test municipalities whose count is shown; they leave out sampling noise. The intervals are in the `}
        <a href={`${PROJECT}/reports/gap_map.csv`}>gap table</a>.
      </p>
    </div>
  );
}
