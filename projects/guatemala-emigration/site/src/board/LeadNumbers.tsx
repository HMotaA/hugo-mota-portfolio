// The first line under the title (M10, proposal C): the board's top department against the national rate. Built from
// data/tablero.json at build time, the file the board reads, so it shows with the title and never waits or fails.
import tablero from "../../public/data/tablero.json";
import type { Board } from "../data/types";
import { boardRows, formatRate } from "./DepartureBoard";

/** The highest department's share and the national one, as a sentence; empty when the board has no departments. */
export function leadLine(board: Board): string {
  const top = boardRows(board)[0];
  if (top === undefined) return "";
  return (
    `${formatRate(top.porcentaje)} of households in ${top.nombre} had someone who left in 2008 to 2018 and was still ` +
    `abroad, against ${formatRate(board.nacional.porcentaje)} nationally.`
  );
}

export function LeadNumbers() {
  return <p className="lead-numbers">{leadLine(tablero as Board)}</p>;
}
