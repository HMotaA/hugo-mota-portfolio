// The scroll map section (M8, B-084; gap map B-091): a pinned stage whose step follows the paragraph in view, with
// every state.
import { useEffect, useRef, useState } from "react";
import { LoadStatus, useRetryFocus } from "../data/LoadStatus";
import { FigureTables } from "./FigureTables";
import "./map.css";
import { MapLegend } from "./MapLegend";
import { MapExplorer } from "./MapExplorer";
import { mapSteps } from "./steps";
import { useMapData } from "./useMapData";

export const ECOLOGICAL = "These are municipal patterns, not facts about any person or household.";
// Beside figures of people and households, where the line above alone would be wrong: those are not municipal patterns.
export const GROUPS = "The figures here for people and households describe groups, not any one person or household, and not why they left.";
export const REPO = "https://github.com/HMotaA/hugo-mota-portfolio";

// The observer reports a step again each time another twentieth of it comes into view or leaves it.
const RATIOS = Array.from({ length: 20 }, (_, i) => (i + 1) / 20);
type InView = { isIntersecting: boolean; intersectionRatio: number; step: number };

/** The step of the entry most in view among those intersecting, or null when none is. */
export function pickStep(entries: InView[]): number | null {
  const seen = entries.filter((e) => e.isIntersecting);
  if (seen.length === 0) return null;
  return seen.reduce((a, b) => (b.intersectionRatio > a.intersectionRatio ? b : a)).step;
}

export function ScrollMap({ base }: { base: string }) {
  const { state, retry, retried } = useMapData(base);
  const { heading, onRetry } = useRetryFocus(retry);
  const [step, setStep] = useState(1);
  const [table, setTable] = useState(false);
  const steps = useRef<HTMLOListElement>(null);
  const ready = state.status === "ready";
  useEffect(() => {
    const list = steps.current;
    if (!ready || !list || typeof IntersectionObserver === "undefined") return;
    // A callback lists only the steps that changed, so the last report of every step is kept and compared.
    const last = new Map<number, InView>();
    const io = new IntersectionObserver(
      (entries) => {
        for (const { isIntersecting, intersectionRatio, target } of entries) {
          const n = Number((target as HTMLElement).dataset.step);
          last.set(n, { isIntersecting, intersectionRatio, step: n });
        }
        const s = pickStep([...last.values()]);
        if (s !== null) setStep(s);
      },
      { threshold: RATIOS },
    );
    for (const el of list.querySelectorAll("li[data-step]")) io.observe(el);
    return () => io.disconnect();
  }, [ready]);
  return (
    <section id="map" className="scroll-map" aria-labelledby="map-heading" data-load={state.status}>
      <h2 id="map-heading" ref={heading} tabIndex={-1}>
        Where and when
      </h2>
      <LoadStatus status={state.status} retried={retried} what="Map" />
      {state.status === "loading" ? (
        <div className="map-placeholder">Loading the map</div>
      ) : null}
      {state.status === "empty" ? (
        <p className="map-message">
          The map data is missing from this build, so the map cannot be drawn. The tables behind it are in the{" "}
          <a href={REPO}>project repository</a>.
        </p>
      ) : null}
      {state.status === "error" ? (
        <div className="map-message" role="alert">
          <p>The map data did not load.</p>
          <button type="button" onClick={onRetry}>
            Retry
          </button>
        </div>
      ) : null}
      {state.status === "ready" ? (
        <>
          <div className="map-body">
            <div className="map-pin">
              <MapExplorer
                shapes={state.data.shapes}
                board={state.data.board}
                years={state.data.years}
                gap={state.data.gap}
                step={step}
              />
              <MapLegend board={state.data.board} step={step} gap={state.data.gap} />
            </div>
            <ol className="map-steps" ref={steps}>
              {mapSteps(state.data.board, state.data.years, state.data.gap).map((s) => (
                <li key={s.n} data-step={s.n} aria-current={s.n === step ? "step" : undefined}>
                  <h3>{s.heading}</h3>
                  <p>{s.text}</p>
                  {s.note ? <p>{s.note}</p> : null}
                </li>
              ))}
            </ol>
          </div>
          <button type="button" aria-expanded={table} aria-controls="map-table" onClick={() => setTable((t) => !t)}>
            {table ? "Hide the figures" : "Show the figures as a table"}
          </button>
          <div id="map-table" hidden={!table}>
            {table ? <FigureTables board={state.data.board} years={state.data.years} gap={state.data.gap} /> : null}
          </div>
        </>
      ) : null}
      <p className="ecological">{ECOLOGICAL}</p>
    </section>
  );
}
