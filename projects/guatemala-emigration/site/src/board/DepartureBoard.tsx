// The departures board (M8, B-094): the 22 departments as rows of a flap board, highest share first, from
// data/tablero.json. Every number is read from the file; the rows only sort and format it.
import { ScrollCaption, TableScroll } from "../data/TableScroll";
import type { Board, BoardRow, Estado } from "../data/types";

export const STATUS_WORDS: Record<Estado, string> = { above: "Above", near: "Near", below: "Below" };
// Each row settles this long after the one above it (the flip itself is in board.css).
export const ROW_DELAY_MS = 40;

const N = new Intl.NumberFormat("en-US");
const P = new Intl.NumberFormat("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

/** The rate as the board prints it, with two decimals: 11.28 gives "11.28%". */
export function formatRate(porcentaje: number): string {
  return `${P.format(porcentaje)}%`;
}

/** The departments by share, highest first, ties by name; a new array, the board is not changed. */
export function boardRows(board: Board): BoardRow[] {
  return [...board.departamentos].sort((a, b) => b.porcentaje - a.porcentaje || a.nombre.localeCompare(b.nombre, "es"));
}

/** The department's name; the one called like the country says that it is the department. */
export function departmentName(nombre: string): string {
  return nombre === "Guatemala" ? "Guatemala (department)" : nombre;
}

/** The line under the board: the rate of all published municipalities with its base, what "near" means and why it is probably too low. */
export function nationalLine(board: Board): string {
  const n = board.nacional;
  return (
    `All published municipalities: ${formatRate(n.porcentaje)} of households (${N.format(n.hogares_emigrante)} of ` +
    `${N.format(n.hogares)}). Each department's share also covers only its published municipalities. Near means within ${N.format(board.cerca_puntos)} percentage point of ${formatRate(n.porcentaje)}. ` +
    "Probably too low: households that left whole and emigrants with no declared year are not counted."
  );
}

/** The board as a table: department, share, households with someone who left and how the share compares with all published municipalities, one row per department. */
export function DepartureBoard({ board }: { board: Board }) {
  return (
    <TableScroll labelledBy="board-caption">
      <table className="board">
        <ScrollCaption id="board-caption">
          Departures: households with someone who left in 2008 to 2018 and was still abroad, by department
        </ScrollCaption>
        <thead>
          <tr>
            <th scope="col">Department</th>
            <th scope="col">Households (%)</th>
            <th scope="col" className="board-count">
              With someone who left
            </th>
            <th scope="col">vs {formatRate(board.nacional.porcentaje)}</th>
          </tr>
        </thead>
        <tbody>
          {boardRows(board).map((r, i) => (
            <tr key={r.id} className="board-row" style={{ animationDelay: `${i * ROW_DELAY_MS}ms` }}>
              <th scope="row">{departmentName(r.nombre)}</th>
              <td>{formatRate(r.porcentaje)}</td>
              <td className="board-count">{N.format(r.hogares_emigrante)} households</td>
              <td>{STATUS_WORDS[r.estado]}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </TableScroll>
  );
}
