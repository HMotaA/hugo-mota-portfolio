// The scroll map section (M8, B-084; gap map B-091): a pinned stage whose step follows the paragraph in view, with
// every state.
import { useEffect, useRef, useState } from "react";
import type { Board, Gap, Years } from "../data/types";
import { LoadStatus, useRetryFocus } from "../data/LoadStatus";
import { TableScroll } from "../data/TableScroll";
import "./map.css";
import { gapItems, MapLegend } from "./MapLegend";
import { MapStage } from "./MapStage";
import { mapSteps } from "./steps";
import { useMapData } from "./useMapData";

export const ECOLOGICAL = "These are municipal patterns, not facts about any person or household.";
export const REPO = "https://github.com/HMotaA/hugo-mota-portfolio";
const N = new Intl.NumberFormat("en");
const P2 = new Intl.NumberFormat("en", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

// The observer reports a step again each time another twentieth of it comes into view or leaves it.
const RATIOS = Array.from({ length: 20 }, (_, i) => (i + 1) / 20);
type InView = { isIntersecting: boolean; intersectionRatio: number; step: number };

/** The step of the entry most in view among those intersecting, or null when none is. */
export function pickStep(entries: InView[]): number | null {
  const seen = entries.filter((e) => e.isIntersecting);
  if (seen.length === 0) return null;
  return seen.reduce((a, b) => (b.intersectionRatio > a.intersectionRatio ? b : a)).step;
}

function FigureTables({ board, years, gap }: { board: Board; years: Years; gap: Gap }) {
  return (
    <div className="map-tables">
      <TableScroll labelledBy="map-table-departments">
        <table>
          <caption id="map-table-departments">
            Households with someone who left in 2008 to 2018 and was still abroad, by department (published
            municipalities)
          </caption>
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
          <caption id="map-table-years">
            People who left in 2008 to 2018 and were still abroad, by year of leaving (all departments), then those whose
            year was not declared
          </caption>
          <thead>
            <tr>
              <th scope="col">Year of leaving</th>
              <th scope="col">People</th>
            </tr>
          </thead>
          <tbody>
            {years.anios.map((a, i) => (
              <tr key={a}>
                <th scope="row">{a === "no_declarado" ? "Not declared" : a}</th>
                <td>{years.nacional[i] === null ? "Hidden" : N.format(years.nacional[i] ?? 0)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </TableScroll>
      <TableScroll labelledBy="map-table-gap">
        <table>
          <caption id="map-table-gap">
            Municipalities by 2008–2018 emigration against the 2002 prediction ({gap.nivel}% level)
          </caption>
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
    </div>
  );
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
              <MapStage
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
