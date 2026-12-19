import { describe, expect, test } from "vitest";
import { EDGE, GAP, layoutLabels, REACH } from "../src/galaxy/labels";

const canvas = { width: 400, height: 300 };
const at = (x: number, y: number, visible = true) => ({ x, y, visible });
const size = (w: number, h = 20) => [w, h] as const;

describe("layoutLabels", () => {
  test("a type label sits centred above its point", () => {
    const { types } = layoutLabels([at(200, 150)], [size(100)], [], [], canvas, null);
    expect(types).toEqual([{ left: 150, top: 124, visible: true }]);
  });

  test("labels near an edge are pulled inside the canvas", () => {
    const { types } = layoutLabels([at(390, 150), at(5, 150), at(200, 10)], [size(100), size(60), size(40)], [], [], canvas, null);
    expect(types[0]).toEqual({ left: 400 - EDGE - 100, top: 124, visible: true });
    expect(types[1]).toEqual({ left: EDGE, top: 124, visible: true });
    expect(types[2]).toEqual({ left: 180, top: EDGE, visible: true });
  });

  test("a label that would overlap one already placed is hidden when no spot near its point is free; type order decides", () => {
    const text = { left: 0, top: 165, width: 400, height: 135 };
    const { types } = layoutLabels([at(200, 150), at(210, 152), at(200, 60)], [size(100), size(100), size(100)], [], [], canvas, null, [text]);
    expect(types.map((t) => t.visible)).toEqual([true, false, true]);
  });

  // M7 A2, F7: a label whose usual spot is taken tries other spots next to its point before it hides
  test("a label whose usual spot is taken moves to just below its point", () => {
    const { types } = layoutLabels([at(200, 150), at(210, 155)], [size(100), size(100)], [], [], canvas, null);
    expect(types[0]).toEqual({ left: 150, top: 124, visible: true });
    expect(types[1]).toEqual({ left: 160, top: 161, visible: true });
  });

  test("a label next to the page text slides along its row to just clear of it", () => {
    const text = { left: 0, top: 0, width: 180, height: 300 };
    const { types } = layoutLabels([at(200, 150)], [size(100)], [], [], canvas, null, [text]);
    expect(types[0]).toEqual({ left: 180 + GAP, top: 124, visible: true });
  });

  test("a label never slides further than REACH from its point: hidden instead", () => {
    const text = { left: 0, top: 0, width: 200 + REACH - GAP + 1, height: 300 };
    const { types } = layoutLabels([at(200, 150), at(380, 40)], [size(100), size(40)], [], [], canvas, null, [text]);
    expect(types.map((t) => t.visible)).toEqual([false, true]);
  });

  test("every shown label touches or sits within REACH of its point", () => {
    const pts = [at(120, 140), at(130, 150), at(140, 145), at(125, 160), at(135, 135), at(150, 150)];
    const { types } = layoutLabels(pts, pts.map(() => size(90)), [], [], canvas, null, [{ left: 0, top: 0, width: 100, height: 300 }]);
    types.forEach((t, i) => {
      const p = pts[i];
      if (!t.visible || !p) return;
      expect(t.left).toBeGreaterThanOrEqual(p.x - 90 - REACH);
      expect(t.left).toBeLessThanOrEqual(p.x + REACH);
      expect(Math.abs(t.top + 10 - p.y)).toBeLessThanOrEqual(36);
    });
    expect(types.filter((t) => t.visible).length).toBeGreaterThanOrEqual(2);
  });

  test("the chosen type is placed first, so it wins a collision", () => {
    const text = { left: 0, top: 165, width: 400, height: 135 };
    const { types } = layoutLabels([at(200, 150), at(210, 155)], [size(100), size(100)], [], [], canvas, 1, [text]);
    expect(types.map((t) => t.visible)).toEqual([false, true]);
  });

  test("labels just apart by more than the gap both show", () => {
    const { types } = layoutLabels([at(100, 150), at(100 + 100 + GAP + 1, 150)], [size(100), size(100)], [], [], canvas, null);
    expect(types.map((t) => t.visible)).toEqual([true, true]);
  });

  test("a label behind the camera stays hidden and takes no room", () => {
    const { types } = layoutLabels([at(200, 150, false), at(205, 150)], [size(100), size(100)], [], [], canvas, null);
    expect(types.map((t) => t.visible)).toEqual([false, true]);
  });

  test("ticks start right of their point, centred, and give way to type labels", () => {
    const { ticks } = layoutLabels([at(260, 160)], [size(100)], [at(200, 100), at(200, 150)], [size(30, 14), size(30, 14)], canvas, null);
    expect(ticks[0]).toEqual({ left: 208, top: 93, visible: true });
    expect(ticks[1]?.visible).toBe(false);
  });

  test("an out-of-range choice is ignored; output lengths match the input", () => {
    const r = layoutLabels([at(100, 100), at(300, 100)], [size(50), size(50)], [at(10, 10)], [size(20)], canvas, 7);
    expect(r.types).toHaveLength(2);
    expect(r.ticks).toHaveLength(1);
    expect(r.types.every((t) => t.visible)).toBe(true);
  });

  test("a label wider than the canvas starts at the edge", () => {
    const { types } = layoutLabels([at(200, 150)], [size(500)], [], [], canvas, null);
    expect(types[0]?.left).toBe(EDGE);
  });

  test("obstacles take room first: a label over the page text is hidden", () => {
    const text = { left: 0, top: 0, width: 220, height: 200 };
    const { types } = layoutLabels([at(150, 150), at(300, 150)], [size(80), size(80)], [], [], canvas, null, [text]);
    expect(types.map((t) => t.visible)).toEqual([false, true]);
  });
});
