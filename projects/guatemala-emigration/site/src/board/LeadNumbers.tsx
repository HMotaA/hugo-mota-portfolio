// The first line under the title (M10, proposal C): the board's top department against all published
// municipalities, in as few lines as the first screen allows. Built from data/tablero.json at build time, the file the
// board reads, so it shows with the title and never waits or fails.
import tablero from "../../public/data/tablero.json";
import type { Board } from "../data/types";
import { boardRows, formatRate } from "./DepartureBoard";

/** The highest department's share and that of all published municipalities; empty when the board has no departments. */
export function leadLine(board: Board): string {
  const top = boardRows(board)[0];
  if (top === undefined) return "";
  return (
    `${formatRate(top.porcentaje)} of households in ${top.nombre} had someone still abroad who left in 2008–2018; ` +
    `all published municipalities: ${formatRate(board.nacional.porcentaje)}. Both are probably too low.`
  );
}

export function LeadNumbers() {
  return <p className="lead-numbers">{leadLine(tablero as Board)}</p>;
}
