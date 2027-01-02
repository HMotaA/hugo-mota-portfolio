// The manifest section (M8, B-098): who left, by group, with the UI plan's loading, empty and error states.
import type { Manifest as ManifestData } from "../data/types";
import { MANIFEST_SHAPE, requireShape } from "../data/shapes";
import { LoadStatus, useRetryFocus } from "../data/LoadStatus";
import { useJsonFile } from "../data/useJsonFile";
import { ECOLOGICAL, GROUPS, REPO } from "../map/ScrollMap";
import "./manifest.css";
import { largestGroupLine, ManifestTable, SEX_GAP_NOTE, SEX_GAP_SOURCE, SizeWarning } from "./ManifestTable";

export const MANIFEST_PATH = "data/manifiesto.json";
// The loading manifest keeps the final height: one blank row per group.
export const BLANK_ROWS = 10;

/** The manifest section: the groups and the size warning once loaded, blank rows while loading, a message otherwise. */
export function Manifest({ base }: { base: string }) {
  const { state, retry, retried } = useJsonFile<ManifestData>(base, MANIFEST_PATH);
  const { heading, onRetry } = useRetryFocus(retry);
  if (state.status === "ready") requireShape(state.data, MANIFEST_SHAPE);
  return (
    <section id="manifest" className="manifest-section" aria-labelledby="manifest-heading" data-load={state.status}>
      <h2 id="manifest-heading" ref={heading} tabIndex={-1}>
        Who left
      </h2>
      <LoadStatus status={state.status} retried={retried} what="Manifest" />
      {state.status === "loading" ? (
        <>
          <div className="manifest-blank" aria-hidden="true">
            {Array.from({ length: BLANK_ROWS }, (_, i) => (
              <div key={i} className="manifest-blank-row" />
            ))}
          </div>
          <p>Loading the manifest</p>
        </>
      ) : null}
      {state.status === "empty" ? (
        <p className="manifest-message">
          The data for this section is missing from this build, so the manifest cannot be shown. The tables behind it are
          in the <a href={REPO}>project repository</a>.
        </p>
      ) : null}
      {state.status === "error" ? (
        <div className="manifest-message" role="alert">
          <p>The manifest did not load.</p>
          <button type="button" onClick={onRetry}>
            Retry
          </button>
        </div>
      ) : null}
      {state.status === "ready" ? (
        <>
          <p className="manifest-lead">{largestGroupLine(state.data)}</p>
          <ManifestTable manifest={state.data} />
          <p className="sex-gap">
            {SEX_GAP_NOTE} <a href={SEX_GAP_SOURCE}>Every source and its figures</a>.
          </p>
          <SizeWarning rows={state.data.tamano} />
          <p className="group-note">{GROUPS}</p>
        </>
      ) : null}
      <p className="ecological">{ECOLOGICAL}</p>
    </section>
  );
}
