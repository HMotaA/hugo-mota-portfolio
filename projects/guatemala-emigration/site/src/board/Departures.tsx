// The departures board section (M8, B-095): the first screen, with the UI plan's loading, empty and error states.
import type { Board } from "../data/types";
import { BOARD_SHAPE, requireShape } from "../data/shapes";
import { LoadStatus, useRetryFocus } from "../data/LoadStatus";
import { useJsonFile } from "../data/useJsonFile";
import { ECOLOGICAL, REPO } from "../map/ScrollMap";
import "./board.css";
import { DepartureBoard, nationalLine } from "./DepartureBoard";

export const BOARD_PATH = "data/tablero.json";
// The loading board keeps the final size: one blank row per department.
export const BLANK_ROWS = 22;

/** The board section: the table once `data/tablero.json` loads, a blank board while it loads, a message otherwise. */
export function Departures({ base }: { base: string }) {
  const { state, retry, retried } = useJsonFile<Board>(base, BOARD_PATH);
  const { heading, onRetry } = useRetryFocus(retry);
  if (state.status === "ready") requireShape(state.data, BOARD_SHAPE);
  return (
    <section id="board" className="departures" aria-labelledby="board-heading" data-load={state.status}>
      <h2 id="board-heading" ref={heading} tabIndex={-1}>
        Departures
      </h2>
      <LoadStatus status={state.status} retried={retried} what="Departures" />
      {state.status === "loading" ? (
        <>
          <div className="board-blank" aria-hidden="true">
            {Array.from({ length: BLANK_ROWS }, (_, i) => (
              <div key={i} className="board-blank-row" />
            ))}
          </div>
          <p>Loading departures</p>
        </>
      ) : null}
      {state.status === "empty" ? (
        <div className="board-blank board-empty">
          <p>No departures loaded.</p>
          <p>
            The tables behind the board are in the <a href={REPO}>project repository</a>.
          </p>
        </div>
      ) : null}
      {state.status === "error" ? (
        <div className="board-message" role="alert">
          <p>The board data did not load.</p>
          <button type="button" onClick={onRetry}>
            Retry
          </button>
        </div>
      ) : null}
      {state.status === "ready" ? (
        <>
          <DepartureBoard board={state.data} />
          <p className="board-national">{nationalLine(state.data)}</p>
        </>
      ) : null}
      <p className="ecological">{ECOLOGICAL}</p>
    </section>
  );
}
