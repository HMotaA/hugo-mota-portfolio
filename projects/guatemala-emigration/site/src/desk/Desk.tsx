// The information desk section (M8, B-100): "Ask the study", with the UI plan's loading, empty and error states.
import type { Desk as DeskData } from "../data/types";
import { DESK_SHAPE, requireShape } from "../data/shapes";
import { LoadStatus, useRetryFocus } from "../data/LoadStatus";
import { useJsonFile } from "../data/useJsonFile";
import { REPO } from "../map/ScrollMap";
import "./desk.css";
import { deskLine, DeskTickets } from "./DeskTickets";

export const DESK_PATH = "data/mesa.json";
// The loading desk keeps the final size: one ticket outline per recorded question.
export const BLANK_TICKETS = 12;
export const AGENT_RESULTS = `${REPO}/blob/main/projects/guatemala-emigration/docs/results-agent.md`;

/** The desk section: the tickets once data/mesa.json loads, ticket outlines while it loads, a message otherwise. */
export function Desk({ base }: { base: string }) {
  const { state, retry, retried } = useJsonFile<DeskData>(base, DESK_PATH);
  const { heading, onRetry } = useRetryFocus(retry);
  if (state.status === "ready") requireShape(state.data, DESK_SHAPE);
  return (
    <section id="desk" className="desk" aria-labelledby="desk-heading" data-load={state.status}>
      <h2 id="desk-heading" ref={heading} tabIndex={-1}>
        Ask the study
      </h2>
      <LoadStatus status={state.status} retried={retried} what="Recorded answers" />
      {state.status === "loading" ? (
        <>
          <div className="desk-blank" aria-hidden="true">
            {Array.from({ length: BLANK_TICKETS }, (_, i) => (
              <div key={i} className="desk-blank-ticket" />
            ))}
          </div>
          <p>Loading the recorded answers</p>
        </>
      ) : null}
      {state.status === "empty" ? (
        <p className="desk-message">
          No recorded answer is published in this build. The run and its scores are in{" "}
          <a href={AGENT_RESULTS}>the agent results</a>.
        </p>
      ) : null}
      {state.status === "error" ? (
        <div className="desk-message" role="alert">
          <p>The recorded answers did not load.</p>
          <button type="button" onClick={onRetry}>
            Retry
          </button>
        </div>
      ) : null}
      {state.status === "ready" ? (
        <>
          <p className="desk-lead">
            {deskLine(state.data)} The full run and its scores are in <a href={AGENT_RESULTS}>the agent results</a>, and
            the exact recorded text is in <a href={`${base}${DESK_PATH}`}>the data file</a>.
          </p>
          <DeskTickets desk={state.data} />
        </>
      ) : null}
    </section>
  );
}
