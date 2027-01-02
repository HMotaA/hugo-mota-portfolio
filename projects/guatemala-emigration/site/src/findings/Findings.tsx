// The short findings section (M8, B-106): six findings after the desk, with the UI plan's loading, empty and error states.
import type { Findings as FindingsData } from "../data/types";
import { FINDINGS_SHAPE, requireShape } from "../data/shapes";
import { LoadStatus, useRetryFocus } from "../data/LoadStatus";
import { useJsonFile } from "../data/useJsonFile";
import { ECOLOGICAL, GROUPS } from "../map/ScrollMap";
import "./findings.css";
import { FindingsList } from "./FindingsList";
import { DOCS } from "./words";

export const FINDINGS_PATH = "data/hallazgos.json";
// The loading section keeps the final size: one outline per finding.
export const BLANK_FINDINGS = 6;
export const LEAD =
  "Six findings, each with its number, its interval where it has one, and how firm it is by the rules written " +
  "before the results and the checks run after them. “Computed after” marks a number worked out once the results were known, and “exploratory” one that answers a question asked only then. Each links to the document it comes from.";

/** The findings section: the six findings once loaded, outlines while loading, a message otherwise. */
export function Findings({ base }: { base: string }) {
  const { state, retry, retried } = useJsonFile<FindingsData>(base, FINDINGS_PATH);
  const { heading, onRetry } = useRetryFocus(retry);
  if (state.status === "ready") requireShape(state.data, FINDINGS_SHAPE);
  return (
    <section id="findings" className="findings" aria-labelledby="findings-heading" data-load={state.status}>
      <h2 id="findings-heading" ref={heading} tabIndex={-1}>
        What the study found, and how sure
      </h2>
      <LoadStatus status={state.status} retried={retried} what="Findings" />
      {state.status === "loading" ? (
        <>
          <div className="findings-blank" aria-hidden="true">
            {Array.from({ length: BLANK_FINDINGS }, (_, i) => (
              <div key={i} className="findings-blank-item" />
            ))}
          </div>
          <p>Loading the findings</p>
        </>
      ) : null}
      {state.status === "empty" ? (
        <p className="findings-message">
          No finding is published in this build. The results are in <a href={DOCS}>the study's documents</a>.
        </p>
      ) : null}
      {state.status === "error" ? (
        <div className="findings-message" role="alert">
          <p>The findings did not load.</p>
          <button type="button" onClick={onRetry}>
            Retry
          </button>
        </div>
      ) : null}
      {state.status === "ready" ? (
        <>
          <p className="findings-lead">{LEAD}</p>
          <FindingsList data={state.data} />
          <p className="group-note">{GROUPS}</p>
        </>
      ) : null}
      <p className="ecological">{ECOLOGICAL}</p>
    </section>
  );
}
