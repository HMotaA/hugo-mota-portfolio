/** Where the galaxy's labels go this frame: each kept inside the canvas, none on top of another. The chosen type's
 * label is placed first so it always shows; then the other types in type order; then the ring ticks. A type label
 * tries a few spots around its point (typeBoxes); a label with no spot free of the labels already placed and of the
 * obstacles (the page text over the canvas) is hidden for this frame. */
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

export const REACH = 24; // a type label may start up to this far right of its point, or end this far left of it
const STEP = 8;          // how finely a label slides along its row

/** Where a type label may go, in order of preference: centred above its point (the usual place), centred below, then
 * slid along the row above, then the row below (nearest the centre first, never further than REACH past the point;
 * the spots just clear of the page text are among them),
 * then beside the point. The first spot that is free is used. */
function typeBoxes(
  p: LabelPlace,
  size: readonly [number, number],
  canvas: { width: number; height: number },
  obstacles: readonly Box[],
): Box[] {
  const [w, h] = size;
  const centred = p.x - w / 2;
  const slides: number[] = [];
  for (let x = p.x - w - REACH; x <= p.x + REACH; x += STEP) slides.push(x);
  // just clear of the page text, when that is within reach
  for (const o of obstacles) for (const x of [o.left + o.width + GAP, o.left - GAP - w]) {
    if (x >= p.x - w - REACH && x <= p.x + REACH) slides.push(x);
  }
  slides.sort((a, b) => Math.abs(a - centred) - Math.abs(b - centred));
  const above = p.y - h - 6;
  const below = p.y + 6;
  const spots: [number, number][] = [
    [centred, above], [centred, below],
    ...slides.map((x): [number, number] => [x, above]),
    ...slides.map((x): [number, number] => [x, below]),
    [p.x + 8, p.y - h / 2], [p.x - w - 8, p.y - h / 2],
  ];
  return spots.map(([x, y]) => ({ left: clampX(x, w, canvas.width), top: clampY(y, h, canvas.height), width: w, height: h }));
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

  const typeSpots: LabelSpot[] = types.map(() => ({ left: 0, top: 0, visible: false }));
  for (const i of typeOrder) {
    const p = types[i];
    if (p === undefined) continue;
    const sz = typeSizes[i] ?? [0, 0];
    const boxes = typeBoxes(p, sz, canvas, obstacles);
    const free = p.visible ? boxes.find((box) => !placed.some((b) => overlaps(box, b))) : undefined;
    const box = free ?? boxes[0] ?? { left: 0, top: 0, width: 0, height: 0 };
    typeSpots[i] = { left: box.left, top: box.top, visible: free !== undefined };
    if (free) placed.push(free);
  }

  const tickSpots: LabelSpot[] = ticks.map(() => ({ left: 0, top: 0, visible: false }));
  for (let i = 0; i < ticks.length; i++) {
    const p = ticks[i];
    if (p === undefined) continue;
    const sz = tickSizes[i] ?? [0, 0];
    const box = tickBox(p, sz, canvas);
    const visible = p.visible && !placed.some((b) => overlaps(box, b));
    tickSpots[i] = { left: box.left, top: box.top, visible };
    if (visible) placed.push(box);
  }

  return { types: typeSpots, ticks: tickSpots };
}
