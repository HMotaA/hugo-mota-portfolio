// The scroll map section (M8, B-084; gap map B-091): a pinned stage whose step follows the paragraph in view, with
// every state.
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { browserKeepsPlace, steadyRoom } from "../keepPlace";
import { BOARD_SHAPE, GAP_SHAPE, requireShape, YEARS_SHAPE } from "../data/shapes";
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

/** Turning a phone makes the page thousands of pixels shorter or longer, and a browser without scroll anchoring leaves
    the reader past the map. A reader who was at a step is brought back to it, if its words are no longer on the screen. */
export function backToStep(list: HTMLElement, before: Map<number, InView>): void {
  const all = [...list.querySelectorAll<HTMLElement>("li[data-step]")];
  const step = all.find((el) => el.getAttribute("aria-current") === "step");
  const was = before.get(Number(step?.dataset.step));
  // Less than half of the step in view: they were reading what comes before the map, or after it.
  if (!step || !was?.isIntersecting || was.intersectionRatio < 0.5) return;
  const now = all.map((el) => {
    const { top, bottom, height } = el.getBoundingClientRect();
    const seen = Math.min(bottom, window.innerHeight) - Math.max(top, 0);
    return { isIntersecting: seen > 0, intersectionRatio: seen / height, step: Number(el.dataset.step) };
  });
  const begin = (step.firstElementChild ?? step).getBoundingClientRect().top;
  const end = (step.lastElementChild ?? step).getBoundingClientRect().bottom;
  if (pickStep(now) === was.step && begin >= 0 && end <= window.innerHeight) return;
  // A step taller than the screen is read from its heading on.
  const block = step.getBoundingClientRect().height > window.innerHeight ? "start" : "center";
  step.scrollIntoView({ behavior: "instant", block });
}

export function ScrollMap({ base }: { base: string }) {
  const { state, retry, retried } = useMapData(base);
  const { heading, onRetry } = useRetryFocus(retry);
  const [step, setStep] = useState(1);
  const [table, setTable] = useState(false);
  const steps = useRef<HTMLOListElement>(null);
  const ready = state.status === "ready";
  const pin = useRef<HTMLDivElement>(null);
  const inView = useRef(new Map<number, InView>());
  const room = useRef<ReturnType<typeof steadyRoom> | null>(null);
  useLayoutEffect(() => {
    if (!ready || pin.current === null || typeof ResizeObserver === "undefined" || browserKeepsPlace()) return;
    room.current = steadyRoom(pin.current, () => {
      if (steps.current) backToStep(steps.current, inView.current);
    });
    return () => room.current?.stop();
  }, [ready]);
  useLayoutEffect(() => room.current?.newStep(), [step]);
  useEffect(() => {
    const list = steps.current;
    if (!ready || !list || typeof IntersectionObserver === "undefined") return;
    // A callback lists only the steps that changed, so the last report of every step is kept and compared.
    const last = inView.current;
    last.clear();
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
  if (state.status === "ready") {
    requireShape(state.data.board, BOARD_SHAPE);
    requireShape(state.data.years, YEARS_SHAPE);
    requireShape(state.data.gap, GAP_SHAPE);
  }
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
            <div className="map-pin" ref={pin}>
              <MapExplorer
                shapes={state.data.shapes}
                board={state.data.board}
                years={state.data.years}
                gap={state.data.gap}
                step={step}
              />
              <MapLegend board={state.data.board} step={step} gap={state.data.gap} />
              <p className="ecological">{ECOLOGICAL}</p>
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
      {/* Under the key it is seen at every step (2027-01-01); the long tables, which have no key, close with it too. */}
      {state.status !== "ready" || table ? <p className="ecological">{ECOLOGICAL}</p> : null}
    </section>
  );
}
