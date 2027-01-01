// Reading one department off the map (M9, DESIGN.md: "the exact rate shows on hover, tap, keyboard focus"). The map is one
// Tab stop; arrow keys go through the departments, highest share first. It shows the board's published share only.
import { type ComponentProps, type KeyboardEvent, type PointerEvent, useMemo, useRef, useState } from "react";
import { boardRows, departmentName, formatRate } from "../board/DepartureBoard";
import type { BoardRow } from "../data/types";
import { bandFill } from "./geometry";
import { GAP_STEP, MapStage } from "./MapStage";

/** The department's share in words that stand alone: "Quiché, 7.99% of households had someone who left, 2008–2018". The
    one called like the country takes the shorter words, which say "department" and still fit two lines on a phone. */
export function departmentWords(d: BoardRow): string {
  if (departmentName(d.nombre) !== d.nombre) return shortWords(d);
  return `${d.nombre}, ${formatRate(d.porcentaje)} of households had someone who left, 2008–2018`;
}

/** The same share beside the gap map, whose key and text already give the years. It says "department": the map is of
    municipalities there, and their names are in the table. */
export function shortWords(d: BoardRow): string {
  return `${d.nombre} department: ${formatRate(d.porcentaje)} of households had someone who left`;
}

/** The place in the list a key moves to, null for a key the map leaves alone; -1 stands for no department yet. */
export function nextPlace(key: string, at: number, count: number): number | null {
  if (key === "ArrowRight" || key === "ArrowDown") return Math.min(at + 1, count - 1);
  if (key === "ArrowLeft" || key === "ArrowUp") return Math.max(at - 1, 0);
  if (key === "Home") return 0;
  if (key === "End") return count - 1;
  return null;
}

/** The department drawn under the pointer, or null over the sea and the year rail. */
function departmentAt(target: EventTarget): number | null {
  const id = target instanceof Element ? target.closest(".map-department")?.getAttribute("data-dept") : null;
  return id ? Number(id) : null;
}

export function MapExplorer(props: Omit<ComponentProps<typeof MapStage>, "picked">) {
  const { board, step } = props;
  const rows = useMemo(() => boardRows(board), [board]);
  const [picked, setPicked] = useState<number | null>(null);
  // A press focuses the map too; only a focus that comes from the keyboard starts the list.
  const pressing = useRef(false);
  // A department chosen from the keyboard stays while a mouse passes over; a click or leaving the map ends that.
  const byKeyboard = useRef(false);
  const place = rows.findIndex((d) => d.id === picked);
  const row = rows[place];
  const onKeyDown = (e: KeyboardEvent) => {
    if (e.key === "Escape") {
      byKeyboard.current = false;
      setPicked(null);
    }
    const next = nextPlace(e.key, place, rows.length);
    if (next === null || e.altKey || e.ctrlKey || e.metaKey) return;
    e.preventDefault();
    byKeyboard.current = true;
    setPicked(rows[next]?.id ?? null);
  };
  const onPointerOver = (e: PointerEvent) => {
    if (e.pointerType === "mouse" && !byKeyboard.current) setPicked(departmentAt(e.target));
  };
  return (
    <div className="map-explorer">
      <div
        className="map-picker"
        role="slider"
        tabIndex={0}
        aria-label="Departments, highest share first"
        aria-describedby="map-title"
        aria-valuemin={0}
        aria-valuemax={rows.length}
        aria-valuenow={place + 1}
        aria-valuetext={row ? departmentWords(row) : "No department chosen"}
        onKeyDown={onKeyDown}
        onPointerDown={() => (pressing.current = true)}
        onFocus={() => {
          if (pressing.current) return;
          byKeyboard.current = true;
          setPicked((p) => p ?? rows[0]?.id ?? null);
        }}
        onClick={(e) => {
          pressing.current = false;
          byKeyboard.current = false;
          setPicked(departmentAt(e.target));
        }}
        onPointerCancel={() => (pressing.current = false)}
        onPointerOver={onPointerOver}
        onPointerLeave={(e) => {
          // A finger leaves before the focus of its own tap arrives, so only a mouse ends the press here.
          if (e.pointerType !== "mouse") return;
          pressing.current = false;
          if (!byKeyboard.current) setPicked(null);
        }}
        onBlur={() => {
          pressing.current = false;
          byKeyboard.current = false;
          setPicked(null);
        }}
      >
        <MapStage {...props} picked={picked} />
      </div>
      {row ? (
        <p className="map-callout">
          {step >= GAP_STEP ? (
            shortWords(row)
          ) : (
            <>
              <span className="map-legend-swatch" style={{ background: bandFill(row.banda) }} aria-hidden="true" />
              {departmentWords(row)}
            </>
          )}
        </p>
      ) : null}
    </div>
  );
}
