/** Where the galaxy's labels go this frame: each kept inside the canvas, none on top of another. The chosen type's
 * label is placed first so it always shows; then the other types in type order; then the ring ticks. A label that
 * would overlap one already placed, or an obstacle (the page text over the canvas), is hidden for this frame. */
import type { LabelPlace } from "./scene";

/** A label's top-left corner in CSS pixels, and whether to show it. */
export interface LabelSpot { left: number; top: number; visible: boolean }

export interface Box { left: number; top: number; width: number; height: number }

export const EDGE = 8;   // keep labels this far inside the canvas
export const GAP = 4;    // minimum space between two shown labels

function overlaps(a: Box, b: Box): boolean {
  return a.left < b.left + b.width + GAP && b.left < a.left + a.width + GAP
    && a.top < b.top + b.height + GAP && b.top < a.top + a.height + GAP;
}

function clampX(x: number, w: number, cw: number): number {
  return Math.min(Math.max(x, EDGE), Math.max(EDGE, cw - EDGE - w));
}

function clampY(y: number, h: number, ch: number): number {
  return Math.min(Math.max(y, EDGE), Math.max(EDGE, ch - EDGE - h));
}

function typeBox(p: LabelPlace, size: readonly [number, number], canvas: { width: number; height: number }): Box {
  const [w, h] = size;
  return {
    left: clampX(p.x - w / 2, w, canvas.width),
    top: clampY(p.y - h - 6, h, canvas.height),
    width: w,
    height: h,
  };
}

function tickBox(p: LabelPlace, size: readonly [number, number], canvas: { width: number; height: number }): Box {
  const [w, h] = size;
  return {
    left: clampX(p.x + 8, w, canvas.width),
    top: clampY(p.y - h / 2, h, canvas.height),
    width: w,
    height: h,
  };
}

/** Type labels sit centred above their point; tick labels start just right of theirs, centred vertically. Both are
 * clamped inside [EDGE, canvas - EDGE] when they fit. sizes give each label's [width, height] in CSS pixels. */
export function layoutLabels(
  types: readonly LabelPlace[],
  typeSizes: readonly (readonly [number, number])[],
  ticks: readonly LabelPlace[],
  tickSizes: readonly (readonly [number, number])[],
  canvas: { width: number; height: number },
  selectedIndex: number | null,
  obstacles: readonly Box[] = [],
): { types: LabelSpot[]; ticks: LabelSpot[] } {
  const placed: Box[] = [...obstacles];

  // Determine placement order for types
  const typeOrder: number[] = [];
  if (selectedIndex !== null && selectedIndex >= 0 && selectedIndex < types.length) {
    typeOrder.push(selectedIndex);
    for (let i = 0; i < types.length; i++) {
      if (i !== selectedIndex) typeOrder.push(i);
    }
  } else {
    for (let i = 0; i < types.length; i++) typeOrder.push(i);
  }

  const typeVisible: boolean[] = new Array(types.length).fill(false);
  for (const i of typeOrder) {
    const p = types[i];
    if (p === undefined) continue;
    const sz = typeSizes[i] ?? [0, 0];
    const box = typeBox(p, sz, canvas);
    const visible = p.visible && !placed.some((b) => overlaps(box, b));
    typeVisible[i] = visible;
    if (visible) placed.push(box);
  }

  const tickVisible: boolean[] = new Array(ticks.length).fill(false);
  for (let i = 0; i < ticks.length; i++) {
    const p = ticks[i];
    if (p === undefined) continue;
    const sz = tickSizes[i] ?? [0, 0];
    const box = tickBox(p, sz, canvas);
    const visible = p.visible && !placed.some((b) => overlaps(box, b));
    tickVisible[i] = visible;
    if (visible) placed.push(box);
  }

  return {
    types: typeVisible.map((visible, i) => {
      const p = types[i];
      if (p === undefined) return { left: 0, top: 0, visible };
      const sz = typeSizes[i] ?? [0, 0];
      return {
        left: clampX(p.x - sz[0] / 2, sz[0], canvas.width),
        top: clampY(p.y - sz[1] - 6, sz[1], canvas.height),
        visible,
      };
    }),
    ticks: tickVisible.map((visible, i) => {
      const p = ticks[i];
      if (p === undefined) return { left: 0, top: 0, visible };
      const sz = tickSizes[i] ?? [0, 0];
      return {
        left: clampX(p.x + 8, sz[0], canvas.width),
        top: clampY(p.y - sz[1] / 2, sz[1], canvas.height),
        visible,
      };
    }),
  };
}
